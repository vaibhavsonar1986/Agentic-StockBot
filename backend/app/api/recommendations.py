from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_broker_service, get_current_user
from app.config import settings
from app.database import get_db
from app.models.order import Order
from app.models.user import User
from app.notifications.email_notifier import EmailNotifier
from app.schemas.order import OrderSchema
from app.services.auth_service import create_trade_approval_token, decode_token
from app.services.broker_service import BrokerService
from app.trade_engine.executor import TradeExecutor

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.post("/{order_id}/approve", response_model=OrderSchema)
def approve_recommendation(
    order_id: int,
    token: str = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    broker_svc: BrokerService = Depends(get_broker_service),
):
    """Approve a pending trade recommendation."""
    # Verify signed token if provided (from email link)
    if token:
        payload = decode_token(token)
        if not payload or payload.get("trade_id") != order_id or payload.get("action") != "approve":
            raise HTTPException(status_code=400, detail="Invalid or expired approval token")

    executor = TradeExecutor(db=db, user=user, broker=broker_svc.broker if broker_svc.is_authenticated() else None)

    try:
        order = executor.approve_order(order_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Send confirmation email
    notifier = EmailNotifier()
    notifier.send_confirmation(user.email, {
        "symbol": order.symbol,
        "action": order.action,
        "quantity": order.quantity,
        "price": order.price,
        "executed_price": order.executed_price,
        "status": order.status,
        "mode": order.mode,
    })

    return order


@router.post("/{order_id}/reject", response_model=OrderSchema)
def reject_recommendation(
    order_id: int,
    token: str = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Reject a pending trade recommendation."""
    if token:
        payload = decode_token(token)
        if not payload or payload.get("trade_id") != order_id or payload.get("action") != "reject":
            raise HTTPException(status_code=400, detail="Invalid or expired rejection token")

    executor = TradeExecutor(db=db, user=user)

    try:
        order = executor.reject_order(order_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return order


@router.get("", response_model=list[OrderSchema])
def list_recommendations(
    status_filter: str = Query(None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List trade recommendations (orders with recommendation_id)."""
    query = db.query(Order).filter(Order.user_id == user.id, Order.reason.isnot(None))
    if status_filter:
        query = query.filter(Order.status == status_filter)
    return query.order_by(Order.created_at.desc()).all()
