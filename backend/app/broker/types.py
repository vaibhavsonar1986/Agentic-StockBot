from dataclasses import dataclass
from typing import Optional


@dataclass
class Holding:
    symbol: str
    exchange: str
    quantity: int
    avg_price: float
    last_price: float
    pnl: float
    pnl_pct: float
    instrument_token: Optional[int] = None


@dataclass
class Position:
    symbol: str
    exchange: str
    quantity: int
    avg_price: float
    last_price: float
    pnl: float
    pnl_pct: float
    product: str = "MIS"
    instrument_token: Optional[int] = None


@dataclass
class Funds:
    available_cash: float
    used_margin: float
    total_balance: float


@dataclass
class Quote:
    symbol: str
    exchange: str
    last_price: float
    open: float
    high: float
    low: float
    close: float
    volume: int
    timestamp: Optional[str] = None


@dataclass
class Candle:
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: int


@dataclass
class OrderRequest:
    symbol: str
    exchange: str
    action: str
    order_type: str
    quantity: int
    product: str = "CNC"
    price: Optional[float] = None
    trigger_price: Optional[float] = None


@dataclass
class OrderResponse:
    order_id: str
    status: str
    message: str
