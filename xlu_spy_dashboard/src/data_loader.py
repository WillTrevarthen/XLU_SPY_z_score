"""Data loading utilities for XLU/SPY adjusted close prices."""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd
import yfinance as yf


TICKERS = ("XLU", "SPY")


def _extract_adjusted_close(raw: pd.DataFrame) -> pd.DataFrame:
    """Return a clean dataframe containing adjusted close prices for XLU and SPY."""
    if raw.empty:
        raise ValueError("No data returned from yfinance.")

    if isinstance(raw.columns, pd.MultiIndex):
        if "Adj Close" in raw.columns.get_level_values(0):
            prices = raw["Adj Close"].copy()
        elif "Close" in raw.columns.get_level_values(0):
            prices = raw["Close"].copy()
        else:
            raise ValueError("Downloaded data does not include adjusted close prices.")
    else:
        column = "Adj Close" if "Adj Close" in raw.columns else "Close"
        prices = raw[[column]].copy()
        prices.columns = [TICKERS[0]]

    missing = [ticker for ticker in TICKERS if ticker not in prices.columns]
    if missing:
        raise ValueError(f"Missing adjusted close data for: {', '.join(missing)}")

    prices = prices.loc[:, list(TICKERS)].rename(
        columns={"XLU": "XLU_adj_close", "SPY": "SPY_adj_close"}
    )
    prices.index = pd.to_datetime(prices.index).tz_localize(None)
    prices = prices.dropna(how="any").sort_index()
    prices.index.name = "date"

    if prices.empty:
        raise ValueError("No overlapping adjusted close observations for XLU and SPY.")

    return prices.reset_index()


def download_adjusted_close_data(
    start_date: str | date = "1998-01-01",
    end_date: str | date | None = None,
) -> tuple[pd.DataFrame, datetime]:
    """Download aligned adjusted close prices for XLU and SPY from yfinance.

    yfinance treats the end date as exclusive, so callers that pass a date should
    generally use tomorrow if they need to force inclusion of today's completed bar.
    """
    raw = yf.download(
        tickers=list(TICKERS),
        start=start_date,
        end=end_date,
        auto_adjust=False,
        progress=False,
        group_by="column",
        threads=True,
    )
    return _extract_adjusted_close(raw), datetime.now()
