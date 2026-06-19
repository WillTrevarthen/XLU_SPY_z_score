"""Regime classification helpers for XLU/SPY z-score signals."""

from __future__ import annotations

import pandas as pd


RISK_ON = "Risk-On"
NEUTRAL = "Neutral"
RISK_OFF = "Risk-Off"


def classify_regime(
    value: float | None,
    risk_off_threshold: float = 0.75,
    risk_on_threshold: float = -0.75,
) -> str:
    """Classify one z-score value into Risk-On, Neutral, or Risk-Off."""
    if risk_on_threshold >= risk_off_threshold:
        raise ValueError("risk_on_threshold must be lower than risk_off_threshold.")
    if value is None or pd.isna(value):
        return NEUTRAL
    if value >= risk_off_threshold:
        return RISK_OFF
    if value <= risk_on_threshold:
        return RISK_ON
    return NEUTRAL


def add_regimes(
    data: pd.DataFrame,
    risk_off_threshold: float = 0.75,
    risk_on_threshold: float = -0.75,
    signal_column: str = "smoothed_z_score",
) -> pd.DataFrame:
    """Append a regime column using the selected z-score signal column."""
    if signal_column not in data.columns:
        raise ValueError(f"Missing signal column: {signal_column}")

    df = data.copy()
    df["regime"] = df[signal_column].apply(
        lambda value: classify_regime(value, risk_off_threshold, risk_on_threshold)
    )
    return df


def regime_spans(data: pd.DataFrame) -> list[dict[str, object]]:
    """Return contiguous date spans for non-neutral regimes."""
    if not {"date", "regime"}.issubset(data.columns):
        raise ValueError("data must contain date and regime columns.")

    df = data[["date", "regime"]].dropna().copy()
    df["date"] = pd.to_datetime(df["date"])
    spans: list[dict[str, object]] = []

    current_regime = None
    start_date = None
    previous_date = None

    for row in df.itertuples(index=False):
        if row.regime != current_regime:
            if current_regime not in (None, NEUTRAL):
                spans.append({"start": start_date, "end": previous_date, "regime": current_regime})
            current_regime = row.regime
            start_date = row.date
        previous_date = row.date

    if current_regime not in (None, NEUTRAL):
        spans.append({"start": start_date, "end": previous_date, "regime": current_regime})

    return spans
