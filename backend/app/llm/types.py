from dataclasses import dataclass


@dataclass
class SentimentResult:
    score: float        # -100 to +100
    confidence: float   # 0 to 100
    summary: str


@dataclass
class Recommendation:
    symbol: str
    exchange: str
    action: str         # "BUY" or "SELL"
    quantity: int
    price: float
    stop_loss: float
    target_price: float
    duration: str
    confidence: float   # 0-100
    reasoning: str
    technical_score: float = 0.0
    fundamental_score: float = 0.0
    sentiment_score: float = 0.0
