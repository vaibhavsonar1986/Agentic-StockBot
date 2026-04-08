from pydantic import BaseModel


class UserCreate(BaseModel):
    email: str
    password: str
    name: str
    pin: str


class UserLogin(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class KiteCallbackRequest(BaseModel):
    request_token: str


class BrokerStatus(BaseModel):
    connected: bool
    broker_name: str
    login_url: str | None = None


class TradingModeUpdate(BaseModel):
    mode: str
    pin: str
