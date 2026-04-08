import logging

import pandas as pd

logger = logging.getLogger(__name__)


class TechnicalAnalyzer:
    """Computes technical indicators and returns a signal score (-100 to +100)."""

    def analyze(self, df: pd.DataFrame) -> dict:
        """
        Analyze OHLCV DataFrame.

        Args:
            df: DataFrame with columns: open, high, low, close, volume
                Index should be datetime.

        Returns:
            dict with 'score' (-100 to +100) and 'details' (indicator values)
        """
        if df is None or df.empty or len(df) < 20:
            return {"score": 0.0, "details": "Insufficient data"}

        try:
            import pandas_ta as ta
            indicators = self._compute_with_pandas_ta(df)
        except ImportError:
            indicators = self._compute_manual(df)

        score = self._score_indicators(indicators)
        return {"score": round(score, 2), "details": indicators}

    def _compute_with_pandas_ta(self, df: pd.DataFrame) -> dict:
        """Compute indicators using pandas_ta library."""
        import pandas_ta as ta

        close = df["close"]
        result = {}

        # RSI
        rsi = ta.rsi(close, length=14)
        result["rsi"] = float(rsi.iloc[-1]) if rsi is not None and not rsi.empty else 50.0

        # MACD
        macd = ta.macd(close)
        if macd is not None and not macd.empty:
            result["macd"] = float(macd.iloc[-1, 0])
            result["macd_signal"] = float(macd.iloc[-1, 1])
            result["macd_hist"] = float(macd.iloc[-1, 2])
        else:
            result["macd"] = result["macd_signal"] = result["macd_hist"] = 0.0

        # Bollinger Bands
        bbands = ta.bbands(close, length=20)
        if bbands is not None and not bbands.empty:
            result["bb_upper"] = float(bbands.iloc[-1, 0])
            result["bb_mid"] = float(bbands.iloc[-1, 1])
            result["bb_lower"] = float(bbands.iloc[-1, 2])
        else:
            result["bb_upper"] = result["bb_mid"] = result["bb_lower"] = float(close.iloc[-1])

        # EMAs
        for period in [20, 50, 200]:
            ema = ta.ema(close, length=period)
            result[f"ema_{period}"] = float(ema.iloc[-1]) if ema is not None and not ema.empty else float(close.iloc[-1])

        result["current_price"] = float(close.iloc[-1])

        # Volume analysis
        vol = df["volume"]
        result["avg_volume_20"] = float(vol.tail(20).mean())
        result["current_volume"] = float(vol.iloc[-1])
        result["volume_ratio"] = result["current_volume"] / result["avg_volume_20"] if result["avg_volume_20"] > 0 else 1.0

        return result

    def _compute_manual(self, df: pd.DataFrame) -> dict:
        """Fallback: compute basic indicators without pandas_ta."""
        close = df["close"]
        result = {}

        # Simple RSI calculation
        delta = close.diff()
        gain = delta.where(delta > 0, 0).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss.replace(0, float("inf"))
        rsi = 100 - (100 / (1 + rs))
        result["rsi"] = float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else 50.0

        # Simple MACD
        ema12 = close.ewm(span=12).mean()
        ema26 = close.ewm(span=26).mean()
        macd_line = ema12 - ema26
        signal_line = macd_line.ewm(span=9).mean()
        result["macd"] = float(macd_line.iloc[-1])
        result["macd_signal"] = float(signal_line.iloc[-1])
        result["macd_hist"] = float((macd_line - signal_line).iloc[-1])

        # Bollinger Bands
        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        result["bb_upper"] = float((sma20 + 2 * std20).iloc[-1])
        result["bb_mid"] = float(sma20.iloc[-1])
        result["bb_lower"] = float((sma20 - 2 * std20).iloc[-1])

        # EMAs
        for period in [20, 50, 200]:
            ema = close.ewm(span=period).mean()
            result[f"ema_{period}"] = float(ema.iloc[-1])

        result["current_price"] = float(close.iloc[-1])

        # Volume
        vol = df["volume"]
        result["avg_volume_20"] = float(vol.tail(20).mean())
        result["current_volume"] = float(vol.iloc[-1])
        result["volume_ratio"] = result["current_volume"] / result["avg_volume_20"] if result["avg_volume_20"] > 0 else 1.0

        return result

    def _score_indicators(self, ind: dict) -> float:
        """Convert indicator values to a -100 to +100 score."""
        if isinstance(ind, str):
            return 0.0

        signals = []

        # RSI signal: <30 = oversold (bullish), >70 = overbought (bearish)
        rsi = ind.get("rsi", 50)
        if rsi < 30:
            signals.append(("rsi", 30.0))
        elif rsi < 40:
            signals.append(("rsi", 15.0))
        elif rsi > 70:
            signals.append(("rsi", -30.0))
        elif rsi > 60:
            signals.append(("rsi", -15.0))
        else:
            signals.append(("rsi", 0.0))

        # MACD signal: histogram positive = bullish
        macd_hist = ind.get("macd_hist", 0)
        if macd_hist > 0:
            signals.append(("macd", min(25.0, macd_hist * 10)))
        else:
            signals.append(("macd", max(-25.0, macd_hist * 10)))

        # Price vs EMA: above EMA = bullish
        price = ind.get("current_price", 0)
        ema_50 = ind.get("ema_50", price)
        if ema_50 > 0:
            ema_diff_pct = (price - ema_50) / ema_50 * 100
            signals.append(("ema", max(-20.0, min(20.0, ema_diff_pct * 5))))

        # Bollinger position
        bb_upper = ind.get("bb_upper", price)
        bb_lower = ind.get("bb_lower", price)
        bb_range = bb_upper - bb_lower
        if bb_range > 0:
            bb_pos = (price - bb_lower) / bb_range
            if bb_pos > 0.9:
                signals.append(("bb", -15.0))  # near upper = overbought
            elif bb_pos < 0.1:
                signals.append(("bb", 15.0))   # near lower = oversold
            else:
                signals.append(("bb", 0.0))

        # Volume: high volume confirms trend
        vol_ratio = ind.get("volume_ratio", 1.0)
        if vol_ratio > 1.5:
            signals.append(("volume", 10.0))
        elif vol_ratio < 0.5:
            signals.append(("volume", -5.0))
        else:
            signals.append(("volume", 0.0))

        total = sum(s[1] for s in signals)
        return max(-100.0, min(100.0, total))
