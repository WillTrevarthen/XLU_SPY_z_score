"""FastAPI data service for the React ETF/SPY dashboard."""

from __future__ import annotations

from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Annotated

import numpy as np
import pandas as pd
import yfinance as yf
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles


BENCHMARK_TICKER = "SPY"
DEFAULT_COMPARE_TICKER = "XLU"
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="ETF/SPY Dashboard API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _clean_ticker(ticker: str) -> str:
    """Normalize a ticker string for yfinance lookup."""
    cleaned = ticker.strip().upper()
    if not cleaned:
        raise ValueError("comparison ticker is required.")
    return cleaned


def _extract_adjusted_close(raw: pd.DataFrame, compare_ticker: str) -> pd.DataFrame:
    """Normalize yfinance output to date, comparison ETF, and SPY adjusted close."""
    if raw.empty:
        raise ValueError("No data returned from yfinance.")

    if isinstance(raw.columns, pd.MultiIndex):
        prices = raw["Adj Close"] if "Adj Close" in raw.columns.get_level_values(0) else raw["Close"]
    else:
        column = "Adj Close" if "Adj Close" in raw.columns else "Close"
        prices = raw[[column]].copy()
        prices.columns = [compare_ticker]

    required = [compare_ticker, BENCHMARK_TICKER]
    missing = [ticker for ticker in required if ticker not in prices.columns]
    if missing:
        raise ValueError(f"Missing adjusted close data for: {', '.join(missing)}")

    prices = prices.loc[:, required].rename(
        columns={compare_ticker: "compareAdjClose", BENCHMARK_TICKER: "spyAdjClose"}
    )
    prices.index = pd.to_datetime(prices.index).tz_localize(None)
    prices = prices.dropna(how="any").sort_index()
    prices.index.name = "date"
    if prices.empty:
        raise ValueError(f"No overlapping {compare_ticker}/SPY observations.")
    return prices.reset_index()


@lru_cache(maxsize=16)
def _download_prices(
    compare_ticker: str,
    start_date: str,
    end_date: str,
    refresh_bucket: int,
) -> tuple[pd.DataFrame, str]:
    """Download adjusted close data, cached in 15-minute refresh buckets."""
    del refresh_bucket
    raw = yf.download(
        tickers=[compare_ticker, BENCHMARK_TICKER],
        start=start_date,
        end=(pd.Timestamp(end_date) + pd.Timedelta(days=1)).date().isoformat(),
        auto_adjust=False,
        progress=False,
        group_by="column",
        threads=True,
    )
    return _extract_adjusted_close(raw, compare_ticker), datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _add_chained_quarterly_relative_index(prices: pd.DataFrame) -> pd.DataFrame:
    """Create a continuous relative index from quarterly-rebased ETF/SPY returns."""
    df = prices.copy()
    df["quarter"] = df["date"].dt.to_period("Q")
    quarter_start = df.groupby("quarter")[["compareAdjClose", "spyAdjClose"]].transform("first")
    compare_rebased = df["compareAdjClose"] / quarter_start["compareAdjClose"]
    spy_rebased = df["spyAdjClose"] / quarter_start["spyAdjClose"]
    intra_quarter_ratio = compare_rebased / spy_rebased

    quarter_end_ratio = intra_quarter_ratio.groupby(df["quarter"]).transform("last")
    quarter_factors = quarter_end_ratio.groupby(df["quarter"]).first()
    prior_quarter_chain = quarter_factors.shift(fill_value=1.0).cumprod()

    df["relativeRatio"] = df["quarter"].map(prior_quarter_chain) * intra_quarter_ratio
    return df.drop(columns=["quarter"])


def _add_indicators(prices: pd.DataFrame, z_window: int, smoothing_window: int) -> pd.DataFrame:
    """Add z-score and smoothed z-score columns."""
    df = _add_chained_quarterly_relative_index(prices)
    rolling_mean = df["relativeRatio"].rolling(window=z_window, min_periods=z_window).mean()
    rolling_std = df["relativeRatio"].rolling(window=z_window, min_periods=z_window).std(ddof=0)
    df["zScore"] = (df["relativeRatio"] - rolling_mean) / rolling_std.replace(0, np.nan)
    df["smoothedZScore"] = df["zScore"].rolling(window=smoothing_window, min_periods=1).mean()
    return df.replace({np.nan: None})


def _classify(value: float | None, risk_off: float, risk_on: float) -> str:
    """Classify the smoothed z-score into a regime label."""
    if value is None:
        return "Neutral"
    if value >= risk_off:
        return "Risk-Off"
    if value <= risk_on:
        return "Risk-On"
    return "Neutral"


@app.get("/api/market-data")
def market_data(
    compare: Annotated[str, Query(min_length=1, max_length=12, pattern=r"^[A-Za-z0-9.\-]+$")] = DEFAULT_COMPARE_TICKER,
    start: Annotated[str, Query(pattern=r"^\d{4}-\d{2}-\d{2}$")] = "1998-01-01",
    end: Annotated[str, Query(pattern=r"^\d{4}-\d{2}-\d{2}$")] = date.today().isoformat(),
    z_window: Annotated[int, Query(ge=2, le=1000)] = 252,
    smoothing_window: Annotated[int, Query(ge=1, le=252)] = 21,
    risk_off: float = 0.75,
    risk_on: float = -0.75,
    refresh_token: int | None = None,
) -> dict[str, object]:
    """Return aligned prices, indicators, regimes, and latest summary values."""
    if risk_on >= risk_off:
        raise HTTPException(status_code=400, detail="risk_on must be lower than risk_off.")

    try:
        compare_ticker = _clean_ticker(compare)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    refresh_bucket = refresh_token or int(datetime.now().timestamp() // 900)
    try:
        prices, updated_at = _download_prices(compare_ticker, start, end, refresh_bucket)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    data = _add_indicators(prices, z_window, smoothing_window)
    data["regime"] = data["smoothedZScore"].apply(lambda value: _classify(value, risk_off, risk_on))
    data["date"] = data["date"].dt.strftime("%Y-%m-%d")

    records = data.to_dict(orient="records")
    valid_rows = [row for row in records if row["smoothedZScore"] is not None]
    latest = valid_rows[-1] if valid_rows else records[-1]

    return {
        "updatedAt": updated_at,
        "refreshIntervalSeconds": 900,
        "records": records,
        "latest": latest,
        "comparison": {"compare": compare_ticker, "benchmark": BENCHMARK_TICKER},
        "parameters": {
            "compare": compare_ticker,
            "benchmark": BENCHMARK_TICKER,
            "start": start,
            "end": end,
            "zWindow": z_window,
            "smoothingWindow": smoothing_window,
            "riskOff": risk_off,
            "riskOn": risk_on,
        },
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
