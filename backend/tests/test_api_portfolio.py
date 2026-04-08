from unittest.mock import MagicMock

from app.api.deps import get_broker_service
from app.broker.types import Funds, Holding, Position
from app.main import app
from app.models.user import User
from app.services.auth_service import create_access_token, hash_password


def _auth_header(user_id: int) -> dict:
    token = create_access_token(user_id=user_id)
    return {"Authorization": f"Bearer {token}"}


def _create_user(db, prefix="port") -> User:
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


def _mock_broker_service():
    svc = MagicMock()
    svc.broker.get_holdings.return_value = [
        Holding(symbol="INFY", exchange="NSE", quantity=100,
                avg_price=1400.0, last_price=1450.0, pnl=5000.0, pnl_pct=3.57)
    ]
    svc.broker.get_positions.return_value = [
        Position(symbol="SBIN", exchange="NSE", quantity=200,
                 avg_price=620.0, last_price=635.0, pnl=3000.0, pnl_pct=2.42, product="MIS")
    ]
    svc.broker.get_funds.return_value = Funds(
        available_cash=215000.0, used_margin=50000.0, total_balance=265000.0
    )
    svc.is_authenticated.return_value = True
    return svc


def test_get_holdings(client, db):
    user = _create_user(db, "hold")
    mock_svc = _mock_broker_service()
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.get("/api/portfolio/holdings", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["symbol"] == "INFY"

    app.dependency_overrides.pop(get_broker_service, None)


def test_get_positions(client, db):
    user = _create_user(db, "pos")
    mock_svc = _mock_broker_service()
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.get("/api/portfolio/positions", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["symbol"] == "SBIN"

    app.dependency_overrides.pop(get_broker_service, None)


def test_get_funds(client, db):
    user = _create_user(db, "funds")
    mock_svc = _mock_broker_service()
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.get("/api/portfolio/funds", headers=_auth_header(user.id))
    assert response.status_code == 200
    assert response.json()["available_cash"] == 215000.0

    app.dependency_overrides.pop(get_broker_service, None)


def test_get_summary(client, db):
    user = _create_user(db, "sum")
    mock_svc = _mock_broker_service()
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.get("/api/portfolio/summary", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert data["holdings_count"] == 1
    assert data["positions_count"] == 1

    app.dependency_overrides.pop(get_broker_service, None)
