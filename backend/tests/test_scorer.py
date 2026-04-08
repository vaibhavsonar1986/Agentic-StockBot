from unittest.mock import MagicMock

from app.analysis.scorer import CombinedScorer
from app.llm.types import Recommendation


def _mock_llm():
    llm = MagicMock()
    llm.generate_recommendation.return_value = Recommendation(
        symbol="INFY", exchange="NSE", action="BUY", quantity=50,
        price=1450.0, stop_loss=1407.0, target_price=1520.0,
        duration="5-7 days", confidence=82.0,
        reasoning="Strong technicals and fundamentals.",
        technical_score=60.0, fundamental_score=75.0, sentiment_score=40.0,
    )
    return llm


def test_combined_score_all_bullish():
    scorer = CombinedScorer(llm=MagicMock())
    score = scorer.compute_combined_score(
        technical_score=80.0,   # bullish
        fundamental_score=90.0, # strong (normalized: 80)
        sentiment_score=70.0,   # bullish
    )
    # 80*0.4 + 80*0.35 + 70*0.25 = 32 + 28 + 17.5 = 77.5
    assert score == 77.5


def test_combined_score_mixed():
    scorer = CombinedScorer(llm=MagicMock())
    score = scorer.compute_combined_score(
        technical_score=-30.0,
        fundamental_score=70.0,  # normalized: 40
        sentiment_score=20.0,
    )
    # -30*0.4 + 40*0.35 + 20*0.25 = -12 + 14 + 5 = 7
    assert score == 7.0


def test_combined_score_all_bearish():
    scorer = CombinedScorer(llm=MagicMock())
    score = scorer.compute_combined_score(
        technical_score=-80.0,
        fundamental_score=10.0,  # normalized: -80
        sentiment_score=-70.0,
    )
    # -80*0.4 + -80*0.35 + -70*0.25 = -32 + -28 + -17.5 = -77.5
    assert score == -77.5


def test_custom_weights():
    scorer = CombinedScorer(
        llm=MagicMock(),
        weights={"technical": 0.50, "fundamental": 0.30, "sentiment": 0.20},
    )
    score = scorer.compute_combined_score(100.0, 100.0, 100.0)
    # 100*0.5 + 100*0.3 + 100*0.2 = 100
    assert score == 100.0


def test_generate_recommendation():
    llm = _mock_llm()
    scorer = CombinedScorer(llm=llm)

    rec = scorer.generate_recommendation(
        symbol="INFY",
        exchange="NSE",
        current_price=1450.0,
        available_funds=215000.0,
        technical_result={"score": 60.0, "details": {}},
        fundamental_result={"score": 75.0, "details": {}},
        sentiment_result={"score": 40.0, "details": ""},
    )

    assert rec.symbol == "INFY"
    assert rec.action == "BUY"
    assert rec.confidence == 82.0
    llm.generate_recommendation.assert_called_once()


def test_should_act_high_score():
    scorer = CombinedScorer(llm=MagicMock())
    assert scorer.should_act(60.0, min_confidence=70.0) is True


def test_should_act_low_score():
    scorer = CombinedScorer(llm=MagicMock())
    assert scorer.should_act(10.0, min_confidence=70.0) is False
