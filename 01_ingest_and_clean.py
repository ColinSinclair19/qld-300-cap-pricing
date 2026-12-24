import glob
import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

RAW_DATA_DIR = "data/raw"
CLEAN_OUTPUT_PATH = "data/qld_q1_daily_cap_data.parquet"
HOURLY_CHART_PATH = "outputs/q1_hourly_duck_curve_cap_payouts.png"
CAP_STRIKE = 300.0  # ASX $300/MWh Cap strike

def load_aemo_5min() -> pd.DataFrame:
    """Loads all AEMO PRICE_AND_DEMAND_*_QLD1.csv files in data/raw/."""
    files = sorted(glob.glob(os.path.join(RAW_DATA_DIR, "PRICE_AND_DEMAND_*_QLD1.csv")))
    if not files:
        raise FileNotFoundError(
            f"No AEMO CSV files found in {RAW_DATA_DIR}. Add PRICE_AND_DEMAND_*_QLD1.csv files first."
        )

    dfs = [pd.read_csv(f, usecols=["SETTLEMENTDATE", "TOTALDEMAND", "RRP"]) for f in files]
    raw = pd.concat(dfs, ignore_index=True)
    raw["SETTLEMENTDATE"] = pd.to_datetime(raw["SETTLEMENTDATE"], format="mixed")
    raw = raw.drop_duplicates(subset=["SETTLEMENTDATE"]).sort_values("SETTLEMENTDATE")
    return raw

def fetch_ipswich_weather(start_date: str, end_date: str) -> pd.DataFrame:
    """Fetches real daily max temperature (°C) for Ipswich / Western Brisbane from Open-Meteo."""
    base_host = "https://archive-api.open-meteo.com"
    url = base_host + "/v1/archive"
    params = {
        "latitude": -27.6146,   # Ipswich / Amberley inland corridor (captures true SEQ heat load)
        "longitude": 152.7608,
        "start_date": start_date,
        "end_date": end_date,
        "daily": "temperature_2m_max",
        "timezone": "Australia/Brisbane",
    }
    resp = requests.get(url, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()["daily"]
    weather = pd.DataFrame(
        {"date": pd.to_datetime(data["time"]), "tmax_c": data["temperature_2m_max"]}
    )
    print(f"Loaded {len(weather)} days of real Ipswich/SEQ max temperature data.")
    return weather

def plot_hourly_duck_curve(df_30m: pd.DataFrame):
    """Generates Chart 1 for the 1-page CV memo: Hourly Cap Payout Share vs. Net Demand."""
    # Map interval-ending timestamps to starting hour of the day (0..23)
    df_30m = df_30m.copy()
    df_30m["hour_of_day"] = (df_30m.index - pd.Timedelta(seconds=1)).hour

    hourly = df_30m.groupby("hour_of_day").agg(
        avg_demand_mw=("demand_mw", "mean"),
        avg_cap_payout_mwh=("cap_payout_mwh", "mean"),
        total_cap_dollars=("cap_payout_mwh", "sum"),
    )
    hourly["pct_of_total_cap_value"] = (
        100.0 * hourly["total_cap_dollars"] / hourly["total_cap_dollars"].sum()
    )

    os.makedirs(os.path.dirname(HOURLY_CHART_PATH), exist_ok=True)
    fig, ax1 = plt.subplots(figsize=(10.5, 5.5))

    # Bars: % of total Q1 $300 Cap value occurring in each hour
    bars = ax1.bar(
        hourly.index,
        hourly["pct_of_total_cap_value"],
        color="#d95f02",
        alpha=0.80,
        label="Share of Total $300 Cap Payout (%)",
    )
    ax1.set_xlabel("Hour of Day (AEST / Brisbane Time)", fontsize=10)
    ax1.set_ylabel("Share of Total Quarterly Cap Payout (%)", color="#d95f02", fontsize=10)
    ax1.tick_params(axis="y", labelcolor="#d95f02")
    ax1.set_xticks(range(0, 24))
    ax1.set_ylim(0, max(hourly["pct_of_total_cap_value"].max() * 1.2, 10))

    # Line: Average Operational Demand (MW) showing midday solar trough & evening peak
    ax2 = ax1.twinx()
    ax2.plot(
        hourly.index,
        hourly["avg_demand_mw"],
        color="#2b5c8f",
        marker="o",
        linewidth=2.2,
        label="Avg Operational Demand (MW)",
    )
    ax2.set_ylabel("Average Operational Demand (MW)", color="#2b5c8f", fontsize=10)
    ax2.tick_params(axis="y", labelcolor="#2b5c8f")

    plt.title(
        "QLD Q1 (Jan-Mar) $300/MWh Cap Payout Concentration vs. Operational Demand Profile",
        fontsize=12,
        fontweight="bold",
    )
    ax1.grid(axis="y", alpha=0.25)

    # Combine legends from both axes
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)

    plt.tight_layout()
    plt.savefig(HOURLY_CHART_PATH, dpi=200)
    plt.close(fig)
    print(f"Saved hourly duck-curve chart -> {HOURLY_CHART_PATH}")

    evening_share = hourly.loc[16:21, "pct_of_total_cap_value"].sum()
    print(f"Evening Peak Window (4:00 PM - 9:59 PM) generates {evening_share:.1f}% of all Cap payouts!")

