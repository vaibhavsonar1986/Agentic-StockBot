import numpy as np
import pandas as pd

from app.analysis.technical import TechnicalAnalyzer


def _make_ohlcv(n=50, trend="up"):
    """Create synthetic OHLCV data."""
    dates = pd.date_range("2026-01-01", periods=n, freq="D")
    base = 1000.0
    if trend == "up":
        close = base + np.cumsum(np.random.randn(n) * 5 + 2)
    elif trend == "down":
        close = base + np.cumsum(np.random.randn(n) * 5 - 2)
    else:
        close = base + np.cumsum(np.random.randn(n) * 5)

    return pd.DataFrame({
        "open": close - np.random.rand(n) * 10,
        "high": close + np.random.rand(n) * 15,
        "low": close - np.random.rand(n) * 15,
        "close": close,
        "volume": np.random.randint(100000, 1000000, n),
    }, index=dates)


def test_technical_analyzer_returns_score():
    analyzer = TechnicalAnalyzer()
    df = _make_ohlcv(50)
    result = analyzer.analyze(df)

    assert "score" in result
    assert "details" in result
    assert -100 <= result["score"] <= 100


def test_technical_analyzer_uptrend_positive():
    analyzer = TechnicalAnalyzer()
    np.random.seed(42)
    df = _make_ohlcv(100, trend="up")
    result = analyzer.analyze(df)

    # Uptrend should generally give a positive or neutral score
    assert result["score"] >= -50  # not strongly bearish for uptrend


def test_technical_analyzer_empty_df():
    analyzer = TechnicalAnalyzer()
    result = analyzer.analyze(pd.DataFrame())
    assert result["score"] == 0.0


def test_technical_analyzer_insufficient_data():
    analyzer = TechnicalAnalyzer()
    df = _make_ohlcv(5)
    result = analyzer.analyze(df)
    assert result["score"] == 0.0


def test_technical_details_has_indicators():
    analyzer = TechnicalAnalyzer()
    df = _make_ohlcv(50)
    result = analyzer.analyze(df)
    details = result["details"]

    assert isinstance(details, dict)
    assert "rsi" in details
    assert "macd" in details
    assert "ema_50" in details
    assert "current_price" in details
    assert "volume_ratio" in details
