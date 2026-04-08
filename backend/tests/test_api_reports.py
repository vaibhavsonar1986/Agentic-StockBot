from datetime import date

from app.models.order import Order
from app.models.user import User
from app.services.auth_service import create_access_token, hash_password


def _auth_header(user_id: int) -> dict:
    token = create_access_token(user_id=user_id)
    return {"Authorization": f"Bearer {token}"}


def _create_user_with_orders(db) -> User:
    import uuid
    user = User(
        email=f"report_{uuid.uuid4().hex[:8]}@test.com",
        hashed_password=hash_password("pass"),
        name="Reporter",
        pin="1234",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Add some executed orders
    for symbol, pnl in [("INFY", 5000), ("TCS", -2000), ("HDFC", 3000)]:
        db.add(Order(
            user_id=user.id, symbol=symbol, exchange="NSE",
            action="BUY", order_type="MARKET", quantity=10,
            price=1000.0, executed_price=1000.0,
            status="executed", mode="paper", pnl=pnl,
        ))
    db.commit()
    return user


def test_daily_report(client, db):
    user = _create_user_with_orders(db)
    response = client.get(
        f"/api/reports/daily?date={date.today()}",
        headers=_auth_header(user.id),
    )
    assert response.status_code == 200
    data = response.json()
    assert data["trades_count"] == 3
    assert data["total_pnl"] == 6000  # 5000 + -2000 + 3000
    assert "tomorrow_status" in data


def test_weekly_report(client, db):
    user = _create_user_with_orders(db)
    response = client.get("/api/reports/weekly", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert data["total_trades"] == 3
    assert data["wins"] == 2
    assert data["losses"] == 1


def test_monthly_report(client, db):
    user = _create_user_with_orders(db)
    response = client.get("/api/reports/monthly", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert "by_stock" in data
    assert data["by_stock"]["INFY"] == 5000


def test_overall_performance(client, db):
    user = _create_user_with_orders(db)
    response = client.get("/api/reports/performance", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert data["total_trades"] == 3
    assert data["best_trade"] == 5000
    assert data["worst_trade"] == -2000
