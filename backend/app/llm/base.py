from abc import ABC, abstractmethod

from app.llm.types import Recommendation, SentimentResult


class LLMAdapter(ABC):
    @abstractmethod
    def analyze_sentiment(self, headlines: list[str], stock: str) -> SentimentResult:
        ...

    @abstractmethod
    def generate_recommendation(self, context: dict) -> Recommendation:
        ...

    @abstractmethod
    def generate_market_outlook(self, data: dict) -> str:
        ...

    @abstractmethod
    def generate_report(self, portfolio: dict, trades: list[dict]) -> str:
        ...
