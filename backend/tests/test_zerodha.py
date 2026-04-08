from unittest.mock import MagicMock, patch

import pytest

from app.broker.zerodha import ZerodhaBroker
from app.broker.types import OrderRequest


@pytest.fixture
def mock_kite():
    with patch("app.broker.zerodha.KiteConnect") as MockKite:
        kite_instance = MagicMock()
        MockKite.return_value = kite_instance
        yield kite_instance


@pytest.fixture
def broker(mock_kite):
    return ZerodhaBroker(api_key="test_key", api_secret="test_secret")


def test_get_login_url(broker, mock_kite):
    mock_kite.login_url.return_value = "https://kite.zerodha.com/connect/login?api_key=test_key"
    url = broker.get_login_url()
    assert "kite.zerodha.com" in url


def test_authenticate(broker, mock_kite):
    mock_kite.generate_session.return_value = {"access_token": "abc123"}
    token = broker.authenticate("request_token_xyz")
    assert token == "abc123"
    mock_kite.generate_session.assert_called_once_with("request_token_xyz", api_secret="test_secret")


def test_get_holdings(broker, mock_kite):
    mock_kite.holdings.return_value = [
        {
            "tradingsymbol": "INFY",
            "exchange": "NSE",
            "quantity": 100,
            "average_price": 1400.0,
            "last_price": 1450.0,
            "pnl": 5000.0,
            "instrument_token": 408065,
        }
    ]
    holdings = broker.get_holdings()
    assert len(holdings) == 1
    assert holdings[0].symbol == "INFY"
    assert holdings[0].quantity == 100
    assert holdings[0].pnl == 5000.0


def test_get_funds(broker, mock_kite):
    mock_kite.margins.return_value = {
        "equity": {
            "available": {"live_balance": 215000.0, "cash": 215000.0},
            "utilised": {"debits": 50000.0},
            "net": 265000.0,
        }
    }
    funds = broker.get_funds()
    assert funds.available_cash == 215000.0
    assert funds.used_margin == 50000.0
    assert funds.total_balance == 265000.0


def test_place_order(broker, mock_kite):
    mock_kite.place_order.return_value = "220101000001"
    order = OrderRequest(
        symbol="INFY",
        exchange="NSE",
        action="BUY",
        order_type="LIMIT",
        quantity=50,
        product="CNC",
        price=1450.0,
    )
    response = broker.place_order(order)
    assert response.order_id == "220101000001"
    assert response.status == "placed"


def test_cancel_order(broker, mock_kite):
    mock_kite.cancel_order.return_value = "220101000001"
    result = broker.cancel_order("220101000001")
    assert result is True


def test_get_positions(broker, mock_kite):
    mock_kite.positions.return_value = {
        "net": [
            {
                "tradingsymbol": "SBIN",
                "exchange": "NSE",
                "quantity": 200,
                "average_price": 620.0,
                "last_price": 635.0,
                "pnl": 3000.0,
                "product": "MIS",
                "instrument_token": 779521,
            }
        ]
    }
    positions = broker.get_positions()
    assert len(positions) == 1
    assert positions[0].symbol == "SBIN"
    assert positions[0].product == "MIS"
