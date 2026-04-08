from kiteconnect import KiteConnect

from app.broker.base import BrokerAdapter
from app.broker.types import (
    Candle,
    Funds,
    Holding,
    OrderRequest,
    OrderResponse,
    Position,
    Quote,
)


class ZerodhaBroker(BrokerAdapter):
    def __init__(self, api_key: str, api_secret: str):
        self.api_key = api_key
        self.api_secret = api_secret
        self.kite = KiteConnect(api_key=api_key)

    def get_login_url(self) -> str:
        return self.kite.login_url()

    def authenticate(self, request_token: str) -> str:
        data = self.kite.generate_session(request_token, api_secret=self.api_secret)
        access_token = data["access_token"]
        self.kite.set_access_token(access_token)
        return access_token

    def set_access_token(self, access_token: str) -> None:
        self.kite.set_access_token(access_token)

    def get_holdings(self) -> list[Holding]:
        raw = self.kite.holdings()
        return [
            Holding(
                symbol=h["tradingsymbol"],
                exchange=h["exchange"],
                quantity=h["quantity"],
                avg_price=h["average_price"],
                last_price=h["last_price"],
                pnl=h["pnl"],
                pnl_pct=(h["pnl"] / (h["average_price"] * h["quantity"]) * 100)
                if h["average_price"] and h["quantity"]
                else 0.0,
                instrument_token=h.get("instrument_token"),
            )
            for h in raw
        ]

    def get_positions(self) -> list[Position]:
        raw = self.kite.positions()
        return [
            Position(
                symbol=p["tradingsymbol"],
                exchange=p["exchange"],
                quantity=p["quantity"],
                avg_price=p["average_price"],
                last_price=p["last_price"],
                pnl=p["pnl"],
                pnl_pct=(p["pnl"] / (p["average_price"] * abs(p["quantity"])) * 100)
                if p["average_price"] and p["quantity"]
                else 0.0,
                product=p["product"],
                instrument_token=p.get("instrument_token"),
            )
            for p in raw["net"]
        ]

    def get_funds(self) -> Funds:
        margins = self.kite.margins()
        equity = margins["equity"]
        return Funds(
            available_cash=equity["available"]["cash"],
            used_margin=equity["utilised"]["debits"],
            total_balance=equity["net"],
        )

    def get_live_quote(self, symbols: list[str]) -> dict[str, Quote]:
        raw = self.kite.quote(symbols)
        result = {}
        for key, data in raw.items():
            ohlc = data.get("ohlc", {})
            result[key] = Quote(
                symbol=data.get("instrument_token", key),
                exchange="",
                last_price=data["last_price"],
                open=ohlc.get("open", 0),
                high=ohlc.get("high", 0),
                low=ohlc.get("low", 0),
                close=ohlc.get("close", 0),
                volume=data.get("volume", 0),
            )
        return result

    def place_order(self, order: OrderRequest) -> OrderResponse:
        kite_order_type = {
            "MARKET": "MARKET",
            "LIMIT": "LIMIT",
            "SL": "SL",
            "SL-M": "SL-M",
        }[order.order_type]

        kwargs = {
            "variety": "regular",
            "exchange": order.exchange,
            "tradingsymbol": order.symbol,
            "transaction_type": order.action,
            "quantity": order.quantity,
            "product": order.product,
            "order_type": kite_order_type,
        }
        if order.price is not None:
            kwargs["price"] = order.price
        if order.trigger_price is not None:
            kwargs["trigger_price"] = order.trigger_price

        order_id = self.kite.place_order(**kwargs)
        return OrderResponse(order_id=str(order_id), status="placed", message="Order placed")

    def modify_order(self, order_id: str, changes: dict) -> OrderResponse:
        self.kite.modify_order(variety="regular", order_id=order_id, **changes)
        return OrderResponse(order_id=order_id, status="modified", message="Order modified")

    def cancel_order(self, order_id: str) -> bool:
        self.kite.cancel_order(variety="regular", order_id=order_id)
        return True

    def get_orders(self) -> list[dict]:
        return self.kite.orders()

    def get_historical(
        self, symbol: str, from_dt: str, to_dt: str, interval: str
    ) -> list[Candle]:
        raw = self.kite.historical_data(
            instrument_token=int(symbol),
            from_date=from_dt,
            to_date=to_dt,
            interval=interval,
        )
        return [
            Candle(
                timestamp=str(c["date"]),
                open=c["open"],
                high=c["high"],
                low=c["low"],
                close=c["close"],
                volume=c["volume"],
            )
            for c in raw
        ]
