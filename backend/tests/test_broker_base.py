import pytest

from app.broker.types import Holding, Funds
from app.broker.base import BrokerAdapter


def test_holding_creation():
    h = Holding(
        symbol="INFY",
        exchange="NSE",
        quantity=100,
        avg_price=1400.0,
        last_price=1450.0,
        pnl=5000.0,
        pnl_pct=3.57,
    )
    assert h.symbol == "INFY"
    assert h.quantity == 100
    assert h.pnl == 5000.0


def test_funds_creation():
    f = Funds(
        available_cash=215000.0,
        used_margin=50000.0,
        total_balance=265000.0,
    )
    assert f.available_cash == 215000.0


def test_broker_adapter_is_abstract():
    with pytest.raises(TypeError):
        BrokerAdapter()


def test_broker_adapter_subclass_must_implement_methods():
    class IncompleteBroker(BrokerAdapter):
        pass

    with pytest.raises(TypeError):
        IncompleteBroker()
