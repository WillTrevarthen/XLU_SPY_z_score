import numpy as np
import pandas as pd

from src.indicators import (
    RATIO_MODE_CHAINED,
    RATIO_MODE_INTRA_QUARTER,
    build_indicator_frame,
    calculate_chained_quarterly_relative_index,
    calculate_quarterly_relative_ratio,
    calculate_z_scores,
)


def test_quarterly_rebasing_uses_first_available_trading_day_per_quarter():
    prices = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02", "2024-01-03", "2024-04-01", "2024-04-02"]),
            "XLU_adj_close": [10.0, 11.0, 20.0, 22.0],
            "SPY_adj_close": [100.0, 105.0, 200.0, 210.0],
        }
    )

    result = calculate_quarterly_relative_ratio(prices)

    assert result.loc[0, "XLU_rebased"] == 1.0
    assert result.loc[0, "SPY_rebased"] == 1.0
    assert result.loc[0, "quarterly_relative_ratio"] == 1.0
    assert result.loc[1, "quarterly_relative_ratio"] == (11.0 / 10.0) / (105.0 / 100.0)
    assert result.loc[2, "quarterly_relative_ratio"] == 1.0
    assert result.loc[3, "quarterly_relative_ratio"] == (22.0 / 20.0) / (210.0 / 200.0)


def test_chained_quarterly_relative_index_keeps_continuity_across_quarters():
    prices = pd.DataFrame(
        {
            "date": pd.to_datetime(
                ["2024-01-02", "2024-01-03", "2024-04-01", "2024-04-02"]
            ),
            "XLU_adj_close": [10.0, 11.0, 20.0, 22.0],
            "SPY_adj_close": [100.0, 105.0, 200.0, 210.0],
        }
    )

    result = calculate_chained_quarterly_relative_index(prices)
    first_quarter_end = (11.0 / 10.0) / (105.0 / 100.0)

    assert result.loc[0, "quarterly_relative_ratio"] == 1.0
    assert result.loc[1, "quarterly_relative_ratio"] == first_quarter_end
    assert result.loc[2, "quarterly_relative_ratio"] == first_quarter_end
    assert result.loc[3, "quarterly_relative_ratio"] == first_quarter_end * (
        (22.0 / 20.0) / (210.0 / 200.0)
    )


def test_z_score_calculation_uses_rolling_window_and_smoothing():
    data = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=5, freq="D"),
            "quarterly_relative_ratio": [1.0, 2.0, 3.0, 4.0, 5.0],
        }
    )

    result = calculate_z_scores(data, z_window=3, smoothing_window=2)

    assert np.isnan(result.loc[0, "z_score"])
    assert np.isnan(result.loc[1, "z_score"])
    expected_first = (3.0 - 2.0) / np.std([1.0, 2.0, 3.0], ddof=0)
    expected_second = (4.0 - 3.0) / np.std([2.0, 3.0, 4.0], ddof=0)
    assert np.isclose(result.loc[2, "z_score"], expected_first)
    assert np.isclose(result.loc[3, "z_score"], expected_second)
    assert np.isclose(result.loc[3, "smoothed_z_score"], (expected_first + expected_second) / 2)


def test_build_indicator_frame_supports_ratio_modes():
    prices = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02", "2024-01-03", "2024-04-01", "2024-04-02"]),
            "XLU_adj_close": [10.0, 11.0, 20.0, 22.0],
            "SPY_adj_close": [100.0, 105.0, 200.0, 210.0],
        }
    )

    chained = build_indicator_frame(prices, z_window=2, ratio_mode=RATIO_MODE_CHAINED)
    intra_quarter = build_indicator_frame(prices, z_window=2, ratio_mode=RATIO_MODE_INTRA_QUARTER)

    assert chained.loc[2, "quarterly_relative_ratio"] != intra_quarter.loc[2, "quarterly_relative_ratio"]
