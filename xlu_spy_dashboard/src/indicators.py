"""Indicator calculations for quarterly XLU/SPY relative strength."""

from __future__ import annotations

import numpy as np
import pandas as pd


RATIO_MODE_INTRA_QUARTER = "Quarter reset ratio"
RATIO_MODE_CHAINED = "Chained quarterly relative index"
RATIO_MODE_RAW = "Raw XLU/SPY ratio"
RATIO_MODES = (RATIO_MODE_CHAINED, RATIO_MODE_INTRA_QUARTER, RATIO_MODE_RAW)


def calculate_quarterly_relative_ratio(prices: pd.DataFrame) -> pd.DataFrame:
    """Calculate quarterly-rebased XLU/SPY relative performance.

    Each calendar quarter uses the first available trading day as the rebasing
    anchor for both tickers.
    """
    required = {"date", "XLU_adj_close", "SPY_adj_close"}
    missing = required.difference(prices.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

    df = prices.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.dropna(subset=["XLU_adj_close", "SPY_adj_close"]).sort_values("date")
    df["quarter"] = df["date"].dt.to_period("Q")

    quarter_start_prices = df.groupby("quarter")[["XLU_adj_close", "SPY_adj_close"]].transform("first")
    df["XLU_rebased"] = df["XLU_adj_close"] / quarter_start_prices["XLU_adj_close"]
    df["SPY_rebased"] = df["SPY_adj_close"] / quarter_start_prices["SPY_adj_close"]
    df["quarterly_relative_ratio"] = df["XLU_rebased"] / df["SPY_rebased"]

    return df.drop(columns=["quarter"])


def calculate_chained_quarterly_relative_index(prices: pd.DataFrame) -> pd.DataFrame:
    """Calculate a continuous relative index from quarterly-rebased returns.

    Within each quarter XLU and SPY are rebased to the first available trading
    day, but each quarter's relative performance is chained onto the prior
    quarter's ending index value. This is often what chart authors mean by a
    quarterly-rebalanced relative-strength series.
    """
    df = calculate_quarterly_relative_ratio(prices)
    df["quarter"] = df["date"].dt.to_period("Q")
    df["quarter_end_ratio"] = df.groupby("quarter")["quarterly_relative_ratio"].transform("last")
    quarter_factors = df.groupby("quarter")["quarter_end_ratio"].first()
    prior_quarter_chain = quarter_factors.shift(fill_value=1.0).cumprod()
    df["prior_quarter_chain"] = df["quarter"].map(prior_quarter_chain)
    df["quarterly_relative_ratio"] = df["prior_quarter_chain"] * df["quarterly_relative_ratio"]
    df["XLU_rebased"] = df["prior_quarter_chain"] * df["XLU_rebased"]
    df["SPY_rebased"] = df["SPY_rebased"]
    return df.drop(columns=["quarter", "quarter_end_ratio", "prior_quarter_chain"])


def calculate_raw_relative_ratio(prices: pd.DataFrame) -> pd.DataFrame:
    """Calculate the raw adjusted-close XLU/SPY ratio scaled to start at 1.0."""
    df = prices.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.dropna(subset=["XLU_adj_close", "SPY_adj_close"]).sort_values("date")
    raw_ratio = df["XLU_adj_close"] / df["SPY_adj_close"]
    df["XLU_rebased"] = df["XLU_adj_close"] / df["XLU_adj_close"].iloc[0]
    df["SPY_rebased"] = df["SPY_adj_close"] / df["SPY_adj_close"].iloc[0]
    df["quarterly_relative_ratio"] = raw_ratio / raw_ratio.iloc[0]
    return df


def calculate_z_scores(
    indicator_data: pd.DataFrame,
    z_window: int = 252,
    smoothing_window: int = 21,
) -> pd.DataFrame:
    """Calculate rolling and smoothed z-scores for the quarterly relative ratio."""
    if z_window < 2:
        raise ValueError("z_window must be at least 2.")
    if smoothing_window < 1:
        raise ValueError("smoothing_window must be at least 1.")
    if "quarterly_relative_ratio" not in indicator_data.columns:
        raise ValueError("Missing quarterly_relative_ratio column.")

    df = indicator_data.copy()
    ratio = df["quarterly_relative_ratio"]
    rolling_mean = ratio.rolling(window=z_window, min_periods=z_window).mean()
    rolling_std = ratio.rolling(window=z_window, min_periods=z_window).std(ddof=0)

    df["z_score"] = (ratio - rolling_mean) / rolling_std.replace(0, np.nan)
    df["smoothed_z_score"] = (
        df["z_score"].rolling(window=smoothing_window, min_periods=1).mean()
    )
    return df


def build_indicator_frame(
    prices: pd.DataFrame,
    z_window: int = 252,
    smoothing_window: int = 21,
    ratio_mode: str = RATIO_MODE_CHAINED,
) -> pd.DataFrame:
    """Build the full indicator dataframe from adjusted close price data."""
    if ratio_mode == RATIO_MODE_CHAINED:
        relative = calculate_chained_quarterly_relative_index(prices)
    elif ratio_mode == RATIO_MODE_INTRA_QUARTER:
        relative = calculate_quarterly_relative_ratio(prices)
    elif ratio_mode == RATIO_MODE_RAW:
        relative = calculate_raw_relative_ratio(prices)
    else:
        raise ValueError(f"Unsupported ratio mode: {ratio_mode}")
    return calculate_z_scores(relative, z_window=z_window, smoothing_window=smoothing_window)
