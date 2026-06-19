import pandas as pd
import pytest

from src.regimes import NEUTRAL, RISK_OFF, RISK_ON, add_regimes, classify_regime, regime_spans


def test_classify_regime_thresholds():
    assert classify_regime(0.75) == RISK_OFF
    assert classify_regime(-0.75) == RISK_ON
    assert classify_regime(0.0) == NEUTRAL
    assert classify_regime(None) == NEUTRAL


def test_classify_regime_rejects_crossed_thresholds():
    with pytest.raises(ValueError):
        classify_regime(0.0, risk_off_threshold=-0.5, risk_on_threshold=0.5)


def test_add_regimes_and_spans():
    data = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=5, freq="D"),
            "smoothed_z_score": [-1.0, -0.8, 0.0, 0.8, 0.9],
        }
    )

    result = add_regimes(data)
    assert result["regime"].tolist() == [RISK_ON, RISK_ON, NEUTRAL, RISK_OFF, RISK_OFF]

    spans = regime_spans(result)
    assert spans == [
        {"start": pd.Timestamp("2024-01-01"), "end": pd.Timestamp("2024-01-02"), "regime": RISK_ON},
        {"start": pd.Timestamp("2024-01-04"), "end": pd.Timestamp("2024-01-05"), "regime": RISK_OFF},
    ]
