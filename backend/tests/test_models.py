from datetime import date

import pytest

from app.models.user import User
from app.models.order import Order
from app.models.risk_config import RiskConfig
from app.models.watchlist import WatchlistItem
from app.models.market_holiday import MarketHoliday


def test_user_model_creation(db):
    user = User(
        email="test@example.com",
        hashed_password="hashed123",
        name="Test User",
        pin="1234",
    )
    db.add(user)
    db.flush()

    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.name == "Test User"
    assert user.is_active is True
    assert user.trading_mode == "paper"


def test_order_model_creation(db):
    user = User(email="trader@example.com", hashed_password="h", name="Trader", pin="0000")
    db.add(user)
    db.flush()

    order = Order(
        user_id=user.id,
        symbol="INFY",
        exchange="NSE",
        action="BUY",
        order_type="LIMIT",
        quantity=50,
        price=1450.0,
        stop_loss=1407.0,
        target_price=1520.0,
        status="pending",
        mode="paper",
    )
    db.add(order)
    db.flush()

    assert order.id is not None
    assert order.symbol == "INFY"
    assert order.action == "BUY"
    assert order.mode == "paper"


def test_risk_config_defaults(db):
    user = User(email="risk@example.com", hashed_password="h", name="Risk", pin="0000")
    db.add(user)
    db.flush()

    config = RiskConfig(user_id=user.id)
    db.add(config)
    db.flush()

    assert config.max_trade_value_auto == 5000.0
    assert config.max_trade_value_absolute == 100000.0
    assert config.max_trades_per_day == 10
    assert config.default_stop_loss_pct == 3.0
    assert config.max_daily_loss == 10000.0
    assert config.min_recommendation_confidence == 70.0
    assert config.paper_trading_initial_funds == 1000000.0


def test_watchlist_unique_constraint(db):
    user = User(email="wl@example.com", hashed_password="h", name="WL", pin="0000")
    db.add(user)
    db.flush()

    item1 = WatchlistItem(user_id=user.id, symbol="INFY", exchange="NSE")
    db.add(item1)
    db.flush()

    item2 = WatchlistItem(user_id=user.id, symbol="INFY", exchange="NSE")
    db.add(item2)

    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):
        db.flush()


def test_market_holiday_model(db):
    holiday = MarketHoliday(
        holiday_date=date(2026, 1, 26),
        name="Republic Day",
        exchange="NSE",
    )
    db.add(holiday)
    db.flush()

    assert holiday.id is not None
    assert holiday.name == "Republic Day"
