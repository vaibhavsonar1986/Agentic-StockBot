from app.models.user import User
from app.services.auth_service import create_access_token, hash_password


def _auth_header(user_id: int) -> dict:
    token = create_access_token(user_id=user_id)
    return {"Authorization": f"Bearer {token}"}


def _create_user(db, prefix="settings") -> User:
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


def test_get_risk_config_defaults(client, db):
    user = _create_user(db, "getrc")
    response = client.get("/api/settings/risk", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert data["max_trade_value_auto"] == 5000.0
    assert data["max_daily_loss"] == 10000.0
    assert data["min_recommendation_confidence"] == 70.0


def test_update_risk_config(client, db):
    user = _create_user(db, "updrc")
    headers = _auth_header(user.id)

    # First get to create defaults
    client.get("/api/settings/risk", headers=headers)

    # Update specific fields
    response = client.put("/api/settings/risk", headers=headers, json={
        "max_trade_value_auto": 10000.0,
        "max_daily_loss": 25000.0,
    })
    assert response.status_code == 200
    data = response.json()
    assert data["max_trade_value_auto"] == 10000.0
    assert data["max_daily_loss"] == 25000.0
    # Unchanged fields keep defaults
    assert data["max_trades_per_day"] == 10


def test_get_analysis_weights(client, db):
    user = _create_user(db, "getaw")
    response = client.get("/api/settings/analysis-weights", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert data["technical"] == 0.4
    assert data["fundamental"] == 0.35
    assert data["sentiment"] == 0.25


def test_update_analysis_weights_valid(client, db):
    user = _create_user(db, "updaw")
    response = client.put("/api/settings/analysis-weights", headers=_auth_header(user.id), json={
        "technical": 0.50,
        "fundamental": 0.30,
        "sentiment": 0.20,
    })
    assert response.status_code == 200
    assert response.json()["technical"] == 0.50


def test_update_analysis_weights_invalid_sum(client, db):
    user = _create_user(db, "badaw")
    response = client.put("/api/settings/analysis-weights", headers=_auth_header(user.id), json={
        "technical": 0.50,
        "fundamental": 0.30,
        "sentiment": 0.30,  # sum = 1.10
    })
    assert response.status_code == 400
