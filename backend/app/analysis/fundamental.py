import logging

logger = logging.getLogger(__name__)


class FundamentalAnalyzer:
    """Fetches and scores fundamental data for a stock. Returns health score 0-100."""

    def analyze(self, symbol: str) -> dict:
        """
        Analyze fundamental data for a stock.

        Args:
            symbol: Stock symbol (e.g., "INFY.NS" for yfinance format)

        Returns:
            dict with 'score' (0-100) and 'details' (fundamental metrics)
        """
        try:
            data = self._fetch_data(symbol)
            score = self._score_fundamentals(data)
            return {"score": round(score, 2), "details": data}
        except Exception as e:
            logger.error(f"Fundamental analysis failed for {symbol}: {e}")
            return {"score": 50.0, "details": f"Analysis failed: {e}"}

    def _fetch_data(self, symbol: str) -> dict:
        """Fetch fundamental data using yfinance."""
        import yfinance as yf

        ticker = yf.Ticker(symbol)
        info = ticker.info

        return {
            "pe_ratio": info.get("trailingPE", 0),
            "pb_ratio": info.get("priceToBook", 0),
            "eps": info.get("trailingEps", 0),
            "market_cap": info.get("marketCap", 0),
            "debt_to_equity": info.get("debtToEquity", 0),
            "roe": info.get("returnOnEquity", 0),
            "dividend_yield": info.get("dividendYield", 0),
            "revenue_growth": info.get("revenueGrowth", 0),
            "earnings_growth": info.get("earningsGrowth", 0),
            "profit_margin": info.get("profitMargins", 0),
            "sector": info.get("sector", "Unknown"),
            "industry": info.get("industry", "Unknown"),
        }

    def score_from_data(self, data: dict) -> float:
        """Score pre-fetched fundamental data. Useful for testing."""
        return self._score_fundamentals(data)

    def _score_fundamentals(self, data: dict) -> float:
        """Convert fundamental metrics to a 0-100 health score."""
        if isinstance(data, str):
            return 50.0

        score = 50.0  # start neutral

        # P/E ratio: lower is better (value), but too low may indicate problems
        pe = data.get("pe_ratio", 0) or 0
        if 0 < pe < 15:
            score += 15
        elif 15 <= pe < 25:
            score += 8
        elif 25 <= pe < 40:
            score -= 5
        elif pe >= 40:
            score -= 15

        # Debt-to-Equity: lower is better
        de = data.get("debt_to_equity", 0) or 0
        if de < 30:
            score += 10
        elif de < 80:
            score += 5
        elif de > 150:
            score -= 15

        # ROE: higher is better
        roe = (data.get("roe", 0) or 0) * 100 if isinstance(data.get("roe"), float) and data["roe"] < 1 else data.get("roe", 0) or 0
        if roe > 20:
            score += 12
        elif roe > 15:
            score += 8
        elif roe > 10:
            score += 4
        elif roe < 5:
            score -= 10

        # Earnings growth
        eg = (data.get("earnings_growth", 0) or 0) * 100 if isinstance(data.get("earnings_growth"), float) and abs(data.get("earnings_growth", 0)) < 5 else data.get("earnings_growth", 0) or 0
        if eg > 20:
            score += 10
        elif eg > 10:
            score += 5
        elif eg < 0:
            score -= 10

        # Profit margin
        pm = (data.get("profit_margin", 0) or 0) * 100 if isinstance(data.get("profit_margin"), float) and data.get("profit_margin", 0) < 1 else data.get("profit_margin", 0) or 0
        if pm > 20:
            score += 8
        elif pm > 10:
            score += 4
        elif pm < 0:
            score -= 10

        return max(0.0, min(100.0, score))
