from abc import ABC, abstractmethod

from app.broker.types import (
    Candle,
    Funds,
    Holding,
    OrderRequest,
    OrderResponse,
    Position,
    Quote,
)


class BrokerAdapter(ABC):
    @abstractmethod
    def authenticate(self, request_token: str) -> str:
        ...

    @abstractmethod
    def set_access_token(self, access_token: str) -> None:
        ...

    @abstractmethod
    def get_holdings(self) -> list[Holding]:
        ...

    @abstractmethod
    def get_positions(self) -> list[Position]:
        ...

    @abstractmethod
    def get_funds(self) -> Funds:
        ...

    @abstractmethod
    def get_live_quote(self, symbols: list[str]) -> dict[str, Quote]:
        ...

    @abstractmethod
    def place_order(self, order: OrderRequest) -> OrderResponse:
        ...

    @abstractmethod
    def modify_order(self, order_id: str, changes: dict) -> OrderResponse:
        ...

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        ...

    @abstractmethod
    def get_orders(self) -> list[dict]:
        ...

    @abstractmethod
    def get_historical(
        self, symbol: str, from_dt: str, to_dt: str, interval: str
    ) -> list[Candle]:
        ...

    @abstractmethod
    def get_login_url(self) -> str:
        ...
