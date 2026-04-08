from app.models.user import User
from app.models.watchlist import WatchlistItem
from app.services.auth_service import create_access_token, hash_password


def _auth_header(user_id: int) -> dict:
    token = create_access_token(user_id=user_id)
    return {"Authorization": f"Bearer {token}"}


def _create_user(db, prefix="wl") -> User:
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


def test_add_to_watchlist(client, db):
    user = _create_user(db, "add")
    response = client.post(
        "/api/watchlist",
        headers=_auth_header(user.id),
        json={"symbol": "INFY", "exchange": "NSE"},
    )
    assert response.status_code == 201
    assert response.json()["symbol"] == "INFY"


def test_add_duplicate_to_watchlist(client, db):
    user = _create_user(db, "dup")
    item = WatchlistItem(user_id=user.id, symbol="TCS", exchange="NSE")
    db.add(item)
    db.commit()

    response = client.post(
        "/api/watchlist",
        headers=_auth_header(user.id),
        json={"symbol": "TCS", "exchange": "NSE"},
    )
    assert response.status_code == 400


def test_list_watchlist(client, db):
    user = _create_user(db, "list")
    db.add(WatchlistItem(user_id=user.id, symbol="INFY", exchange="NSE"))
    db.add(WatchlistItem(user_id=user.id, symbol="TCS", exchange="NSE"))
    db.commit()

    response = client.get("/api/watchlist", headers=_auth_header(user.id))
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_remove_from_watchlist(client, db):
    user = _create_user(db, "del")
    item = WatchlistItem(user_id=user.id, symbol="HDFC", exchange="NSE")
    db.add(item)
    db.commit()

    response = client.delete("/api/watchlist/HDFC", headers=_auth_header(user.id))
    assert response.status_code == 200

    response = client.get("/api/watchlist", headers=_auth_header(user.id))
    assert len(response.json()) == 0


def test_remove_nonexistent_from_watchlist(client, db):
    user = _create_user(db, "noexist")
    response = client.delete("/api/watchlist/FAKE", headers=_auth_header(user.id))
    assert response.status_code == 404