def build_daily_cap_table():
    df_5m = load_aemo_5min().set_index("SETTLEMENTDATE")

    # Resample 5-min dispatch intervals to 30-min ASX trading intervals
    df_30m = df_5m.resample("30min", closed="right", label="right").agg(
        demand_mw=("TOTALDEMAND", "mean"),
        spot_30m=("RRP", "mean"),
        intervals_count=("RRP", "count"),
    )
    df_30m = df_30m[df_30m["intervals_count"] >= 1].copy()
    df_30m = df_30m[df_30m.index.month.isin([1, 2, 3])].copy()

    # Exact ASX $300 Cap payoff per 30-min interval ($/MWh)
    df_30m["cap_payout_mwh"] = np.maximum(0.0, df_30m["spot_30m"] - CAP_STRIKE)
    df_30m["is_spike"] = (df_30m["spot_30m"] > CAP_STRIKE).astype(int)

    # Generate Chart 1 (Hourly Duck-Curve Cap Payout Profile)
    plot_hourly_duck_curve(df_30m)

    # Roll up to trading date
    df_30m["date"] = (df_30m.index - pd.Timedelta(seconds=1)).normalize()
    daily = (
        df_30m.groupby("date")
        .agg(
            year=("date", lambda s: s.iloc[0].year),
            daily_cap_avg_mwh=("cap_payout_mwh", "mean"),
            spike_half_hours=("is_spike", "sum"),
            peak_demand_mw=("demand_mw", "max"),
            max_spot_30m=("spot_30m", "max"),
        )
        .reset_index()
    )

    # Merge real Ipswich / Western Brisbane weather
    weather = fetch_ipswich_weather(
        daily["date"].min().strftime("%Y-%m-%d"),
        daily["date"].max().strftime("%Y-%m-%d"),
    )
    daily = daily.merge(weather, on="date", how="left")

    # Inland SEQ heatwave threshold (>= 34.0°C)
    daily["regime"] = np.where(daily["tmax_c"] >= 34.0, "Heatwave (>=34C)", "Normal (<34C)")

    os.makedirs(os.path.dirname(CLEAN_OUTPUT_PATH), exist_ok=True)
    daily.to_parquet(CLEAN_OUTPUT_PATH, index=False)

    print("\n--- Historical Q1 (Jan-Mar) QLD $300 Cap Summary (Real AEMO + Ipswich Weather) ---")
    q_summary = daily.groupby("year").agg(
        days=("date", "count"),
        realized_cap_fair_value_mwh=("daily_cap_avg_mwh", "mean"),
        total_spike_hours=("spike_half_hours", lambda s: s.sum() / 2.0),
        heatwave_days=("regime", lambda s: (s == "Heatwave (>=34C)").sum()),
        max_temp_c=("tmax_c", "max"),
    )
    print(q_summary.round(2))
    print(f"\nSaved clean daily dataset -> {CLEAN_OUTPUT_PATH}")

if __name__ == "__main__":
    build_daily_cap_table()

if __name__ == "__main__":
    build_daily_cap_table()
    
