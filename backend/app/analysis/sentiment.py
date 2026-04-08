import logging
import xml.etree.ElementTree as ET

import httpx

from app.llm.base import LLMAdapter
from app.llm.types import SentimentResult

logger = logging.getLogger(__name__)

NEWS_FEEDS = {
    "google_news": "https://news.google.com/rss/search?q={stock}+stock+India&hl=en-IN&gl=IN&ceid=IN:en",
    "economic_times": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "moneycontrol": "https://www.moneycontrol.com/rss/MCtopnews.xml",
}


class SentimentAnalyzer:
    """Fetches news and uses LLM to score market sentiment for a stock."""

    def __init__(self, llm: LLMAdapter):
        self.llm = llm

    def analyze(self, stock: str, max_headlines: int = 15) -> dict:
        """
        Analyze sentiment for a stock.

        Args:
            stock: Stock name or symbol (e.g., "INFY", "Infosys")
            max_headlines: Max headlines to analyze

        Returns:
            dict with 'score' (-100 to +100), 'confidence', 'details'
        """
        headlines = self._fetch_headlines(stock, max_headlines)
        if not headlines:
            return {
                "score": 0.0,
                "confidence": 0.0,
                "details": "No news found",
                "headlines": [],
            }

        result = self.llm.analyze_sentiment(headlines, stock)
        return {
            "score": result.score,
            "confidence": result.confidence,
            "details": result.summary,
            "headlines": headlines,
        }

    def _fetch_headlines(self, stock: str, max_headlines: int) -> list[str]:
        """Fetch headlines from RSS feeds using httpx + XML parsing."""
        all_headlines = []

        for feed_name, feed_url in NEWS_FEEDS.items():
            try:
                url = feed_url.format(stock=stock)
                response = httpx.get(url, timeout=10.0, follow_redirects=True)
                if response.status_code != 200:
                    continue

                headlines = self._parse_rss(response.text)
                all_headlines.extend(headlines)
            except Exception as e:
                logger.warning(f"Failed to fetch {feed_name}: {e}")
                continue

        # Deduplicate and limit
        seen = set()
        unique = []
        for h in all_headlines:
            normalized = h.lower().strip()
            if normalized not in seen:
                seen.add(normalized)
                unique.append(h)

        return unique[:max_headlines]

    def _parse_rss(self, xml_text: str) -> list[str]:
        """Parse RSS XML and extract titles."""
        headlines = []
        try:
            root = ET.fromstring(xml_text)
            for item in root.iter("item"):
                title = item.find("title")
                if title is not None and title.text:
                    headlines.append(title.text.strip())
        except ET.ParseError:
            logger.warning("Failed to parse RSS XML")
        return headlines
