# XLU/SPY Quarterly Rebalanced Z-Score Dashboard

This Streamlit dashboard is a visual research tool for comparing SPY price action with a quarterly-rebalanced XLU/SPY relative-strength z-score.

It downloads adjusted close prices for XLU and SPY, rebases both tickers to 1.0 at the first available trading day of each calendar quarter, calculates the XLU/SPY relative ratio, converts that ratio into a rolling z-score, smooths the z-score, and classifies the result into Risk-On, Neutral, or Risk-Off regimes.

The MVP is chart-only. It does not include trading execution, alerts, allocation logic, or a backtest.

## Install

```bash
cd xlu_spy_dashboard
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

## Test

```bash
pytest
```

## Dashboard Controls

- Start date and end date
- Z-score rolling window
- Smoothing window
- Risk-off and risk-on thresholds
- Manual data refresh
- Raw z-score overlay
- Regime shading
- SPY log scale

## Calculation Summary

For each calendar quarter:

```text
XLU_rebased = XLU_adj_close / XLU_adj_close_at_quarter_start
SPY_rebased = SPY_adj_close / SPY_adj_close_at_quarter_start
quarterly_relative_ratio = XLU_rebased / SPY_rebased
```

The z-score is:

```text
z_score = (quarterly_relative_ratio - rolling_mean) / rolling_std
smoothed_z_score = rolling_mean(z_score, smoothing_window)
```

Default regimes:

- Risk-Off: smoothed z-score >= +0.75
- Risk-On: smoothed z-score <= -0.75
- Neutral: between the thresholds
