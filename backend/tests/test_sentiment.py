from unittest.mock import MagicMock, patch

from app.analysis.sentiment import SentimentAnalyzer
from app.llm.types import SentimentResult


def _mock_llm():
    llm = MagicMock()
    llm.analyze_sentiment.return_value = SentimentResult(
        score=65.0, confidence=80.0, summary="Positive sentiment around earnings"
    )
    return llm


def test_sentiment_analyzer_with_headlines():
    llm = _mock_llm()
    analyzer = SentimentAnalyzer(llm=llm)

    with patch.object(analyzer, "_fetch_headlines", return_value=[
        "Infosys reports strong Q3 earnings",
        "IT sector rally continues",
        "Infosys wins major deal",
    ]):
        result = analyzer.analyze("INFY")

    assert result["score"] == 65.0
    assert result["confidence"] == 80.0
    assert len(result["headlines"]) == 3
    llm.analyze_sentiment.assert_called_once()


def test_sentiment_analyzer_no_headlines():
    llm = _mock_llm()
    analyzer = SentimentAnalyzer(llm=llm)

    with patch.object(analyzer, "_fetch_headlines", return_value=[]):
        result = analyzer.analyze("FAKE")

    assert result["score"] == 0.0
    assert result["confidence"] == 0.0
    llm.analyze_sentiment.assert_not_called()


def test_parse_rss():
    analyzer = SentimentAnalyzer(llm=MagicMock())
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
      <channel>
        <item><title>Stock rises 5%</title></item>
        <item><title>Market outlook positive</title></item>
      </channel>
    </rss>"""
    headlines = analyzer._parse_rss(xml)
    assert len(headlines) == 2
    assert headlines[0] == "Stock rises 5%"


def test_parse_rss_invalid_xml():
    analyzer = SentimentAnalyzer(llm=MagicMock())
    headlines = analyzer._parse_rss("not xml at all")
    assert headlines == []
