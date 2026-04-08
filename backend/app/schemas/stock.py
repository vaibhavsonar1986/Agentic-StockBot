from pydantic import BaseModel


class StockSearchResult(BaseModel):
    symbol: str
    name: str
    exchange: str


class AnalysisScores(BaseModel):
    technical_score: float
    fundamental_score: float
    sentiment_score: float
    combined_score: float
    technical_details: dict | str
    fundamental_details: dict | str
    sentiment_details: dict | str


class StockDetail(BaseModel):
    symbol: str
    exchange: str
    name: str
    current_price: float
    change: float
    change_pct: float
    volume: int
    market_cap: float | None = None
    pe_ratio: float | None = None
    sector: str | None = None
