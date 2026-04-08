from unittest.mock import MagicMock

from app.api.deps import get_broker_service
from app.broker.types import OrderResponse
from app.main import app
from app.models.order import Order
from app.models.user import User
from app.services.auth_service import create_access_token, hash_password


def _auth_header(user_id: int) -> dict:
    token = create_access_token(user_id=user_id)
    return {"Authorization": f"Bearer {token}"}


def _create_user(db, prefix="ord") -> User:
    user = User(
        email=f"{prefix}_{id(db)}@test.com",
        hashed_password=hash_password("pass"),
        name="Test",
        pin="1234",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_place_order_paper_mode(client, db):
    user = _create_user(db, "paper")
    user.trading_mode = "paper"
    db.commit()

    response = client.post(
        "/api/orders",
        headers=_auth_header(user.id),
        json={
            "symbol": "INFY",
            "exchange": "NSE",
            "action": "BUY",
            "order_type": "LIMIT",
            "quantity": 50,
            "price": 1450.0,
            "stop_loss": 1407.0,
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["symbol"] == "INFY"
    assert data["mode"] == "paper"
    assert data["status"] == "executed"


def test_place_order_live_mode(client, db):
    user = _create_user(db, "live")
    user.trading_mode = "live"
    db.commit()

    mock_svc = MagicMock()
    mock_svc.is_authenticated.return_value = True
    mock_svc.broker.place_order.return_value = OrderResponse(
        order_id="ZRD123", status="placed", message="Order placed"
    )
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.post(
        "/api/orders",
        headers=_auth_header(user.id),
        json={
            "symbol": "INFY",
            "exchange": "NSE",
            "action": "BUY",
            "order_type": "LIMIT",
            "quantity": 50,
            "price": 1450.0,
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["mode"] == "live"
    assert data["broker_order_id"] == "ZRD123"

    app.dependency_overrides.pop(get_broker_service, None)


def test_list_orders(client, db):
    user = _create_user(db, "list")
    order = Order(
        user_id=user.id, symbol="TCS", exchange="NSE",
        action="BUY", order_type="MARKET", quantity=10,
        status="executed", mode="paper",
    )
    db.add(order)
    db.commit()

    response = client.get("/api/orders", headers=_auth_header(user.id))
    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_get_order_detail(client, db):
    user = _create_user(db, "detail")
    order = Order(
        user_id=user.id, symbol="HDFC", exchange="NSE",
        action="SELL", order_type="LIMIT", quantity=25,
        price=2700.0, status="pending", mode="paper",
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    response = client.get(f"/api/orders/{order.id}", headers=_auth_header(user.id))
    assert response.status_code == 200
    assert response.json()["symbol"] == "HDFC"


def test_cancel_order(client, db):
    user = _create_user(db, "cancel")
    order = Order(
        user_id=user.id, symbol="RELIANCE", exchange="NSE",
        action="BUY", order_type="LIMIT", quantity=5,
        price=2500.0, status="pending", mode="paper",
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    response = client.delete(f"/api/orders/{order.id}", headers=_auth_header(user.id))
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
