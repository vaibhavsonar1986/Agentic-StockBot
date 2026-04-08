from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_broker_service, get_current_user
from app.broker.types import OrderRequest
from app.database import get_db
from app.models.order import Order
from app.models.user import User
from app.schemas.order import OrderCreate, OrderModify, OrderSchema
from app.services.broker_service import BrokerService

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=OrderSchema)
def place_order(
    data: OrderCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    broker_svc: BrokerService = Depends(get_broker_service),
):
    order = Order(
        user_id=user.id,
        symbol=data.symbol,
        exchange=data.exchange,
        action=data.action,
        order_type=data.order_type,
        quantity=data.quantity,
        price=data.price,
        trigger_price=data.trigger_price,
        stop_loss=data.stop_loss,
        target_price=data.target_price,
        mode=user.trading_mode,
    )

    if user.trading_mode == "paper":
        order.status = "executed"
        order.executed_price = data.price or 0.0
    else:
        if not broker_svc.is_authenticated():
            raise HTTPException(status_code=503, detail="Broker not connected")

        broker_order = OrderRequest(
            symbol=data.symbol,
            exchange=data.exchange,
            action=data.action,
            order_type=data.order_type,
            quantity=data.quantity,
            product=data.product,
            price=data.price,
            trigger_price=data.trigger_price,
        )
        response = broker_svc.broker.place_order(broker_order)
        order.broker_order_id = response.order_id
        order.status = "placed"

    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("", response_model=list[OrderSchema])
def list_orders(
    status_filter: Optional[str] = Query(None, alias="status"),
    symbol: Optional[str] = None,
    mode: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Order).filter(Order.user_id == user.id)
    if status_filter:
        query = query.filter(Order.status == status_filter)
    if symbol:
        query = query.filter(Order.symbol == symbol)
    if mode:
        query = query.filter(Order.mode == mode)
    return query.order_by(Order.created_at.desc()).all()


@router.get("/{order_id}", response_model=OrderSchema)
def get_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.put("/{order_id}", response_model=OrderSchema)
def modify_order(
    order_id: int,
    data: OrderModify,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    broker_svc: BrokerService = Depends(get_broker_service),
):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status not in ("pending", "placed"):
        raise HTTPException(status_code=400, detail="Cannot modify this order")

    changes = data.model_dump(exclude_none=True)
    if order.mode == "live" and order.broker_order_id:
        broker_svc.broker.modify_order(order.broker_order_id, changes)

    for key, value in changes.items():
        setattr(order, key, value)
    db.commit()
    db.refresh(order)
    return order


@router.delete("/{order_id}", response_model=OrderSchema)
def cancel_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    broker_svc: BrokerService = Depends(get_broker_service),
):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status not in ("pending", "placed"):
        raise HTTPException(status_code=400, detail="Cannot cancel this order")

    if order.mode == "live" and order.broker_order_id:
        broker_svc.broker.cancel_order(order.broker_order_id)

    order.status = "cancelled"
    db.commit()
    db.refresh(order)
    return order
