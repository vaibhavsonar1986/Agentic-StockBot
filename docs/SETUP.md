# StockBot Setup Guide

## Prerequisites

- Python 3.11+
- Git
- PostgreSQL (production) or SQLite (development)
- Redis (optional — falls back to in-memory for development)

## Backend Setup

### 1. Clone & Navigate

```bash
cd backend
```

### 2. Install Dependencies

**On a machine with unrestricted internet:**

```bash
# Unix/macOS
chmod +x scripts/install-deps.sh
./scripts/install-deps.sh

# Windows PowerShell
.\scripts\install-deps.ps1
```

**Manual install (if scripts fail):**

```bash
python3 -m venv .venv
source .venv/bin/activate    # Unix
# .\.venv\Scripts\Activate.ps1  # Windows

pip install --upgrade pip
pip install -e ".[dev]"
```

### 3. Known Dependency Issues

Some PyPI packages only have source distributions (`.tar.gz`) which may be blocked by corporate firewalls/proxies (HTTP 403). If you see these errors, install from GitHub:

| Package | Issue | GitHub Fallback |
|---------|-------|-----------------|
| `multitasking` | No wheel, required by `yfinance` | `pip install git+https://github.com/ranaroussi/multitasking.git` |
| `sgmllib3k` | No wheel, required by `feedparser` | `pip install git+https://github.com/hsoft/sgmllib.git` |
| `pandas_ta` | Beta version only | `pip install git+https://github.com/twopirllc/pandas-ta.git` |

After installing GitHub fallbacks, retry: `pip install yfinance feedparser`

### 4. Environment Configuration

```bash
cp .env.example .env
# Edit .env with your actual credentials
```

**Required keys:**

| Key | Description | How to get |
|-----|-------------|-----------|
| `DATABASE_URL` | SQLite (dev) or PostgreSQL (prod) | Default works for dev |
| `KITE_API_KEY` | Zerodha Kite Connect API key | [Kite Developer Console](https://developers.kite.trade/) |
| `KITE_API_SECRET` | Kite Connect API secret | Same as above |
| `GMAIL_ADDRESS` | Your Gmail address | Your Gmail account |
| `GMAIL_APP_PASSWORD` | Gmail App Password (NOT regular password) | [Google App Passwords](https://myaccount.google.com/apppasswords) — requires 2FA |
| `GEMINI_API_KEY` | Google Gemini API key | [Google AI Studio](https://aistudio.google.com/apikey) |
| `SECRET_KEY` | JWT signing secret | Generate: `python -c "import secrets; print(secrets.token_hex(32))"` |

### 5. Run Database Migrations

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
```

### 6. Run Tests

```bash
pytest tests/ -v
```

### 7. Start Development Server

```bash
uvicorn app.main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

---

## All Python Dependencies

### Core

| Package | Purpose | Version |
|---------|---------|---------|
| `fastapi` | Web framework | >=0.115.0 |
| `uvicorn` | ASGI server | >=0.30.0 |
| `sqlalchemy` | ORM | >=2.0.0 |
| `alembic` | DB migrations | >=1.13.0 |
| `psycopg2-binary` | PostgreSQL driver | >=2.9.0 |
| `redis` | Cache/queue | >=5.0.0 |
| `pyjwt` | JWT tokens | >=2.8.0 |
| `bcrypt` | Password hashing | (via passlib) |
| `pydantic` | Data validation | >=2.0.0 |
| `pydantic-settings` | Env config | >=2.0.0 |
| `httpx` | HTTP client | >=0.27.0 |
| `cryptography` | Encryption | >=42.0.0 |

### Analysis (Plan 2)

| Package | Purpose | Version |
|---------|---------|---------|
| `pandas` | Data manipulation | >=2.0.0 |
| `pandas_ta` | Technical indicators (RSI, MACD, etc.) | >=0.4.0b |
| `yfinance` | Historical stock data, fundamentals | >=0.2.0 |
| `feedparser` | RSS feed parsing (news) | >=6.0.0 |
| `google-generativeai` | Gemini LLM API | >=0.8.0 |

### Broker

| Package | Purpose | Version |
|---------|---------|---------|
| `kiteconnect` | Zerodha Kite Connect SDK | >=5.0.0 |

### Dev

| Package | Purpose | Version |
|---------|---------|---------|
| `pytest` | Testing | >=8.0.0 |
| `pytest-asyncio` | Async test support | >=0.23.0 |
