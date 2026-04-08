from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.broker.zerodha import ZerodhaBroker
from app.config import settings
from app.database import get_db
from app.models.user import User
from app.services.auth_service import decode_token
from app.services.broker_service import BrokerService

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials
    payload = decode_token(token)
    if payload is None or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user


def get_broker_service(user: User = Depends(get_current_user)) -> BrokerService:
    broker = ZerodhaBroker(
        api_key=settings.kite_api_key,
        api_secret=settings.kite_api_secret,
    )
    service = BrokerService(broker=broker, user_id=user.id)
    service.ensure_authenticated()
    return service
