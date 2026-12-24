# Quantitative Pricing & Tail-Risk Analysis of Queensland ASX \$300/MWh Electricity Cap Contracts (`QLD1`)

A quantitative energy trading research project modeling fair value, intraday concentration, and extreme weather tail risk for **ASX Energy Queensland Q1 \$300/MWh Electricity Cap Futures (`GQ`)** in the Australian National Electricity Market (NEM).

## 1. Executive Summary & Market Context

In the NEM, **\$300/MWh Cap Contracts** act as strips of 30-minute call options settled against the regional spot price (`RRP`):

\[\text{Cap Payout}_{t} = \max\!\left(0,\ \text{Spot}_{30\text{m}, t} - 300\right)\]

Using all 18 real AEMO dispatch datasets across six consecutive Q1 summers (Jan–Mar 2021–2026; **541 trading days**) paired with historical inland South-East Queensland (Ipswich) temperature records, this study quantifies how solar duck-curve ramping, inland heatwaves, coal generator reliability, and utility-scale battery storage (BESS) drive Q1 Cap valuations:

- **Evening Solar Ramp Concentration (~97% of Payouts):** Roughly **97%** of all Q1 Queensland \$300 Cap payouts occur during the **4:00 PM – 9:59 PM (AEST)** evening ramp window when rooftop and utility solar generation drops off while residential cooling demand peaks.
- **14.0x Inland Heatwave Tail Multiplier:** Inland Ipswich maximum temperatures (≥ 34.0°C) capture true SEQ air-conditioning load sensitivity better than coastal Brisbane readings. Heatwave days (**5.9%** of Q1 days) averaged **\$140.57/MWh** in Cap payouts versus **\$10.02/MWh** on normal days (**14.0x** jump).
- **Regime-Conditioned Monte Carlo Fair Value:** Across 10,000 simulated 90-day Q1 paths, unconditional **Baseline Summer** fair value averages **\$17.79/MWh** (Median **\$15.97/MWh**, P99 **\$50.17/MWh**), jumping to **\$34.31/MWh** (P99 **\$87.35/MWh**) under a **Heatwave + Coal Outage** stress regime.
- **2026 BESS Structural Compression vs. Forward Pricing:** Realized Q1 Cap payouts compressed from **\$46.21/MWh** (2022) and **\$31.63/MWh** (2024) down to **\$1.51/MWh** in Q1 2026 as utility-scale BESS capacity shaved routine evening spikes—explaining why forward ASX Q1 2027 QLD Caps (`GQH27`) trade around **~\$12.25–\$12.50/MWh**.

## 2. Empirical Results (Q1 2021–2026)

*Data: Real AEMO `QLD1` dispatch intervals resampled to 30-minute ASX settlement periods + Open-Meteo historical daily max temperatures for Ipswich (`-27.6146, 152.7608`).*

| Q1 Year | Days | Realized Cap Payout (\$/MWh) | Spike Hours (>\$300) | Heatwave Days (≥ 34°C) | Peak Ipswich Temp (°C) | Dominant NEM Market Regime |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **2021** | 90 | \$3.54 | 9.0 | 5 | 37.1°C | Pre-Callide C outage; high baseload coal availability |
| **2022** | 90 | \$46.21 | 35.0 | 2 | 37.5°C | Post-Callide C4 explosion + global coal/gas price shock |
| **2023** | 90 | \$11.21 | 31.5 | 13 | 40.0°C | Extreme heat frequency offset by federal fuel price caps |
| **2024** | 91 | \$31.63 | 58.5 | 4 | 38.1°C | Tight thermal reserve margins & evening solar ramp spikes |
| **2025** | 90 | \$12.21 | 15.5 | 3 | 36.6°C | Early utility-scale BESS commissioning dampens evening peaks |
| **2026** | 90 | \$1.51 | 1.5 | 5 | 38.3°C | Structural BESS peak-shaving compresses routine evening spikes |

### Intraday Cap Payout Concentration (The Queensland Duck Curve)

![QLD Q1 Hourly Duck Curve Cap Payouts](outputs/q1_hourly_duck_curve_cap_payouts.png)

## 3. Regime-Conditioned Monte Carlo Valuation (10,000 Paths)

Priced via a two-regime empirical bootstrap simulation (10,000 simulated 90-day Q1 quarters):

- **Baseline Summer Regime:** Draws daily payouts conditioned on historical SEQ weather frequencies (**5.9%** heatwave days at **\$140.57/MWh** mean vs. **94.1%** normal days at **\$10.02/MWh** mean).
- **Heatwave + Coal Outage Stress Regime:** Models a forced baseload unit trip coinciding with an extreme summer (**2.0x** heatwave frequency and **1.35x** payout severity multiplier).

| Distribution Metric | Baseline Summer (\$/MWh) | Heatwave + Coal Outage (\$/MWh) |
| :--- | :---: | :---: |
| **Fair Value (Mean)** | **\$17.79** | **\$34.31** |
| **Median (P50)** | \$15.97 | \$31.90 |
| **Downside Tail (P10)** | \$5.26 | \$12.53 |
| **Upside Tail (P90)** | \$32.96 | \$59.27 |
| **Extreme Tail (P99)** | \$50.17 | \$87.35 |

![QLD Q1 Cap Monte Carlo Distribution](outputs/q1_cap_monte_carlo_distribution.png)

## 4. Repository Structure & Methodology

```text
qld-300-cap-pricing/
├── 01_ingest_and_clean.py          # AEMO 30-min/5-min harmonizer, Open-Meteo Ipswich weather merge & Chart 1
├── 03_monte_carlo_cap_pricer.py    # 10,000-path regime-conditioned Monte Carlo Cap pricer & Chart 2
├── data/
│   ├── raw/                        # Local AEMO PRICE_AND_DEMAND_202101..202603_QLD1.csv files (gitignored)
│   └── qld_q1_daily_cap_data.parquet
└── outputs/
    ├── q1_hourly_duck_curve_cap_payouts.png
    └── q1_cap_monte_carlo_distribution.png
```

- **Pre- & Post-5MS Harmonization:** Handles AEMO's October 2021 transition from 30-minute native intervals (`202101–202103`) to 5-minute intervals (`202201–202603`), resampling interval-ending timestamps (`closed="right", label="right"`) into 30-minute ASX Cap settlement periods.
- **Inland Weather Signal:** Uses Ipswich / Amberley (`-27.6146, 152.7608`) rather than coastal Brisbane to capture Western Corridor cooling load spikes.

## 5. How to Reproduce

```bash
pip install pandas numpy matplotlib requests pyarrow
python 01_ingest_and_clean.py
python 03_monte_carlo_cap_pricer.py
```

