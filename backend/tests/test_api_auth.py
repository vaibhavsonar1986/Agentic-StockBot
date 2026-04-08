from app.models.user import User
from app.services.auth_service import create_access_token, hash_password


def test_register_user(client):
    response = client.post("/api/auth/register", json={
        "email": "new@example.com",
        "password": "securepass",
        "name": "New User",
        "pin": "1234",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "new@example.com"
    assert "id" in data


def test_register_duplicate_email(client, db):
    user = User(
        email="dup@example.com",
        hashed_password=hash_password("pass"),
        name="Dup",
        pin="1234",
    )
    db.add(user)
    db.commit()

    response = client.post("/api/auth/register", json={
        "email": "dup@example.com",
        "password": "pass",
        "name": "Dup2",
        "pin": "5678",
    })
    assert response.status_code == 400


def test_login_success(client, db):
    user = User(
        email="login@example.com",
        hashed_password=hash_password("mypassword"),
        name="Login User",
        pin="1234",
    )
    db.add(user)
    db.commit()

    response = client.post("/api/auth/login", json={
        "email": "login@example.com",
        "password": "mypassword",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


def test_login_wrong_password(client, db):
    user = User(
        email="wrong@example.com",
        hashed_password=hash_password("correct"),
        name="Wrong",
        pin="1234",
    )
    db.add(user)
    db.commit()

    response = client.post("/api/auth/login", json={
        "email": "wrong@example.com",
        "password": "incorrect",
    })
    assert response.status_code == 401


def test_trading_mode_toggle(client, db):
    user = User(
        email="mode@example.com",
        hashed_password=hash_password("pass"),
        name="Mode",
        pin="1234",
    )
    db.add(user)
    db.commit()

    token = create_access_token(user_id=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.put("/api/auth/trading-mode", headers=headers, json={
        "mode": "live",
        "pin": "1234",
    })
    assert response.status_code == 200
    assert response.json()["mode"] == "live"


def test_trading_mode_wrong_pin(client, db):
    user = User(
        email="badpin@example.com",
        hashed_password=hash_password("pass"),
        name="BadPin",
        pin="1234",
    )
    db.add(user)
    db.commit()

    token = create_access_token(user_id=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.put("/api/auth/trading-mode", headers=headers, json={
        "mode": "live",
        "pin": "9999",
    })
    assert response.status_code == 403
