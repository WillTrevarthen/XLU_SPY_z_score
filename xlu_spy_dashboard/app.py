"""Streamlit dashboard for the XLU/SPY quarterly z-score crash indicator."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src.data_loader import download_adjusted_close_data
from src.indicators import RATIO_MODES, build_indicator_frame
from src.plotting import build_spy_price_chart, build_z_score_chart
from src.regimes import add_regimes


DEFAULT_START_DATE = date(1998, 1, 1)


@st.cache_data(show_spinner=False)
def load_market_data(start_date: date, end_date: date, cache_key: int) -> tuple[pd.DataFrame, str]:
    """Load market data with a manual cache-busting key for refreshes."""
    del cache_key
    data, updated_at = download_adjusted_close_data(
        start_date=start_date,
        end_date=end_date + timedelta(days=1),
    )
    return data, updated_at.strftime("%Y-%m-%d %H:%M:%S")


def _latest_valid_row(data: pd.DataFrame) -> pd.Series:
    """Return the latest row with a valid smoothed z-score when available."""
    valid = data.dropna(subset=["smoothed_z_score"])
    if valid.empty:
        return data.iloc[-1]
    return valid.iloc[-1]


def _format_metric(value: object, prefix: str = "", decimals: int = 2) -> str:
    """Format dashboard metric values consistently."""
    if value is None or pd.isna(value):
        return "N/A"
    return f"{prefix}{float(value):,.{decimals}f}"


def main() -> None:
    """Render the Streamlit dashboard."""
    st.set_page_config(
        page_title="XLU/SPY Z-Score Dashboard",
        layout="wide",
    )

    st.title("XLU/SPY Quarterly Rebalanced Z-Score Crash Indicator")
    st.caption(
        "A visual research dashboard for comparing SPY price action with a "
        "quarterly-rebased XLU/SPY relative-strength z-score."
    )

    if "refresh_key" not in st.session_state:
        st.session_state.refresh_key = 0

    with st.sidebar:
        st.header("Controls")
        start_date = st.date_input("Start date", value=DEFAULT_START_DATE)
        end_date = st.date_input("End date", value=date.today())
        ratio_mode = st.selectbox("Ratio calculation", options=RATIO_MODES, index=0)
        z_window = st.number_input("Z-score window", min_value=2, max_value=1000, value=252, step=1)
        smoothing_window = st.number_input("Smoothing window", min_value=1, max_value=252, value=21, step=1)
        risk_off_threshold = st.number_input("Risk-off threshold", value=0.75, step=0.05, format="%.2f")
        risk_on_threshold = st.number_input("Risk-on threshold", value=-0.75, step=0.05, format="%.2f")
        show_raw_z_score = st.toggle("Show raw z-score", value=False)
        show_regime_shading = st.toggle("Show regime shading", value=True)
        log_scale = st.toggle("Log scale for SPY", value=False)
        if st.button("Refresh data", use_container_width=True):
            st.session_state.refresh_key += 1
            st.cache_data.clear()

    if start_date >= end_date:
        st.error("Start date must be earlier than end date.")
        return
    if risk_on_threshold >= risk_off_threshold:
        st.error("Risk-on threshold must be lower than risk-off threshold.")
        return

    with st.spinner("Loading XLU and SPY adjusted close data..."):
        prices, updated_at = load_market_data(start_date, end_date, st.session_state.refresh_key)

    indicator_data = build_indicator_frame(
        prices,
        z_window=int(z_window),
        smoothing_window=int(smoothing_window),
        ratio_mode=ratio_mode,
    )
    indicator_data = add_regimes(
        indicator_data,
        risk_off_threshold=float(risk_off_threshold),
        risk_on_threshold=float(risk_on_threshold),
    )

    latest = _latest_valid_row(indicator_data)
    metric_cols = st.columns(6)
    metric_cols[0].metric("Latest SPY", _format_metric(latest["SPY_adj_close"], "$"))
    metric_cols[1].metric("Latest XLU", _format_metric(latest["XLU_adj_close"], "$"))
    metric_cols[2].metric("XLU/SPY ratio", _format_metric(latest["quarterly_relative_ratio"], decimals=4))
    metric_cols[3].metric("Smoothed z-score", _format_metric(latest["smoothed_z_score"]))
    metric_cols[4].metric("Current regime", str(latest["regime"]))
    metric_cols[5].metric("Last updated", updated_at)

    st.plotly_chart(
        build_spy_price_chart(
            indicator_data,
            show_regime_shading=show_regime_shading,
            log_scale=log_scale,
        ),
        use_container_width=True,
    )
    st.plotly_chart(
        build_z_score_chart(
            indicator_data,
            risk_off_threshold=float(risk_off_threshold),
            risk_on_threshold=float(risk_on_threshold),
            show_raw_z_score=show_raw_z_score,
        ),
        use_container_width=True,
    )

    with st.expander("Latest observations"):
        st.dataframe(indicator_data.tail(20), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
