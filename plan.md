# XLU/SPY Dashboard Plan

## Objective

Build a Streamlit MVP for visually evaluating whether spikes in a quarterly-rebalanced XLU/SPY relative-strength z-score appear before or during SPY weakness.

## Scope

- Use `yfinance` adjusted close data for XLU and SPY from 1998-01-01 through the latest available trading date.
- Calculate quarterly-rebased XLU and SPY performance, then the XLU/SPY quarterly relative ratio.
- Calculate a configurable rolling z-score and smoothed z-score.
- Classify Risk-On, Neutral, and Risk-Off regimes using configurable thresholds.
- Display status cards and two vertically stacked, date-aligned Plotly charts in Streamlit.
- Keep the MVP chart-only: no trading execution, alerts, allocation, or backtest.

## Implementation Steps

1. Create the requested project structure under `xlu_spy_dashboard/`.
2. Implement cached yfinance loading and adjusted-close normalization in `src/data_loader.py`.
3. Implement quarterly rebasing and z-score calculations in `src/indicators.py`.
4. Implement regime classification and contiguous regime span helpers in `src/regimes.py`.
5. Implement Plotly chart builders in `src/plotting.py`.
6. Build the Streamlit dashboard in `app.py` with sidebar controls, refresh behavior, cards, and charts.
7. Add unit tests for rebasing, z-score calculation, and regime classification.
8. Add `requirements.txt` and a README with setup/run instructions.
9. Run tests and a syntax/import check.

## Verification

- Unit tests pass with `pytest`.
- Core modules import without errors.
- Indicator calculations avoid future data by using rolling windows only on current and prior observations.
