from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_broker_service, get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.auth import (
    BrokerStatus,
    KiteCallbackRequest,
    TokenResponse,
    TradingModeUpdate,
    UserCreate,
    UserLogin,
)
from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.services.broker_service import BrokerService

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        name=data.name,
        pin=data.pin,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "email": user.email, "name": user.name}


@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return TokenResponse(
        access_token=create_access_token(user_id=user.id),
        refresh_token=create_refresh_token(user_id=user.id),
    )


@router.get("/broker-status", response_model=BrokerStatus)
def broker_status(broker_svc: BrokerService = Depends(get_broker_service)):
    connected = broker_svc.is_authenticated()
    login_url = None if connected else broker_svc.get_login_url()
    return BrokerStatus(
        connected=connected,
        broker_name="zerodha",
        login_url=login_url,
    )


@router.post("/kite/callback")
def kite_callback(
    data: KiteCallbackRequest,
    broker_svc: BrokerService = Depends(get_broker_service),
):
    broker_svc.authenticate(data.request_token)
    return {"status": "connected", "message": "Broker authenticated successfully"}


@router.put("/trading-mode")
def update_trading_mode(
    data: TradingModeUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if data.mode not in ("paper", "live"):
        raise HTTPException(status_code=400, detail="Mode must be 'paper' or 'live'")

    if data.mode == "live" and user.pin != data.pin:
        raise HTTPException(status_code=403, detail="Invalid PIN")

    user.trading_mode = data.mode
    db.commit()
    return {"mode": user.trading_mode}
