from pydantic import BaseModel


class HoldingSchema(BaseModel):
    symbol: str
    exchange: str
    quantity: int
    avg_price: float
    last_price: float
    pnl: float
    pnl_pct: float


class PositionSchema(BaseModel):
    symbol: str
    exchange: str
    quantity: int
    avg_price: float
    last_price: float
    pnl: float
    pnl_pct: float
    product: str


class FundsSchema(BaseModel):
    available_cash: float
    used_margin: float
    total_balance: float


class PortfolioSummary(BaseModel):
    total_value: float
    total_pnl: float
    total_pnl_pct: float
    holdings_count: int
    positions_count: int
    funds: FundsSchema
