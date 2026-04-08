from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class OrderCreate(BaseModel):
    symbol: str
    exchange: str = "NSE"
    action: str
    order_type: str = "MARKET"
    quantity: int
    product: str = "CNC"
    price: Optional[float] = None
    trigger_price: Optional[float] = None
    stop_loss: Optional[float] = None
    target_price: Optional[float] = None


class OrderSchema(BaseModel):
    id: int
    symbol: str
    exchange: str
    action: str
    order_type: str
    quantity: int
    price: Optional[float]
    stop_loss: Optional[float]
    target_price: Optional[float]
    status: str
    mode: str
    executed_price: Optional[float]
    pnl: Optional[float]
    broker_order_id: Optional[str]
    reason: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class OrderModify(BaseModel):
    price: Optional[float] = None
    quantity: Optional[int] = None
    trigger_price: Optional[float] = None
    order_type: Optional[str] = None
