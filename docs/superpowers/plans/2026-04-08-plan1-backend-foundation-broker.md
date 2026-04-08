# Plan 1: Backend Foundation + Broker Integration

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the FastAPI backend with database, auth, Zerodha broker adapter, and core API endpoints (portfolio, orders, watchlist).

**Architecture:** Modular Python backend using FastAPI with SQLAlchemy ORM, Alembic migrations, Redis for caching broker tokens, and an adapter pattern for broker integration. JWT-based auth for the API.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL, Redis, Kite Connect SDK (`kiteconnect`), PyJWT, Passlib, Pydantic v2, pytest

---

## File Structure

```
backend/
├── pyproject.toml
├── alembic.ini
├── .env.example
├── alembic/
│   ├── env.py
│   └── versions/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app, CORS, lifespan
│   ├── config.py                   # Pydantic Settings from env
│   ├── database.py                 # Engine, SessionLocal, Base
│   ├── redis_client.py             # Redis connection
│   ├── models/
│   │   ├── __init__.py             # Re-exports all models
│   │   ├── user.py                 # User model
│   │   ├── broker_token.py         # BrokerToken model
│   │   ├── watchlist.py            # WatchlistItem model
│   │   ├── order.py                # Order model
│   │   ├── risk_config.py          # RiskConfig model
│   │   ├── market_holiday.py       # MarketHoliday model
│   │   └── holdings_snapshot.py    # HoldingsSnapshot model
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py                 # Login, Token, KiteCallback schemas
│   │   ├── portfolio.py            # Holding, Position, Funds schemas
│   │   ├── order.py                # OrderCreate, OrderResponse schemas
│   │   └── watchlist.py            # WatchlistAdd, WatchlistItem schemas
│   ├── broker/
│   │   ├── __init__.py
│   │   ├── types.py                # Dataclasses: Holding, Position, Funds, Quote, etc.
│   │   ├── base.py                 # BrokerAdapter ABC
│   │   └── zerodha.py              # ZerodhaBroker implementation
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                 # get_db, get_current_user, get_broker
│   │   ├── auth.py                 # /api/auth/* routes
│   │   ├── portfolio.py            # /api/portfolio/* routes
│   │   ├── orders.py               # /api/orders/* routes
│   │   └── watchlist.py            # /api/watchlist/* routes
│   └── services/
│       ├── __init__.py
│       ├── auth_service.py         # JWT creation/verification, password hashing
│       └── broker_service.py       # Business logic wrapping broker adapter
├── tests/
│   ├── __init__.py
│   ├── conftest.py                 # Fixtures: test DB, test client, mock broker
│   ├── test_config.py
│   ├── test_auth_service.py
│   ├── test_broker_base.py
│   ├── test_zerodha.py
│   ├── test_api_auth.py
│   ├── test_api_portfolio.py
│   ├── test_api_orders.py
│   └── test_api_watchlist.py
```

---

## Task 1: Project Scaffolding

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/.env.example`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Create: `backend/app/main.py`

- [ ] **Step 1: Create project directory structure**

```bash
cd /Users/vaibhav_sonar/Documents/POC/Agentic-Dev/StockBot
mkdir -p backend/app/{models,schemas,broker,api,services}
mkdir -p backend/tests
mkdir -p backend/alembic/versions
touch backend/app/__init__.py
touch backend/app/models/__init__.py
touch backend/app/schemas/__init__.py
touch backend/app/broker/__init__.py
touch backend/app/api/__init__.py
touch backend/app/services/__init__.py
touch backend/tests/__init__.py
```

- [ ] **Step 2: Create pyproject.toml**

```toml
# backend/pyproject.toml
[project]
name = "stockbot"
version = "0.1.0"
description = "AI-powered stock trading assistant"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "sqlalchemy>=2.0.0",
    "alembic>=1.13.0",
    "psycopg2-binary>=2.9.0",
    "redis>=5.0.0",
    "kiteconnect>=5.0.0",
    "pyjwt>=2.8.0",
    "passlib[bcrypt]>=1.7.4",
    "pydantic>=2.0.0",
    "pydantic-settings>=2.0.0",
    "python-dotenv>=1.0.0",
    "httpx>=0.27.0",
    "cryptography>=42.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "httpx>=0.27.0",
]

[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.backends._legacy:_Backend"
```

- [ ] **Step 3: Create .env.example**

```bash
# backend/.env.example
DATABASE_URL=postgresql://stockbot:stockbot@localhost:5432/stockbot
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=change-me-to-a-random-secret-key
KITE_API_KEY=your_kite_api_key
KITE_API_SECRET=your_kite_api_secret
GMAIL_ADDRESS=your_email@gmail.com
GMAIL_APP_PASSWORD=your_gmail_app_password
GEMINI_API_KEY=your_gemini_api_key
FRONTEND_URL=http://localhost:3000
```

- [ ] **Step 4: Create config.py**

```python
# backend/app/config.py
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://stockbot:stockbot@localhost:5432/stockbot"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "change-me-to-a-random-secret-key"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    kite_api_key: str = ""
    kite_api_secret: str = ""

    gmail_address: str = ""
    gmail_app_password: str = ""

    gemini_api_key: str = ""

    frontend_url: str = "http://localhost:3000"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
```

- [ ] **Step 5: Create main.py**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

app = FastAPI(title="StockBot", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
```

- [ ] **Step 6: Install dependencies and verify server starts**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000 &
sleep 2
curl http://localhost:8000/api/health
# Expected: {"status":"ok"}
kill %1
```

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat: project scaffolding with FastAPI, config, health endpoint"
```

---

## Task 2: Database Setup

**Files:**
- Create: `backend/app/database.py`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Test: `backend/tests/conftest.py`

- [ ] **Step 1: Create database.py**

```python
# backend/app/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 2: Create alembic.ini**

```ini
# backend/alembic.ini
[alembic]
script_location = alembic
sqlalchemy.url = postgresql://stockbot:stockbot@localhost:5432/stockbot

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 3: Create alembic/env.py**

```python
# backend/alembic/env.py
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.config import settings
from app.database import Base

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 4: Create test conftest with test database**

```python
# backend/tests/conftest.py
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401 — register all models with Base.metadata
from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "postgresql://stockbot:stockbot@localhost:5432/stockbot_test"

test_engine = create_engine(TEST_DATABASE_URL)
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db():
    session = TestSession()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
```

- [ ] **Step 5: Write test for health endpoint**

```python
# backend/tests/test_config.py
def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 6: Create PostgreSQL databases**

```bash
createdb stockbot
createdb stockbot_test
```

- [ ] **Step 7: Run test to verify**

```bash
cd backend
pytest tests/test_config.py -v
```

Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat: database setup with SQLAlchemy, Alembic, test fixtures"
```

---

## Task 3: Core Database Models

**Files:**
- Create: `backend/app/models/user.py`
- Create: `backend/app/models/broker_token.py`
- Create: `backend/app/models/watchlist.py`
- Create: `backend/app/models/order.py`
- Create: `backend/app/models/risk_config.py`
- Create: `backend/app/models/market_holiday.py`
- Create: `backend/app/models/holdings_snapshot.py`
- Modify: `backend/app/models/__init__.py`
- Test: `backend/tests/test_models.py`

- [ ] **Step 1: Write failing test for User model**

```python
# backend/tests/test_models.py
from app.models.user import User


def test_user_model_creation(db):
    user = User(
        email="test@example.com",
        hashed_password="hashed123",
        name="Test User",
        pin="1234",
    )
    db.add(user)
    db.flush()

    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.name == "Test User"
    assert user.is_active is True
    assert user.trading_mode == "paper"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend
pytest tests/test_models.py::test_user_model_creation -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'app.models.user'`

- [ ] **Step 3: Create User model**

```python
# backend/app/models/user.py
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(255))
    pin: Mapped[str] = mapped_column(String(10))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    trading_mode: Mapped[str] = mapped_column(String(10), default="paper")  # "paper" or "live"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd backend
