# Quantitative Pricing & Tail-Risk Analysis of Queensland $300/MWh Electricity Caps

A Python quantitative research pipeline modeling **ASX Australian Electricity $300/MWh Cap contracts** in the Queensland region (`QLD1`) of the National Electricity Market (NEM). Using 5-minute AEMO dispatch data and inland South East Queensland (Ipswich) temperature records (2022–2026), this project quantifies intraday solar-ramp price concentration and simulates Q1 option fair values across weather and baseload outage regimes.

---

## Executive Summary & Key Findings

1. **Extreme Evening Peak Concentration:** **96.8%** of all historical January Queensland $300 Cap payouts occur during the **4:00 PM – 9:59 PM (AEST)** window as rooftop/utility solar generation drops off and thermal/gas peakers set marginal prices.
2. **Non-Linear Regime Sensitivity:** Conditioning a 10,000-path Monte Carlo simulation on inland heatwave frequency ($\ge 34^\circ\text{C}$ in Ipswich) and baseload supply tightness nearly **doubles expected Cap fair value from $28.62/MWh to $55.68/MWh** (+94.5%), shifting the 99th-percentile tail from **$62.59/MWh** to **$111.19/MWh**.
3. **Structural Battery Storage (BESS) Compression:** Despite peak temperatures reaching **38.3°C** in January 2026, realized Cap payouts fell to **$4.37/MWh** (1.5 spike hours) compared to **$66.91/MWh** (29.5 spike hours) in January 2024—reflecting how newly commissioned grid-scale battery storage and baseload unit availability dampen short-duration evening price spikes.

---

## Historical Summary (Real AEMO `QLD1` January Data, 2022–2026)

| Year | Sample Days | Realized Cap Fair Value ($/MWh) | Total Spike Hours (> $300/MWh) | Inland Heatwave Days ($\ge 34^\circ\text{C}$) | Peak Ipswich Temp (°C) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **2022** | 31 | $31.55 | 10.5 | 0 | 33.1°C |
| **2023** | 31 | $6.24 | 7.5 | 3 | 35.9°C |
| **2024** | 31 | $66.91 | 29.5 | 3 | 38.1°C |
| **2025** | 31 | $33.72 | 9.5 | 3 | 36.6°C |
| **2026** | 31 | $4.37 | 1.5 | 2 | 38.3°C |

---

## Monte Carlo Q1 $300 Cap Valuation (10,000 Simulated Paths)

| Valuation Metric | Baseline Summer ($/MWh) | Heatwave + Coal Outage Regime ($/MWh) |
| :--- | :---: | :---: |
| **Fair Value (Mean)** | **$28.62** | **$55.68** |
| **Median (P50)** | $27.24 | $53.97 |
| **Downside Tail (P10)** | $13.27 | $30.19 |
| **Upside Tail (P90)** | $45.53 | $83.17 |
| **Extreme Tail (P99)** | $62.59 | $111.19 |

---

## Visual Outputs

### 1. Intraday Solar "Duck Curve" & Cap Payout Concentration
![Hourly Cap Payout Concentration](q1_hourly_duck_curve_cap_payouts.png)

### 2. Regime-Conditioned Monte Carlo Valuation Distribution
![Monte Carlo Cap Valuation Distribution](q1_cap_monte_carlo_distribution.png)

---

## Methodology & Repository Structure

* **`01_ingest_and_clean.py`**: Ingests raw 5-minute AEMO `QLD1` dispatch CSVs, resamples interval-ending prices into 30-minute ASX Cap settlement intervals (`max(0, Spot_30m - 300)`), merges daily maximum temperature records for Ipswich (`-27.61°N, 152.76°E`) via Open-Meteo, and generates the intraday payout profile chart.
* **`03_monte_carlo_cap_pricer.py`**: Runs a 10,000-path regime-conditioned bootstrap simulation comparing baseline summer conditions against stressed heatwave + coal outage scenarios.

### Model Limitations & Future Extensions
* **Static BESS Penetration:** Historical bootstrapping weights older years equally with 2026; incorporating explicit AEMO `DISPATCH_UNIT_SCADA` battery dispatch and coal unit outage schedules (`MT PASA`) is the next planned extension.
* **Full Q1 Coverage:** Extending the raw CSV ingestion across February and March (`02` and `03`) captures late-summer cyclone/humidity events and interconnector (`QNI`) constraints.

---

## Quickstart

```bash
pip install pandas numpy matplotlib requests pyarrow
# Place AEMO PRICE_AND_DEMAND_*_QLD1.csv files into data/raw/
python 01_ingest_and_clean.py
python 03_monte_carlo_cap_pricer.py
