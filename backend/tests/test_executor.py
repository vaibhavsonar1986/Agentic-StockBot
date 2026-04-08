import uuid
from unittest.mock import MagicMock

from app.llm.types import Recommendation
from app.models.order import Order
from app.models.risk_config import RiskConfig
from app.models.user import User
from app.services.auth_service import hash_password
from app.trade_engine.executor import TradeExecutor


def _create_user(db) -> User:
    user = User(
        email=f"exec_{uuid.uuid4().hex[:8]}@test.com",
        hashed_password=hash_password("pass"),
        name="Executor",
        pin="1234",
        trading_mode="paper",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _create_config(db, user_id: int) -> RiskConfig:
    config = RiskConfig(
        user_id=user_id,
        trading_hours_only=False,  # disable for testing
    )
    db.add(config)
    db.commit()
    return config


def _sample_recommendation() -> Recommendation:
    return Recommendation(
        symbol="INFY", exchange="NSE", action="BUY", quantity=10,
        price=1450.0, stop_loss=1407.0, target_price=1520.0,
        duration="5-7 days", confidence=82.0,
        reasoning="Strong technicals.",
    )


def test_process_recommendation_paper_auto(db):
    user = _create_user(db)
    _create_config(db, user.id)
    executor = TradeExecutor(db=db, user=user)

    rec = _sample_recommendation()
    order = executor.process_recommendation(
        rec, available_funds=500000.0, portfolio_value=1000000.0
    )

    assert order.status == "executed"
    assert order.mode == "paper"
    assert order.symbol == "INFY"


def test_process_recommendation_paper_large_needs_approval(db):
    user = _create_user(db)
    _create_config(db, user.id)
    executor = TradeExecutor(db=db, user=user)

    rec = _sample_recommendation()
    rec.quantity = 100  # 100 * 1450 = 145k > 100k absolute cap
    rec.price = 1450.0

    order = executor.process_recommendation(
        rec, available_funds=500000.0, portfolio_value=1000000.0
    )

    # 145k exceeds absolute cap of 100k — rejected even in paper mode
    assert order.status == "rejected"
    assert "exceeds absolute cap" in order.reason


def test_process_recommendation_rejected_low_confidence(db):
    user = _create_user(db)
    _create_config(db, user.id)
    executor = TradeExecutor(db=db, user=user)

    rec = _sample_recommendation()
    rec.confidence = 50.0  # below 70% threshold

    order = executor.process_recommendation(
        rec, available_funds=500000.0, portfolio_value=1000000.0
    )

    assert order.status == "rejected"
    assert "Confidence" in order.reason


def test_process_recommendation_rejected_no_funds(db):
    user = _create_user(db)
    _create_config(db, user.id)
    executor = TradeExecutor(db=db, user=user)

    rec = _sample_recommendation()
    order = executor.process_recommendation(
        rec, available_funds=1000.0, portfolio_value=1000000.0
    )

    assert order.status == "rejected"
    assert "Insufficient funds" in order.reason


def test_approve_order(db):
    user = _create_user(db)
    order = Order(
        user_id=user.id, symbol="TCS", exchange="NSE",
        action="BUY", order_type="LIMIT", quantity=25,
        price=3500.0, status="pending", mode="paper",
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    executor = TradeExecutor(db=db, user=user)
    approved = executor.approve_order(order.id)

    assert approved.status == "executed"


def test_reject_order(db):
    user = _create_user(db)
    order = Order(
        user_id=user.id, symbol="HDFC", exchange="NSE",
        action="SELL", order_type="LIMIT", quantity=10,
        price=2800.0, status="pending", mode="paper",
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    executor = TradeExecutor(db=db, user=user)
    rejected = executor.reject_order(order.id)

    assert rejected.status == "rejected"
    assert "Rejected by user" in rejected.reason
