"""Plotly chart builders for the XLU/SPY dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from .regimes import RISK_OFF, RISK_ON, regime_spans


REGIME_COLORS = {
    RISK_ON: "rgba(80, 160, 235, 0.18)",
    RISK_OFF: "rgba(245, 145, 65, 0.20)",
}
REGIME_FILL_COLORS = {
    RISK_ON: "rgba(37, 99, 235, 0.22)",
    RISK_OFF: "rgba(194, 65, 12, 0.24)",
}


def _add_regime_shading(fig: go.Figure, data: pd.DataFrame) -> None:
    """Add background shading for contiguous Risk-On and Risk-Off spans."""
    for span in regime_spans(data):
        color = REGIME_COLORS.get(str(span["regime"]))
        if color is None:
            continue
        fig.add_vrect(
            x0=span["start"],
            x1=span["end"],
            fillcolor=color,
            line_width=0,
            layer="below",
        )


def _add_threshold_fill_segments(
    fig: go.Figure,
    dates: pd.Series,
    signal: pd.Series,
    threshold: float,
    mask: pd.Series,
    color: str,
) -> None:
    """Fill only contiguous areas between the signal and a threshold."""
    segment_id = mask.ne(mask.shift(fill_value=False)).cumsum()

    for _, segment in pd.DataFrame(
        {"date": dates, "signal": signal, "mask": mask, "segment_id": segment_id}
    ).loc[mask].groupby("segment_id"):
        if segment.empty:
            continue

        fig.add_trace(
            go.Scatter(
                x=pd.concat([segment["date"], segment["date"].iloc[::-1]]),
                y=pd.concat(
                    [
                        segment["signal"],
                        pd.Series(threshold, index=segment.index).iloc[::-1],
                    ]
                ),
                mode="lines",
                fill="toself",
                fillcolor=color,
                line={"width": 0},
                hoverinfo="skip",
                showlegend=False,
            )
        )


def build_spy_price_chart(
    data: pd.DataFrame,
    show_regime_shading: bool = True,
    log_scale: bool = False,
) -> go.Figure:
    """Build the SPY adjusted close chart with optional regime background shading."""
    fig = go.Figure()
    if show_regime_shading:
        _add_regime_shading(fig, data)

    fig.add_trace(
        go.Scatter(
            x=data["date"],
            y=data["SPY_adj_close"],
            mode="lines",
            name="SPY adjusted close",
            line={"color": "#1f2937", "width": 1.8},
        )
    )
    fig.update_layout(
        height=420,
        margin={"l": 48, "r": 24, "t": 34, "b": 24},
        title="SPY adjusted close",
        hovermode="x unified",
        xaxis={"rangeslider": {"visible": False}},
        yaxis={"title": "Price", "type": "log" if log_scale else "linear"},
        template="plotly_white",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
    )
    return fig


def build_z_score_chart(
    data: pd.DataFrame,
    risk_off_threshold: float = 0.75,
    risk_on_threshold: float = -0.75,
    show_raw_z_score: bool = False,
) -> go.Figure:
    """Build the smoothed XLU/SPY z-score chart with thresholds and risk regions."""
    fig = go.Figure()

    y_values = pd.concat(
        [
            data["smoothed_z_score"],
            data["z_score"] if show_raw_z_score else data["smoothed_z_score"],
            pd.Series([risk_on_threshold, risk_off_threshold]),
        ],
        ignore_index=True,
    ).dropna()
    y_min = min(float(y_values.min()), risk_on_threshold) - 0.35 if not y_values.empty else -2
    y_max = max(float(y_values.max()), risk_off_threshold) + 0.35 if not y_values.empty else 2

    if show_raw_z_score:
        fig.add_trace(
            go.Scatter(
                x=data["date"],
                y=data["z_score"],
                mode="lines",
                name="Raw z-score",
                line={"color": "rgba(107, 114, 128, 0.55)", "width": 1},
            )
        )

    signal = data["smoothed_z_score"]
    _add_threshold_fill_segments(
        fig=fig,
        dates=data["date"],
        signal=signal,
        threshold=risk_off_threshold,
        mask=signal >= risk_off_threshold,
        color=REGIME_FILL_COLORS[RISK_OFF],
    )
    _add_threshold_fill_segments(
        fig=fig,
        dates=data["date"],
        signal=signal,
        threshold=risk_on_threshold,
        mask=signal <= risk_on_threshold,
        color=REGIME_FILL_COLORS[RISK_ON],
    )

    fig.add_trace(
        go.Scatter(
            x=data["date"],
            y=data["smoothed_z_score"],
            mode="lines",
            name="Smoothed z-score",
            line={"color": "#0f766e", "width": 2},
        )
    )
    fig.add_hline(y=0, line={"color": "#6b7280", "width": 1, "dash": "dot"})
    fig.add_hline(
        y=risk_off_threshold,
        line={"color": "#c2410c", "width": 1.4, "dash": "dash"},
        annotation_text="Risk-Off",
        annotation_position="top left",
    )
    fig.add_hline(
        y=risk_on_threshold,
        line={"color": "#2563eb", "width": 1.4, "dash": "dash"},
        annotation_text="Risk-On",
        annotation_position="bottom left",
    )
    fig.update_layout(
        height=360,
        margin={"l": 48, "r": 24, "t": 34, "b": 32},
        title="Quarterly-rebalanced XLU/SPY z-score",
        hovermode="x unified",
        xaxis={"matches": None, "rangeslider": {"visible": False}},
        yaxis={"title": "Z-score", "range": [y_min, y_max]},
        template="plotly_white",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
    )
    return fig