pytest tests/test_models.py::test_user_model_creation -v
```

Expected: PASS

- [ ] **Step 5: Create BrokerToken model**

```python
# backend/app/models/broker_token.py
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class BrokerToken(Base):
    __tablename__ = "broker_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    broker_name: Mapped[str] = mapped_column(String(50))  # "zerodha", "groww", etc.
    access_token_encrypted: Mapped[str] = mapped_column(Text)
    token_expiry: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- [ ] **Step 6: Create WatchlistItem model**

```python
# backend/app/models/watchlist.py
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class WatchlistItem(Base):
    __tablename__ = "watchlist"
    __table_args__ = (UniqueConstraint("user_id", "symbol", name="uq_user_symbol"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(50))
    exchange: Mapped[str] = mapped_column(String(10))  # "NSE" or "BSE"
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- [ ] **Step 7: Create Order model**

```python
# backend/app/models/order.py
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    broker_order_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    symbol: Mapped[str] = mapped_column(String(50), index=True)
    exchange: Mapped[str] = mapped_column(String(10))
    action: Mapped[str] = mapped_column(String(10))  # "BUY" or "SELL"
    order_type: Mapped[str] = mapped_column(String(10))  # "MARKET", "LIMIT", "SL", "SL-M"
    quantity: Mapped[int] = mapped_column(Integer)
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    trigger_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    stop_loss: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    target_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    # statuses: pending, approved, placed, executed, cancelled, rejected, expired
    mode: Mapped[str] = mapped_column(String(10))  # "paper" or "live"
    executed_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pnl: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    recommendation_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 8: Create RiskConfig model**

```python
# backend/app/models/risk_config.py
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class RiskConfig(Base):
    __tablename__ = "risk_config"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    max_trade_value_auto: Mapped[float] = mapped_column(Float, default=5000.0)
    max_trade_value_absolute: Mapped[float] = mapped_column(Float, default=100000.0)
    max_trades_per_day: Mapped[int] = mapped_column(Integer, default=10)
    max_sector_exposure_pct: Mapped[float] = mapped_column(Float, default=30.0)
    max_single_stock_exposure_pct: Mapped[float] = mapped_column(Float, default=15.0)
    stop_loss_mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    default_stop_loss_pct: Mapped[float] = mapped_column(Float, default=3.0)
    max_fno_lots: Mapped[int] = mapped_column(Integer, default=2)
    approval_expiry_minutes: Mapped[int] = mapped_column(Integer, default=30)
    max_daily_loss: Mapped[float] = mapped_column(Float, default=10000.0)
    trading_hours_only: Mapped[bool] = mapped_column(Boolean, default=True)
    min_recommendation_confidence: Mapped[float] = mapped_column(Float, default=70.0)
    paper_trading_initial_funds: Mapped[float] = mapped_column(Float, default=1000000.0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 9: Create MarketHoliday model**

```python
# backend/app/models/market_holiday.py
from datetime import date

