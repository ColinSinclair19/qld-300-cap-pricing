import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CLEAN_DATA_PATH = "data/qld_q1_daily_cap_data.parquet"
CHART_OUTPUT_PATH = "outputs/q1_cap_monte_carlo_distribution.png"
N_SIMULATIONS = 10_000
Q1_DAYS = 90  # Standard Q1 quarter length (~2,160 hours)


def simulate_quarter_cap(
    normal_pool: np.ndarray,
    heatwave_pool: np.ndarray,
    heatwave_prob: float,
    outage_multiplier: float = 1.0,
    seed: int = 42,
) -> np.ndarray:
    """
    Bootstrap 10,000 Q1 quarters (90 days each) conditioned on daily weather regime
    and an optional outage/tight-supply severity multiplier.
    """
    rng = np.random.default_rng(seed)

    # Draw whether each day in each simulated quarter is a heatwave day
    is_heatwave = rng.random((N_SIMULATIONS, Q1_DAYS)) < heatwave_prob

    # Sample daily cap payouts ($/MWh) from the respective historical pools
    normal_draws = rng.choice(normal_pool, size=(N_SIMULATIONS, Q1_DAYS), replace=True)
    heatwave_draws = rng.choice(heatwave_pool, size=(N_SIMULATIONS, Q1_DAYS), replace=True)

    daily_payouts = np.where(is_heatwave, heatwave_draws, normal_draws) * outage_multiplier

    # Quarterly Cap fair value ($/MWh) is the mean across all 90 days (2,160 hours)
    quarterly_fair_values = daily_payouts.mean(axis=1)
    return quarterly_fair_values


def main():
    if not os.path.exists(CLEAN_DATA_PATH):
        raise FileNotFoundError(
            f"Run 01_ingest_and_clean.py first to generate {CLEAN_DATA_PATH}"
        )

    daily = pd.read_parquet(CLEAN_DATA_PATH)

    normal_pool = daily.loc[daily["regime"] == "Normal (<34C)", "daily_cap_avg_mwh"].values
    heatwave_pool = daily.loc[daily["regime"] == "Heatwave (>=34C)", "daily_cap_avg_mwh"].values
    historical_hw_prob = (daily["regime"] == "Heatwave (>=34C)").mean()

    print(f"Historical Q1 Heatwave Day Frequency (>=34°C): {historical_hw_prob:.1%}")
    print(f"Normal Day Avg Cap Payout:   ${normal_pool.mean():.2f}/MWh")
    print(f"Heatwave Day Avg Cap Payout: ${heatwave_pool.mean():.2f}/MWh\n")

    # Scenario 1: Baseline Summer (historical weather frequency, normal coal availability)
    baseline_fv = simulate_quarter_cap(
        normal_pool=normal_pool,
        heatwave_pool=heatwave_pool,
        heatwave_prob=historical_hw_prob,
        outage_multiplier=1.0,
        seed=101,
    )

    # Scenario 2: El Nino / Heatwave + 400 MW Coal Outage (2x heatwave days, 1.35x spike severity)
    stressed_fv = simulate_quarter_cap(
        normal_pool=normal_pool,
        heatwave_pool=heatwave_pool,
        heatwave_prob=min(0.45, historical_hw_prob * 2.0),
        outage_multiplier=1.35,
        seed=202,
    )

    summary = pd.DataFrame(
        {
            "Baseline Summer ($/MWh)": [
                np.mean(baseline_fv),
                np.median(baseline_fv),
                np.percentile(baseline_fv, 10),
                np.percentile(baseline_fv, 90),
                np.percentile(baseline_fv, 99),
            ],
            "Heatwave + Coal Outage ($/MWh)": [
                np.mean(stressed_fv),
                np.median(stressed_fv),
                np.percentile(stressed_fv, 10),
                np.percentile(stressed_fv, 90),
                np.percentile(stressed_fv, 99),
            ],
        },
        index=[
            "Fair Value (Mean)",
            "Median (P50)",
            "Downside Tail (P10)",
            "Upside Tail (P90)",
            "Extreme Tail (P99)",
        ],
    )
    print("--- Monte Carlo Q1 QLD $300 Cap Valuation (10,000 Paths) ---")
    print(summary.round(2))

    # Plot distribution chart for 1-page CV memo
    os.makedirs(os.path.dirname(CHART_OUTPUT_PATH), exist_ok=True)
    plt.figure(figsize=(10, 5.5))
    bins = np.linspace(0, max(np.percentile(stressed_fv, 98), 60), 50)

    plt.hist(
        baseline_fv,
        bins=bins,
        alpha=0.65,
        density=True,
        label=f"Baseline Summer (Mean: ${baseline_fv.mean():.2f}/MWh)",
        color="#2b5c8f",
    )
    plt.hist(
        stressed_fv,
        bins=bins,
        alpha=0.55,
        density=True,
        label=f"Heatwave + Outage Regime (Mean: ${stressed_fv.mean():.2f}/MWh)",
        color="#d95f02",
    )

    plt.axvline(baseline_fv.mean(), color="#2b5c8f", linestyle="--", linewidth=1.8)
    plt.axvline(stressed_fv.mean(), color="#d95f02", linestyle="--", linewidth=1.8)

    plt.title("Simulated Q1 QLD $300/MWh Cap Fair Value Distribution (10,000 Paths)", fontsize=12, fontweight="bold")
    plt.xlabel("Realized Quarterly Cap Payout ($/MWh across 2,160 hours)", fontsize=10)
    plt.ylabel("Probability Density", fontsize=10)
    plt.legend(frameon=True)
    plt.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(CHART_OUTPUT_PATH, dpi=200)
    print(f"\nSaved memo chart -> {CHART_OUTPUT_PATH}")


if __name__ == "__main__":
    main()
