from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.order import Order
from app.models.user import User
from app.scheduler.market_calendar import MarketCalendar

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/daily")
def get_daily_report(
    report_date: str = Query(None, alias="date"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get daily P&L report for a given date."""
    target = date.fromisoformat(report_date) if report_date else date.today()
    next_day = target + timedelta(days=1)

    orders = (
        db.query(Order)
        .filter(
            Order.user_id == user.id,
            Order.created_at >= str(target),
            Order.created_at < str(next_day),
            Order.status == "executed",
        )
        .all()
    )

    total_pnl = sum(o.pnl or 0 for o in orders)
    trades = [
        {
            "symbol": o.symbol,
            "action": o.action,
            "quantity": o.quantity,
            "price": o.executed_price or o.price,
            "pnl": o.pnl,
            "mode": o.mode,
        }
        for o in orders
    ]

    calendar = MarketCalendar(db)
    tomorrow = calendar.get_tomorrow_status()

    return {
        "date": str(target),
        "total_pnl": total_pnl,
        "trades_count": len(orders),
        "trades": trades,
        "tomorrow_status": tomorrow,
    }


@router.get("/weekly")
def get_weekly_report(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get weekly performance summary."""
    week_ago = date.today() - timedelta(days=7)
    orders = (
        db.query(Order)
        .filter(
            Order.user_id == user.id,
            Order.created_at >= str(week_ago),
            Order.status == "executed",
        )
        .all()
    )

    total_pnl = sum(o.pnl or 0 for o in orders)
    wins = sum(1 for o in orders if o.pnl and o.pnl > 0)
    losses = sum(1 for o in orders if o.pnl and o.pnl < 0)

    return {
        "period": f"{week_ago} to {date.today()}",
        "total_trades": len(orders),
        "total_pnl": total_pnl,
        "wins": wins,
        "losses": losses,
        "win_rate": (wins / len(orders) * 100) if orders else 0,
    }


@router.get("/monthly")
def get_monthly_report(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get monthly performance summary."""
    month_ago = date.today() - timedelta(days=30)
    orders = (
        db.query(Order)
        .filter(
            Order.user_id == user.id,
            Order.created_at >= str(month_ago),
            Order.status == "executed",
        )
        .all()
    )

    total_pnl = sum(o.pnl or 0 for o in orders)
    wins = sum(1 for o in orders if o.pnl and o.pnl > 0)
    losses = sum(1 for o in orders if o.pnl and o.pnl < 0)

    # Sector breakdown
    sector_pnl: dict[str, float] = {}
    for o in orders:
        key = o.symbol
        sector_pnl[key] = sector_pnl.get(key, 0) + (o.pnl or 0)

    return {
        "period": f"{month_ago} to {date.today()}",
        "total_trades": len(orders),
        "total_pnl": total_pnl,
        "wins": wins,
        "losses": losses,
        "win_rate": (wins / len(orders) * 100) if orders else 0,
        "by_stock": sector_pnl,
    }


@router.get("/performance")
def get_overall_performance(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get overall performance stats."""
    all_orders = (
        db.query(Order)
        .filter(Order.user_id == user.id, Order.status == "executed")
        .all()
    )

    total_pnl = sum(o.pnl or 0 for o in all_orders)
    wins = sum(1 for o in all_orders if o.pnl and o.pnl > 0)
    losses = sum(1 for o in all_orders if o.pnl and o.pnl < 0)

    profitable = [o.pnl for o in all_orders if o.pnl and o.pnl > 0]
    losing = [o.pnl for o in all_orders if o.pnl and o.pnl < 0]

    return {
        "total_trades": len(all_orders),
        "total_pnl": total_pnl,
        "wins": wins,
        "losses": losses,
        "win_rate": (wins / len(all_orders) * 100) if all_orders else 0,
        "avg_profit": (sum(profitable) / len(profitable)) if profitable else 0,
        "avg_loss": (sum(losing) / len(losing)) if losing else 0,
        "best_trade": max(profitable) if profitable else 0,
        "worst_trade": min(losing) if losing else 0,
    }
