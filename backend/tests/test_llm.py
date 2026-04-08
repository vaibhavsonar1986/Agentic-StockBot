import pytest

from app.llm.base import LLMAdapter
from app.llm.types import Recommendation, SentimentResult


def test_llm_adapter_is_abstract():
    with pytest.raises(TypeError):
        LLMAdapter()


def test_recommendation_creation():
    rec = Recommendation(
        symbol="INFY", exchange="NSE", action="BUY", quantity=50,
        price=1450.0, stop_loss=1407.0, target_price=1520.0,
        duration="5-7 days", confidence=82.0, reasoning="Strong buy signal.",
    )
    assert rec.symbol == "INFY"
    assert rec.action == "BUY"
    assert rec.technical_score == 0.0  # default


def test_sentiment_result_creation():
    sr = SentimentResult(score=65.0, confidence=80.0, summary="Bullish sentiment")
    assert sr.score == 65.0
    assert sr.confidence == 80.0
