from datetime import datetime

from pydantic import BaseModel


class WatchlistAdd(BaseModel):
    symbol: str
    exchange: str = "NSE"


class WatchlistItemSchema(BaseModel):
    id: int
    symbol: str
    exchange: str
    added_at: datetime

    model_config = {"from_attributes": True}
