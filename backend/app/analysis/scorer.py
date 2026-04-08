import logging

from app.llm.base import LLMAdapter
from app.llm.types import Recommendation

logger = logging.getLogger(__name__)

DEFAULT_WEIGHTS = {
    "technical": 0.40,
    "fundamental": 0.35,
    "sentiment": 0.25,
}


class CombinedScorer:
    """Combines analysis scores and generates recommendations via LLM."""

    def __init__(self, llm: LLMAdapter, weights: dict | None = None):
        self.llm = llm
        self.weights = weights or DEFAULT_WEIGHTS

    def compute_combined_score(
        self,
        technical_score: float,
        fundamental_score: float,
        sentiment_score: float,
    ) -> float:
        """
        Compute weighted combined score.

        technical_score: -100 to +100
        fundamental_score: 0 to 100 (normalized to -100 to +100: score*2 - 100)
        sentiment_score: -100 to +100

        Returns: -100 to +100
        """
        # Normalize fundamental from 0-100 to -100 to +100
        normalized_fundamental = fundamental_score * 2 - 100

        combined = (
            technical_score * self.weights["technical"]
            + normalized_fundamental * self.weights["fundamental"]
            + sentiment_score * self.weights["sentiment"]
        )
        return round(max(-100.0, min(100.0, combined)), 2)

    def generate_recommendation(
        self,
        symbol: str,
        exchange: str,
        current_price: float,
        available_funds: float,
        technical_result: dict,
        fundamental_result: dict,
        sentiment_result: dict,
        risk_config: dict | None = None,
    ) -> Recommendation:
        """Generate a trade recommendation using the LLM."""
        tech_score = technical_result.get("score", 0.0)
        fund_score = fundamental_result.get("score", 50.0)
        sent_score = sentiment_result.get("score", 0.0)

        combined = self.compute_combined_score(tech_score, fund_score, sent_score)

        context = {
            "symbol": symbol,
            "exchange": exchange,
            "current_price": current_price,
            "available_funds": available_funds,
            "technical_score": tech_score,
            "fundamental_score": fund_score,
            "sentiment_score": sent_score,
            "combined_score": combined,
            "technical_details": str(technical_result.get("details", "")),
            "fundamental_details": str(fundamental_result.get("details", "")),
            "sentiment_details": str(sentiment_result.get("details", "")),
            "max_trade_value": risk_config.get("max_trade_value_absolute", 100000) if risk_config else 100000,
            "default_stop_loss_pct": risk_config.get("default_stop_loss_pct", 3) if risk_config else 3,
            "max_stock_exposure_pct": risk_config.get("max_single_stock_exposure_pct", 15) if risk_config else 15,
        }

        return self.llm.generate_recommendation(context)

    def should_act(self, combined_score: float, min_confidence: float = 70.0) -> bool:
        """Determine if the combined score warrants a trade recommendation."""
        return abs(combined_score) >= (min_confidence - 50) * 2