from sqlalchemy import Date, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MarketHoliday(Base):
    __tablename__ = "market_holidays"

    id: Mapped[int] = mapped_column(primary_key=True)
    holiday_date: Mapped[date] = mapped_column(Date, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    exchange: Mapped[str] = mapped_column(String(10), default="NSE")
```

- [ ] **Step 10: Create HoldingsSnapshot model**

```python
# backend/app/models/holdings_snapshot.py
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class HoldingsSnapshot(Base):
    __tablename__ = "holdings_snapshot"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    snapshot_date: Mapped[date] = mapped_column(Date, index=True)
    symbol: Mapped[str] = mapped_column(String(50))
    exchange: Mapped[str] = mapped_column(String(10))
    quantity: Mapped[int] = mapped_column(Integer)
    avg_price: Mapped[float] = mapped_column(Float)
    close_price: Mapped[float] = mapped_column(Float)
    pnl: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- [ ] **Step 11: Create models/__init__.py to re-export all models**

```python
# backend/app/models/__init__.py
from app.models.broker_token import BrokerToken
from app.models.holdings_snapshot import HoldingsSnapshot
from app.models.market_holiday import MarketHoliday
from app.models.order import Order
from app.models.risk_config import RiskConfig
from app.models.user import User
from app.models.watchlist import WatchlistItem

__all__ = [
    "User",
    "BrokerToken",
    "WatchlistItem",
    "Order",
    "RiskConfig",
    "MarketHoliday",
    "HoldingsSnapshot",
]
```

- [ ] **Step 12: Update alembic/env.py to import all models**

Add this import at the top of `backend/alembic/env.py` (after the existing imports):

```python
import app.models  # noqa: F401 — ensures all models are registered with Base
```

- [ ] **Step 13: Add more model tests**

```python
# Append to backend/tests/test_models.py

from app.models.broker_token import BrokerToken
from app.models.watchlist import WatchlistItem
from app.models.order import Order
from app.models.risk_config import RiskConfig
from app.models.market_holiday import MarketHoliday

from datetime import datetime, date, timezone


def test_order_model_creation(db):
    user = User(email="trader@example.com", hashed_password="h", name="Trader", pin="0000")
    db.add(user)
    db.flush()

    order = Order(
        user_id=user.id,
        symbol="INFY",
        exchange="NSE",
        action="BUY",
        order_type="LIMIT",
        quantity=50,
        price=1450.0,
        stop_loss=1407.0,
        target_price=1520.0,
        status="pending",
        mode="paper",
    )
    db.add(order)
    db.flush()

    assert order.id is not None
    assert order.symbol == "INFY"
    assert order.action == "BUY"
    assert order.mode == "paper"


def test_risk_config_defaults(db):
    user = User(email="risk@example.com", hashed_password="h", name="Risk", pin="0000")
    db.add(user)
    db.flush()

    config = RiskConfig(user_id=user.id)
    db.add(config)
    db.flush()

    assert config.max_trade_value_auto == 5000.0
    assert config.max_trade_value_absolute == 100000.0
    assert config.max_trades_per_day == 10
    assert config.default_stop_loss_pct == 3.0
    assert config.max_daily_loss == 10000.0
    assert config.min_recommendation_confidence == 70.0
    assert config.paper_trading_initial_funds == 1000000.0


def test_watchlist_unique_constraint(db):
    user = User(email="wl@example.com", hashed_password="h", name="WL", pin="0000")
    db.add(user)
    db.flush()

    item1 = WatchlistItem(user_id=user.id, symbol="INFY", exchange="NSE")
    db.add(item1)
    db.flush()

    item2 = WatchlistItem(user_id=user.id, symbol="INFY", exchange="NSE")
    db.add(item2)

    from sqlalchemy.exc import IntegrityError
    import pytest
    with pytest.raises(IntegrityError):
        db.flush()


def test_market_holiday_model(db):
    holiday = MarketHoliday(
        holiday_date=date(2026, 1, 26),
        name="Republic Day",
        exchange="NSE",
    )
    db.add(holiday)
    db.flush()

    assert holiday.id is not None
    assert holiday.name == "Republic Day"
```

- [ ] **Step 14: Run all model tests**

```bash
cd backend
pytest tests/test_models.py -v
```

Expected: All PASS

- [ ] **Step 15: Generate and run Alembic migration**

```bash
cd backend
alembic revision --autogenerate -m "initial models"
alembic upgrade head
```

- [ ] **Step 16: Commit**

```bash
git add backend/
git commit -m "feat: core database models — User, Order, RiskConfig, Watchlist, etc."
```

---

## Task 4: Broker Types and Base Adapter

**Files:**
- Create: `backend/app/broker/types.py`
- Create: `backend/app/broker/base.py`
- Test: `backend/tests/test_broker_base.py`

- [ ] **Step 1: Write failing test for broker types**

```python
# backend/tests/test_broker_base.py
from app.broker.types import Holding, Position, Funds, Quote, OrderRequest, OrderResponse


def test_holding_creation():
    h = Holding(
        symbol="INFY",
        exchange="NSE",
        quantity=100,
        avg_price=1400.0,
        last_price=1450.0,
        pnl=5000.0,
        pnl_pct=3.57,
    )
    assert h.symbol == "INFY"
    assert h.quantity == 100
    assert h.pnl == 5000.0


def test_funds_creation():
    f = Funds(
        available_cash=215000.0,
        used_margin=50000.0,
        total_balance=265000.0,
    )
    assert f.available_cash == 215000.0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend
pytest tests/test_broker_base.py::test_holding_creation -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Create broker types**

```python
# backend/app/broker/types.py
from dataclasses import dataclass
from typing import Optional


@dataclass
class Holding:
    symbol: str
    exchange: str
    quantity: int
    avg_price: float
    last_price: float
    pnl: float
    pnl_pct: float
    instrument_token: Optional[int] = None


@dataclass
class Position:
    symbol: str
    exchange: str
    quantity: int
    avg_price: float
    last_price: float
    pnl: float
    pnl_pct: float
    product: str = "MIS"  # MIS (intraday), CNC (delivery), NRML (F&O)
    instrument_token: Optional[int] = None


@dataclass
class Funds:
    available_cash: float
    used_margin: float
    total_balance: float


@dataclass
class Quote:
    symbol: str
    exchange: str
    last_price: float
    open: float
    high: float
    low: float
    close: float
    volume: int
    timestamp: Optional[str] = None


@dataclass
class Candle:
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: int


@dataclass
class OrderRequest:
    symbol: str
    exchange: str
    action: str  # "BUY" or "SELL"
    order_type: str  # "MARKET", "LIMIT", "SL", "SL-M"
    quantity: int
    product: str = "CNC"  # CNC (delivery), MIS (intraday), NRML (F&O)
    price: Optional[float] = None
    trigger_price: Optional[float] = None


@dataclass
class OrderResponse:
    order_id: str
    status: str
    message: str
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd backend
pytest tests/test_broker_base.py -v
```

Expected: PASS

- [ ] **Step 5: Write test for BrokerAdapter ABC**

```python
# Append to backend/tests/test_broker_base.py
import pytest
from app.broker.base import BrokerAdapter


def test_broker_adapter_is_abstract():
    with pytest.raises(TypeError):
        BrokerAdapter()


def test_broker_adapter_subclass_must_implement_methods():
    class IncompleteBroker(BrokerAdapter):
        pass

    with pytest.raises(TypeError):
        IncompleteBroker()
```

- [ ] **Step 6: Create BrokerAdapter ABC**

```python
# backend/app/broker/base.py
from abc import ABC, abstractmethod
from typing import Callable, Optional

from app.broker.types import (
    Candle,
    Funds,
    Holding,
    OrderRequest,
    OrderResponse,
    Position,
    Quote,
)


class BrokerAdapter(ABC):
    @abstractmethod
    def authenticate(self, request_token: str) -> str:
        """Exchange request token for access token. Returns access token."""
        ...

    @abstractmethod
    def set_access_token(self, access_token: str) -> None:
        """Set the access token for subsequent API calls."""
        ...

    @abstractmethod
    def get_holdings(self) -> list[Holding]:
        ...

    @abstractmethod
    def get_positions(self) -> list[Position]:
        ...

    @abstractmethod
    def get_funds(self) -> Funds:
        ...

    @abstractmethod
    def get_live_quote(self, symbols: list[str]) -> dict[str, Quote]:
        ...

    @abstractmethod
    def place_order(self, order: OrderRequest) -> OrderResponse:
        ...

    @abstractmethod
    def modify_order(self, order_id: str, changes: dict) -> OrderResponse:
        ...

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        ...

    @abstractmethod
    def get_orders(self) -> list[dict]:
        ...

    @abstractmethod
    def get_historical(
        self, symbol: str, from_dt: str, to_dt: str, interval: str
    ) -> list[Candle]:
        ...

    @abstractmethod
    def get_login_url(self) -> str:
        """Return the broker's OAuth login URL."""
        ...
```

- [ ] **Step 7: Run all broker tests**

```bash
cd backend
pytest tests/test_broker_base.py -v
```

Expected: All PASS

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat: broker types (Holding, Position, Funds, etc.) and BrokerAdapter ABC"
```

---

## Task 5: Zerodha Broker Adapter

**Files:**
- Create: `backend/app/broker/zerodha.py`
- Test: `backend/tests/test_zerodha.py`

- [ ] **Step 1: Write failing test for ZerodhaBroker**

```python
# backend/tests/test_zerodha.py
from unittest.mock import MagicMock, patch

import pytest

from app.broker.zerodha import ZerodhaBroker
from app.broker.types import OrderRequest


@pytest.fixture
def mock_kite():
    with patch("app.broker.zerodha.KiteConnect") as MockKite:
        kite_instance = MagicMock()
        MockKite.return_value = kite_instance
        yield kite_instance


@pytest.fixture
def broker(mock_kite):
    return ZerodhaBroker(api_key="test_key", api_secret="test_secret")


def test_get_login_url(broker, mock_kite):
    mock_kite.login_url.return_value = "https://kite.zerodha.com/connect/login?api_key=test_key"
    url = broker.get_login_url()
    assert "kite.zerodha.com" in url


def test_authenticate(broker, mock_kite):
    mock_kite.generate_session.return_value = {"access_token": "abc123"}
    token = broker.authenticate("request_token_xyz")
    assert token == "abc123"
    mock_kite.generate_session.assert_called_once_with("request_token_xyz", api_secret="test_secret")


def test_get_holdings(broker, mock_kite):
    mock_kite.holdings.return_value = [
        {
            "tradingsymbol": "INFY",
            "exchange": "NSE",
            "quantity": 100,
            "average_price": 1400.0,
            "last_price": 1450.0,
            "pnl": 5000.0,
            "instrument_token": 408065,
        }
    ]
    holdings = broker.get_holdings()
    assert len(holdings) == 1
    assert holdings[0].symbol == "INFY"
    assert holdings[0].quantity == 100
    assert holdings[0].pnl == 5000.0


def test_get_funds(broker, mock_kite):
    mock_kite.margins.return_value = {
        "equity": {
            "available": {"live_balance": 215000.0, "cash": 215000.0},
            "utilised": {"debits": 50000.0},
            "net": 265000.0,
        }
    }
    funds = broker.get_funds()
    assert funds.available_cash == 215000.0
    assert funds.used_margin == 50000.0
    assert funds.total_balance == 265000.0


def test_place_order(broker, mock_kite):
    mock_kite.place_order.return_value = "220101000001"
    order = OrderRequest(
        symbol="INFY",
        exchange="NSE",
        action="BUY",
        order_type="LIMIT",
        quantity=50,
        product="CNC",
        price=1450.0,
    )
    response = broker.place_order(order)
    assert response.order_id == "220101000001"
    assert response.status == "placed"


def test_cancel_order(broker, mock_kite):
    mock_kite.cancel_order.return_value = "220101000001"
    result = broker.cancel_order("220101000001")
    assert result is True


def test_get_positions(broker, mock_kite):
    mock_kite.positions.return_value = {
        "net": [
            {
                "tradingsymbol": "SBIN",
                "exchange": "NSE",
                "quantity": 200,
                "average_price": 620.0,
                "last_price": 635.0,
                "pnl": 3000.0,
                "product": "MIS",
                "instrument_token": 779521,
            }
        ]
    }
    positions = broker.get_positions()
    assert len(positions) == 1
    assert positions[0].symbol == "SBIN"
    assert positions[0].product == "MIS"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend
pytest tests/test_zerodha.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'app.broker.zerodha'`

- [ ] **Step 3: Implement ZerodhaBroker**

```python
# backend/app/broker/zerodha.py
from kiteconnect import KiteConnect

from app.broker.base import BrokerAdapter
from app.broker.types import (
    Candle,
    Funds,
    Holding,
    OrderRequest,
    OrderResponse,
    Position,
    Quote,
)


class ZerodhaBroker(BrokerAdapter):
    def __init__(self, api_key: str, api_secret: str):
        self.api_key = api_key
        self.api_secret = api_secret
        self.kite = KiteConnect(api_key=api_key)

    def get_login_url(self) -> str:
        return self.kite.login_url()

    def authenticate(self, request_token: str) -> str:
        data = self.kite.generate_session(request_token, api_secret=self.api_secret)
        access_token = data["access_token"]
        self.kite.set_access_token(access_token)
        return access_token

    def set_access_token(self, access_token: str) -> None:
        self.kite.set_access_token(access_token)

    def get_holdings(self) -> list[Holding]:
        raw = self.kite.holdings()
        return [
            Holding(
                symbol=h["tradingsymbol"],
                exchange=h["exchange"],
                quantity=h["quantity"],
                avg_price=h["average_price"],
                last_price=h["last_price"],
                pnl=h["pnl"],
                pnl_pct=(h["pnl"] / (h["average_price"] * h["quantity"]) * 100)
                if h["average_price"] and h["quantity"]
                else 0.0,
                instrument_token=h.get("instrument_token"),
            )
            for h in raw
        ]

    def get_positions(self) -> list[Position]:
        raw = self.kite.positions()
        return [
            Position(
                symbol=p["tradingsymbol"],
                exchange=p["exchange"],
                quantity=p["quantity"],
                avg_price=p["average_price"],
                last_price=p["last_price"],
                pnl=p["pnl"],
                pnl_pct=(p["pnl"] / (p["average_price"] * abs(p["quantity"])) * 100)
                if p["average_price"] and p["quantity"]
                else 0.0,
                product=p["product"],
                instrument_token=p.get("instrument_token"),
            )
            for p in raw["net"]
        ]

    def get_funds(self) -> Funds:
        margins = self.kite.margins()
        equity = margins["equity"]
        return Funds(
            available_cash=equity["available"]["cash"],
            used_margin=equity["utilised"]["debits"],
            total_balance=equity["net"],
        )

    def get_live_quote(self, symbols: list[str]) -> dict[str, Quote]:
        raw = self.kite.quote(symbols)
        result = {}
        for key, data in raw.items():
            ohlc = data.get("ohlc", {})
            result[key] = Quote(
                symbol=data.get("instrument_token", key),
                exchange="",
                last_price=data["last_price"],
                open=ohlc.get("open", 0),
                high=ohlc.get("high", 0),
                low=ohlc.get("low", 0),
                close=ohlc.get("close", 0),
                volume=data.get("volume", 0),
            )
        return result

    def place_order(self, order: OrderRequest) -> OrderResponse:
        variety = "regular"
        kite_order_type = {
            "MARKET": "MARKET",
            "LIMIT": "LIMIT",
            "SL": "SL",
            "SL-M": "SL-M",
        }[order.order_type]

        kwargs = {
            "variety": variety,
            "exchange": order.exchange,
            "tradingsymbol": order.symbol,
            "transaction_type": order.action,
            "quantity": order.quantity,
            "product": order.product,
            "order_type": kite_order_type,
        }
        if order.price is not None:
            kwargs["price"] = order.price
        if order.trigger_price is not None:
            kwargs["trigger_price"] = order.trigger_price

        order_id = self.kite.place_order(**kwargs)
        return OrderResponse(order_id=str(order_id), status="placed", message="Order placed")

    def modify_order(self, order_id: str, changes: dict) -> OrderResponse:
        self.kite.modify_order(variety="regular", order_id=order_id, **changes)
        return OrderResponse(order_id=order_id, status="modified", message="Order modified")

    def cancel_order(self, order_id: str) -> bool:
        self.kite.cancel_order(variety="regular", order_id=order_id)
        return True

    def get_orders(self) -> list[dict]:
        return self.kite.orders()

    def get_historical(
        self, symbol: str, from_dt: str, to_dt: str, interval: str
    ) -> list[Candle]:
        instrument_token = symbol  # caller passes instrument_token as string
        raw = self.kite.historical_data(
            instrument_token=int(instrument_token),
            from_date=from_dt,
            to_date=to_dt,
            interval=interval,
        )
        return [
            Candle(
                timestamp=str(c["date"]),
                open=c["open"],
                high=c["high"],
                low=c["low"],
                close=c["close"],
                volume=c["volume"],
            )
            for c in raw
        ]
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/test_zerodha.py -v
```

Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: ZerodhaBroker adapter — holdings, positions, funds, orders via Kite Connect"
```

---

## Task 6: Redis Client and Token Caching

**Files:**
- Create: `backend/app/redis_client.py`
- Create: `backend/app/services/broker_service.py`
- Test: `backend/tests/test_broker_service.py`

- [ ] **Step 1: Create Redis client**

```python
# backend/app/redis_client.py
import redis

from app.config import settings

redis_client = redis.from_url(settings.redis_url, decode_responses=True)
```

- [ ] **Step 2: Write failing test for broker service token caching**

```python
# backend/tests/test_broker_service.py
from unittest.mock import MagicMock, patch

import pytest

from app.services.broker_service import BrokerService


@pytest.fixture
def mock_redis():
    with patch("app.services.broker_service.redis_client") as mock_r:
        mock_r.get.return_value = None
        mock_r.setex.return_value = True
        yield mock_r


@pytest.fixture
def mock_broker():
    return MagicMock()


@pytest.fixture
def service(mock_broker, mock_redis):
    return BrokerService(broker=mock_broker, user_id=1)


def test_get_cached_token_returns_none_when_empty(service, mock_redis):
    mock_redis.get.return_value = None
    token = service.get_cached_token()
    assert token is None


def test_get_cached_token_returns_token(service, mock_redis):
    mock_redis.get.return_value = "cached_token_abc"
    token = service.get_cached_token()
    assert token == "cached_token_abc"


def test_cache_token_stores_with_ttl(service, mock_redis):
    service.cache_token("new_token_abc", ttl_seconds=3600)
    mock_redis.setex.assert_called_once_with("broker_token:1", 3600, "new_token_abc")


def test_authenticate_caches_token(service, mock_broker, mock_redis):
    mock_broker.authenticate.return_value = "fresh_token"
    token = service.authenticate("request_token_xyz")
    assert token == "fresh_token"
    mock_redis.setex.assert_called_once()
    mock_broker.set_access_token.assert_called_once_with("fresh_token")


def test_is_authenticated_true(service, mock_redis):
    mock_redis.get.return_value = "some_token"
    assert service.is_authenticated() is True


def test_is_authenticated_false(service, mock_redis):
    mock_redis.get.return_value = None
    assert service.is_authenticated() is False
```

- [ ] **Step 3: Run test to verify it fails**

```bash
cd backend
pytest tests/test_broker_service.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 4: Implement BrokerService**

```python
# backend/app/services/broker_service.py
from app.broker.base import BrokerAdapter
from app.redis_client import redis_client

# Default TTL: until 6 AM next day (roughly 22 hours max)
DEFAULT_TOKEN_TTL = 79200  # 22 hours in seconds


class BrokerService:
    def __init__(self, broker: BrokerAdapter, user_id: int):
        self.broker = broker
        self.user_id = user_id
        self._token_key = f"broker_token:{user_id}"

    def get_cached_token(self) -> str | None:
        return redis_client.get(self._token_key)

    def cache_token(self, token: str, ttl_seconds: int = DEFAULT_TOKEN_TTL) -> None:
        redis_client.setex(self._token_key, ttl_seconds, token)

    def authenticate(self, request_token: str) -> str:
        access_token = self.broker.authenticate(request_token)
        self.cache_token(access_token)
        self.broker.set_access_token(access_token)
        return access_token

    def ensure_authenticated(self) -> bool:
        token = self.get_cached_token()
        if token:
            self.broker.set_access_token(token)
            return True
        return False

    def is_authenticated(self) -> bool:
        return self.get_cached_token() is not None

    def get_login_url(self) -> str:
        return self.broker.get_login_url()
```

- [ ] **Step 5: Run tests**

```bash
cd backend
pytest tests/test_broker_service.py -v
```

Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: Redis token caching and BrokerService with auth management"
```

---

## Task 7: Auth Service (JWT)

**Files:**
- Create: `backend/app/services/auth_service.py`
- Test: `backend/tests/test_auth_service.py`

- [ ] **Step 1: Write failing test for JWT and password hashing**

```python
# backend/tests/test_auth_service.py
import pytest

from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password():
    password = "my_secure_password"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong_password", hashed) is False


def test_create_and_decode_access_token():
    token = create_access_token(user_id=42)
    payload = decode_token(token)
    assert payload["sub"] == 42
    assert payload["type"] == "access"


def test_create_and_decode_refresh_token():
    token = create_refresh_token(user_id=42)
    payload = decode_token(token)
    assert payload["sub"] == 42
    assert payload["type"] == "refresh"


def test_decode_invalid_token():
    payload = decode_token("invalid.token.here")
    assert payload is None


def test_create_trade_approval_token():
    from app.services.auth_service import create_trade_approval_token

    token = create_trade_approval_token(trade_id=99, action="approve")
    payload = decode_token(token)
    assert payload["trade_id"] == 99
    assert payload["action"] == "approve"
    assert payload["type"] == "trade_approval"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend
pytest tests/test_auth_service.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement auth service**

```python
# backend/app/services/auth_service.py
from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_access_token_expire_minutes)
    payload = {"sub": user_id, "type": "access", "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.jwt_refresh_token_expire_days)
    payload = {"sub": user_id, "type": "refresh", "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def create_trade_approval_token(trade_id: int, action: str, expiry_minutes: int = 30) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)
    payload = {
        "trade_id": trade_id,
        "action": action,
        "type": "trade_approval",
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    except (jwt.InvalidTokenError, jwt.ExpiredSignatureError):
        return None
```

- [ ] **Step 4: Run tests**

```bash
cd backend
pytest tests/test_auth_service.py -v
```

Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: auth service — JWT tokens (access, refresh, trade approval) + password hashing"
```

---

## Task 8: Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/auth.py`
- Create: `backend/app/schemas/portfolio.py`
- Create: `backend/app/schemas/order.py`
- Create: `backend/app/schemas/watchlist.py`

- [ ] **Step 1: Create auth schemas**

```python
# backend/app/schemas/auth.py
from pydantic import BaseModel, EmailStr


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
    mode: str  # "paper" or "live"
    pin: str
```

- [ ] **Step 2: Create portfolio schemas**

```python
# backend/app/schemas/portfolio.py
from pydantic import BaseModel


class HoldingSchema(BaseModel):
    symbol: str
    exchange: str
    quantity: int
    avg_price: float
    last_price: float
    pnl: float
    pnl_pct: float


class PositionSchema(BaseModel):
    symbol: str
    exchange: str
    quantity: int
    avg_price: float
    last_price: float
    pnl: float
    pnl_pct: float
    product: str


class FundsSchema(BaseModel):
    available_cash: float
    used_margin: float
    total_balance: float


class PortfolioSummary(BaseModel):
    total_value: float
    total_pnl: float
    total_pnl_pct: float
    holdings_count: int
    positions_count: int
    funds: FundsSchema
```

- [ ] **Step 3: Create order schemas**

```python
# backend/app/schemas/order.py
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class OrderCreate(BaseModel):
    symbol: str
    exchange: str = "NSE"
    action: str  # "BUY" or "SELL"
    order_type: str = "MARKET"  # "MARKET", "LIMIT", "SL", "SL-M"
    quantity: int
    product: str = "CNC"  # "CNC", "MIS", "NRML"
    price: Optional[float] = None
    trigger_price: Optional[float] = None
    stop_loss: Optional[float] = None
    target_price: Optional[float] = None


class OrderSchema(BaseModel):
    id: int
    symbol: str
    exchange: str
    action: str
    order_type: str
    quantity: int
    price: Optional[float]
    stop_loss: Optional[float]
    target_price: Optional[float]
    status: str
    mode: str
    executed_price: Optional[float]
    pnl: Optional[float]
    broker_order_id: Optional[str]
    reason: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class OrderModify(BaseModel):
    price: Optional[float] = None
    quantity: Optional[int] = None
    trigger_price: Optional[float] = None
    order_type: Optional[str] = None
```

- [ ] **Step 4: Create watchlist schemas**

```python
# backend/app/schemas/watchlist.py
from datetime import datetime

from pydantic import BaseModel


class WatchlistAdd(BaseModel):
    symbol: str
    exchange: str = "NSE"


class WatchlistItemSchema(BaseModel):
    id: int
    symbol: str
    exchange: str
    added_at: datetime

    model_config = {"from_attributes": True}
```

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "feat: Pydantic schemas for auth, portfolio, orders, watchlist"
```

---

## Task 9: API Dependencies

**Files:**
- Create: `backend/app/api/deps.py`

- [ ] **Step 1: Create API dependencies**

```python
# backend/app/api/deps.py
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
    user = db.query(User).filter(User.id == payload["sub"]).first()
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
```

- [ ] **Step 2: Commit**

```bash
git add backend/
git commit -m "feat: API dependencies — get_current_user, get_broker_service"
```

---

## Task 10: Auth API Endpoints

**Files:**
- Create: `backend/app/api/auth.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_api_auth.py`

- [ ] **Step 1: Write failing test for auth endpoints**

```python
# backend/tests/test_api_auth.py
from unittest.mock import patch

from app.models.user import User
from app.services.auth_service import hash_password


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


def test_get_broker_status_not_connected(client, db):
    user = User(
        email="broker@example.com",
        hashed_password=hash_password("pass"),
        name="Broker",
        pin="1234",
    )
    db.add(user)
    db.commit()

    from app.services.auth_service import create_access_token
    token = create_access_token(user_id=user.id)

    with patch("app.api.deps.BrokerService") as MockBS:
        instance = MockBS.return_value
        instance.is_authenticated.return_value = False
        instance.get_login_url.return_value = "https://kite.zerodha.com/connect/login"

        response = client.get(
            "/api/auth/broker-status",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend
pytest tests/test_api_auth.py -v
```

Expected: FAIL — routes not found (404)

- [ ] **Step 3: Implement auth API**

```python
# backend/app/api/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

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
from app.api.deps import get_current_user, get_broker_service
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
def broker_status(
    broker_svc: BrokerService = Depends(get_broker_service),
):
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
    access_token = broker_svc.authenticate(data.request_token)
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
```

- [ ] **Step 4: Register router in main.py**

Replace `backend/app/main.py` with:

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.auth import router as auth_router

app = FastAPI(title="StockBot", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
```

- [ ] **Step 5: Run tests**

```bash
cd backend
pytest tests/test_api_auth.py -v
```

Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: auth API — register, login, broker status, Kite callback, trading mode toggle"
```

---

## Task 11: Portfolio API Endpoints

**Files:**
- Create: `backend/app/api/portfolio.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_api_portfolio.py`

- [ ] **Step 1: Write failing test for portfolio endpoints**

```python
# backend/tests/test_api_portfolio.py
from unittest.mock import MagicMock, patch

from app.broker.types import Funds, Holding, Position
from app.models.user import User
from app.services.auth_service import create_access_token, hash_password
from app.api.deps import get_broker_service


def _auth_header(user_id: int) -> dict:
    token = create_access_token(user_id=user_id)
    return {"Authorization": f"Bearer {token}"}


def _create_user(db) -> User:
    user = User(
        email=f"portfolio_{id(db)}@test.com",
        hashed_password=hash_password("pass"),
        name="Test",
        pin="1234",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _mock_broker_service():
    svc = MagicMock()
    svc.broker.get_holdings.return_value = [
        Holding(
            symbol="INFY", exchange="NSE", quantity=100,
            avg_price=1400.0, last_price=1450.0, pnl=5000.0, pnl_pct=3.57,
        )
    ]
    svc.broker.get_positions.return_value = [
        Position(
            symbol="SBIN", exchange="NSE", quantity=200,
            avg_price=620.0, last_price=635.0, pnl=3000.0, pnl_pct=2.42, product="MIS",
        )
    ]
    svc.broker.get_funds.return_value = Funds(
        available_cash=215000.0, used_margin=50000.0, total_balance=265000.0,
    )
    svc.is_authenticated.return_value = True
    return svc


def test_get_holdings(client, db):
    from app.main import app
    user = _create_user(db)
    mock_svc = _mock_broker_service()
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.get("/api/portfolio/holdings", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["symbol"] == "INFY"

    app.dependency_overrides.pop(get_broker_service, None)


def test_get_positions(client, db):
    from app.main import app
    user = _create_user(db)
    mock_svc = _mock_broker_service()
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.get("/api/portfolio/positions", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["symbol"] == "SBIN"

    app.dependency_overrides.pop(get_broker_service, None)


def test_get_funds(client, db):
    from app.main import app
    user = _create_user(db)
    mock_svc = _mock_broker_service()
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.get("/api/portfolio/funds", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert data["available_cash"] == 215000.0

    app.dependency_overrides.pop(get_broker_service, None)


def test_get_summary(client, db):
    from app.main import app
    user = _create_user(db)
    mock_svc = _mock_broker_service()
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.get("/api/portfolio/summary", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert data["holdings_count"] == 1
    assert data["positions_count"] == 1

    app.dependency_overrides.pop(get_broker_service, None)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend
pytest tests/test_api_portfolio.py -v
```

Expected: FAIL — 404 not found

- [ ] **Step 3: Implement portfolio API**

```python
# backend/app/api/portfolio.py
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
            symbol=h.symbol,
            exchange=h.exchange,
            quantity=h.quantity,
            avg_price=h.avg_price,
            last_price=h.last_price,
            pnl=h.pnl,
            pnl_pct=h.pnl_pct,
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
            symbol=p.symbol,
            exchange=p.exchange,
            quantity=p.quantity,
            avg_price=p.avg_price,
            last_price=p.last_price,
            pnl=p.pnl,
            pnl_pct=p.pnl_pct,
            product=p.product,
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
```

- [ ] **Step 4: Register router in main.py**

Add to `backend/app/main.py`:

```python
from app.api.portfolio import router as portfolio_router
# ... after existing router includes
app.include_router(portfolio_router)
```

- [ ] **Step 5: Run tests**

```bash
cd backend
pytest tests/test_api_portfolio.py -v
```

Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: portfolio API — holdings, positions, funds, summary endpoints"
```

---

## Task 12: Orders API Endpoints

**Files:**
- Create: `backend/app/api/orders.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_api_orders.py`

- [ ] **Step 1: Write failing test for orders endpoints**

```python
# backend/tests/test_api_orders.py
from unittest.mock import MagicMock

from app.broker.types import OrderResponse
from app.models.user import User
from app.models.order import Order
from app.services.auth_service import create_access_token, hash_password
from app.api.deps import get_broker_service


def _auth_header(user_id: int) -> dict:
    token = create_access_token(user_id=user_id)
    return {"Authorization": f"Bearer {token}"}


def _create_user(db, email_prefix="orders") -> User:
    user = User(
        email=f"{email_prefix}_{id(db)}@test.com",
        hashed_password=hash_password("pass"),
        name="Test",
        pin="1234",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_place_order_paper_mode(client, db):
    user = _create_user(db, "paper")
    user.trading_mode = "paper"
    db.commit()

    response = client.post(
        "/api/orders",
        headers=_auth_header(user.id),
        json={
            "symbol": "INFY",
            "exchange": "NSE",
            "action": "BUY",
            "order_type": "LIMIT",
            "quantity": 50,
            "price": 1450.0,
            "stop_loss": 1407.0,
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["symbol"] == "INFY"
    assert data["mode"] == "paper"
    assert data["status"] == "executed"


def test_place_order_live_mode(client, db):
    from app.main import app
    user = _create_user(db, "live")
    user.trading_mode = "live"
    db.commit()

    mock_svc = MagicMock()
    mock_svc.is_authenticated.return_value = True
    mock_svc.broker.place_order.return_value = OrderResponse(
        order_id="ZRD123", status="placed", message="Order placed"
    )
    app.dependency_overrides[get_broker_service] = lambda: mock_svc

    response = client.post(
        "/api/orders",
        headers=_auth_header(user.id),
        json={
            "symbol": "INFY",
            "exchange": "NSE",
            "action": "BUY",
            "order_type": "LIMIT",
            "quantity": 50,
            "price": 1450.0,
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["mode"] == "live"
    assert data["broker_order_id"] == "ZRD123"

    app.dependency_overrides.pop(get_broker_service, None)


def test_list_orders(client, db):
    user = _create_user(db, "list")
    order = Order(
        user_id=user.id, symbol="TCS", exchange="NSE",
        action="BUY", order_type="MARKET", quantity=10,
        status="executed", mode="paper",
    )
    db.add(order)
    db.commit()

    response = client.get("/api/orders", headers=_auth_header(user.id))
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_get_order_detail(client, db):
    user = _create_user(db, "detail")
    order = Order(
        user_id=user.id, symbol="HDFC", exchange="NSE",
        action="SELL", order_type="LIMIT", quantity=25,
        price=2700.0, status="pending", mode="paper",
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    response = client.get(f"/api/orders/{order.id}", headers=_auth_header(user.id))
    assert response.status_code == 200
    assert response.json()["symbol"] == "HDFC"


def test_cancel_order(client, db):
    user = _create_user(db, "cancel")
    order = Order(
        user_id=user.id, symbol="RELIANCE", exchange="NSE",
        action="BUY", order_type="LIMIT", quantity=5,
        price=2500.0, status="pending", mode="paper",
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    response = client.delete(f"/api/orders/{order.id}", headers=_auth_header(user.id))
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend
pytest tests/test_api_orders.py -v
```

Expected: FAIL — 404

- [ ] **Step 3: Implement orders API**

```python
# backend/app/api/orders.py
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import Optional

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
```

- [ ] **Step 4: Register router in main.py**

Add to `backend/app/main.py`:

```python
from app.api.orders import router as orders_router
# ... after existing router includes
app.include_router(orders_router)
```

- [ ] **Step 5: Run tests**

```bash
cd backend
pytest tests/test_api_orders.py -v
```

Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: orders API — place, list, detail, modify, cancel with paper/live mode"
```

---

## Task 13: Watchlist API Endpoints

**Files:**
- Create: `backend/app/api/watchlist.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_api_watchlist.py`

- [ ] **Step 1: Write failing test for watchlist endpoints**

```python
# backend/tests/test_api_watchlist.py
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend
pytest tests/test_api_watchlist.py -v
```

Expected: FAIL — 404

- [ ] **Step 3: Implement watchlist API**

```python
# backend/app/api/watchlist.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.models.watchlist import WatchlistItem
from app.schemas.watchlist import WatchlistAdd, WatchlistItemSchema

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


@router.get("", response_model=list[WatchlistItemSchema])
def list_watchlist(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(WatchlistItem)
        .filter(WatchlistItem.user_id == user.id)
        .order_by(WatchlistItem.added_at.desc())
        .all()
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=WatchlistItemSchema)
def add_to_watchlist(
    data: WatchlistAdd,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(WatchlistItem)
        .filter(
            WatchlistItem.user_id == user.id,
            WatchlistItem.symbol == data.symbol,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Already in watchlist")

    item = WatchlistItem(
        user_id=user.id,
        symbol=data.symbol,
        exchange=data.exchange,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{symbol}")
def remove_from_watchlist(
    symbol: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(WatchlistItem)
        .filter(
            WatchlistItem.user_id == user.id,
            WatchlistItem.symbol == symbol,
        )
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Not in watchlist")

    db.delete(item)
    db.commit()
    return {"status": "removed", "symbol": symbol}
```

- [ ] **Step 4: Register router in main.py**

Add to `backend/app/main.py`:

```python
from app.api.watchlist import router as watchlist_router
# ... after existing router includes
app.include_router(watchlist_router)
```

- [ ] **Step 5: Run tests**

```bash
cd backend
pytest tests/test_api_watchlist.py -v
```

Expected: All PASS

- [ ] **Step 6: Run all tests to verify nothing is broken**

```bash
cd backend
pytest tests/ -v
```

Expected: All PASS

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat: watchlist API — list, add, remove endpoints"
```

---

## Task 14: Final main.py and Integration Verification

**Files:**
- Modify: `backend/app/main.py` (final version)

- [ ] **Step 1: Finalize main.py with all routers**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.auth import router as auth_router
from app.api.portfolio import router as portfolio_router
from app.api.orders import router as orders_router
from app.api.watchlist import router as watchlist_router

app = FastAPI(title="StockBot", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(portfolio_router)
app.include_router(orders_router)
app.include_router(watchlist_router)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
```

- [ ] **Step 2: Run the full test suite**

```bash
cd backend
pytest tests/ -v --tb=short
```

Expected: All tests PASS

- [ ] **Step 3: Verify server starts and docs are accessible**

```bash
cd backend
uvicorn app.main:app --port 8000 &
sleep 2
curl http://localhost:8000/api/health
# Expected: {"status":"ok"}
curl -s http://localhost:8000/docs | head -5
# Expected: HTML content (Swagger UI)
kill %1
```

- [ ] **Step 4: Commit**

```bash
git add backend/
git commit -m "feat: finalize Plan 1 — all routers registered, integration verified"
```

---

## Summary

Plan 1 delivers:

- **Project scaffolding:** FastAPI app with config, health endpoint
- **Database:** PostgreSQL with SQLAlchemy 2.0, Alembic migrations, 7 models
- **Broker layer:** BrokerAdapter ABC + ZerodhaBroker implementation (holdings, positions, funds, orders)
- **Redis:** Token caching with BrokerService
- **Auth:** JWT (access + refresh + trade approval tokens), password hashing, register/login
- **API endpoints:**
  - Auth: register, login, broker status, Kite callback, trading mode toggle
  - Portfolio: holdings, positions, funds, summary
  - Orders: place (paper + live), list, detail, modify, cancel
  - Watchlist: list, add, remove
- **Tests:** Full test coverage for all modules

**Next plans build on this:**
- Plan 2 (Analysis Engine) adds technical/fundamental/sentiment analyzers + stocks search/detail API
- Plan 3 (Trade Engine) adds risk management, tiered approval, email notifications + settings API
- Plan 4 (Scheduler) adds all automated jobs + reports API
- Plan 5 (Frontend) adds the Next.js dashboard + WebSocket live prices (`subscribe_live` on BrokerAdapter)
