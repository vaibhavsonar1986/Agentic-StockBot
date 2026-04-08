from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_broker_service
from app.schemas.portfolio import FundsSchema, HoldingSchema, PortfolioSummary, PositionSchema
from app.services.broker_service import BrokerService

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


@router.get("/holdings", response_model=list[HoldingSchema])
def get_holdings(broker_svc: BrokerService = Depends(get_broker_service)):
    if not broker_svc.is_authenticated():
        raise HTTPException(status_code=503, detail="Broker not connected")
    holdings = broker_svc.broker.get_holdings()
    return [
        HoldingSchema(
            symbol=h.symbol, exchange=h.exchange, quantity=h.quantity,
            avg_price=h.avg_price, last_price=h.last_price, pnl=h.pnl, pnl_pct=h.pnl_pct,
        )
        for h in holdings
    ]


@router.get("/positions", response_model=list[PositionSchema])
def get_positions(broker_svc: BrokerService = Depends(get_broker_service)):
    if not broker_svc.is_authenticated():
        raise HTTPException(status_code=503, detail="Broker not connected")
    positions = broker_svc.broker.get_positions()
    return [
        PositionSchema(
            symbol=p.symbol, exchange=p.exchange, quantity=p.quantity,
            avg_price=p.avg_price, last_price=p.last_price, pnl=p.pnl,
            pnl_pct=p.pnl_pct, product=p.product,
        )
        for p in positions
    ]


@router.get("/funds", response_model=FundsSchema)
def get_funds(broker_svc: BrokerService = Depends(get_broker_service)):
    if not broker_svc.is_authenticated():
        raise HTTPException(status_code=503, detail="Broker not connected")
    funds = broker_svc.broker.get_funds()
    return FundsSchema(
        available_cash=funds.available_cash,
        used_margin=funds.used_margin,
        total_balance=funds.total_balance,
    )


@router.get("/summary", response_model=PortfolioSummary)
def get_summary(broker_svc: BrokerService = Depends(get_broker_service)):
    if not broker_svc.is_authenticated():
        raise HTTPException(status_code=503, detail="Broker not connected")

    holdings = broker_svc.broker.get_holdings()
    positions = broker_svc.broker.get_positions()
    funds = broker_svc.broker.get_funds()

    total_value = sum(h.last_price * h.quantity for h in holdings) + funds.available_cash
    total_invested = sum(h.avg_price * h.quantity for h in holdings)
    total_pnl = sum(h.pnl for h in holdings) + sum(p.pnl for p in positions)
    total_pnl_pct = (total_pnl / total_invested * 100) if total_invested > 0 else 0.0

    return PortfolioSummary(
        total_value=total_value,
        total_pnl=total_pnl,
        total_pnl_pct=round(total_pnl_pct, 2),
        holdings_count=len(holdings),
        positions_count=len(positions),
        funds=FundsSchema(
            available_cash=funds.available_cash,
            used_margin=funds.used_margin,
            total_balance=funds.total_balance,
        ),
    )
