# StockBot — Design Specification

**Date:** 2026-04-08
**Status:** Draft
**Author:** Vaibhav Sonar + Claude

---

## 1. Overview

StockBot is a personal AI-powered stock trading assistant that connects to Zerodha (Kite Connect), analyzes markets using technical, fundamental, and sentiment analysis, and provides actionable trade recommendations with tiered auto-execution. It features a web dashboard for portfolio management, a pluggable notification system (email-first), and a paper trading mode for risk-free validation.

### Goals
- Automate stock analysis across Indian equities and F&O (NSE/BSE)
- Provide AI-driven buy/sell recommendations with confidence scores
- Execute trades via tiered approval (auto-execute small, approve large)
- Deliver real-time portfolio dashboard with charting and order placement
- Send daily PnL reports and trade alerts via email
- Start as a personal tool, architected to scale to multi-user

### Prerequisites
- Zerodha account with Kite Connect API subscription (~Rs.2,000/month)
- Google Gemini API key (free tier)
- Gmail account with App Password enabled (2FA required)
- Node.js 18+ and Python 3.11+ installed

### Non-Goals (Phase 2+)
- Multi-broker support (Groww, Upstox, Angel One)
- SMS / WhatsApp / Telegram notifications
- Mobile app
- Options strategy builder (spreads, straddles)
- Multi-user auth and subscription model
- Social sentiment (Twitter/Reddit scanning)

---

## 2. Architecture

### 2.1 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js (React), TypeScript, TailwindCSS |
| Charts | Lightweight Charts (TradingView open-source) |
| Backend | FastAPI (Python 3.11+) |
| Database | PostgreSQL |
| Cache & Queue | Redis |
| Task Scheduler | APScheduler |
| Broker API | Zerodha Kite Connect |
| LLM (Primary) | Google Gemini (free tier) |
| LLM (Pluggable) | Claude / GPT (via adapter) |
| Historical Data | yfinance |
| Email | Gmail SMTP |
| Auth | JWT tokens |

### 2.2 System Layers

```
USER LAYER
  Next.js Dashboard | Email Notifications | [SMS/Chat Bot - Future]
       |
API GATEWAY (FastAPI)
  REST API | WebSocket (Live Prices) | JWT Auth
       |
CORE MODULES (Python)
  Broker | Analyzer | AI Engine | Trade Engine | Notifier | Scheduler
       |
DATA LAYER
  PostgreSQL | Redis | yfinance
       |
EXTERNAL SERVICES
  Zerodha Kite API | Google Gemini API | Gmail SMTP | News RSS Feeds
```

### 2.3 Design Principles

- **Modular Monolith** — 6 core modules, single deployment unit. Each module has clear interfaces. Extract to microservices when scale demands it.
- **API-First** — All frontend interactions go through REST/WebSocket. This enables future mobile apps and chat bots to use the same backend.
- **Adapter Pattern** — Broker, LLM, and Notification modules use adapter interfaces. Swap or add providers without touching core logic.
- **Fail-Safe** — No trade executes without valid broker token. System degrades gracefully when services are unavailable.

---

## 3. Broker Integration (Zerodha Kite Connect)

### 3.1 API Functions

| Function | Kite Endpoint | Purpose |
|----------|--------------|---------|
| Get holdings | `GET /portfolio/holdings` | Current stock holdings |
| Get positions | `GET /portfolio/positions` | Open intraday/F&O positions |
| Get funds | `GET /user/margins` | Available cash and margin |
| Live quotes | WebSocket (`KiteTicker`) | Real-time price streaming |
| Place order | `POST /orders/regular` | Buy/sell equities & F&O |
| Modify order | `PUT /orders/regular/{id}` | Modify pending orders |
| Cancel order | `DELETE /orders/regular/{id}` | Cancel pending orders |
| Order history | `GET /orders` | Track placed orders |
| Historical data | `GET /instruments/historical` | OHLCV candle data |
| Instruments list | `GET /instruments` | Full list of tradeable instruments (refreshed daily at 8:00 AM IST) |

### 3.2 Authentication Flow

Kite Connect uses OAuth. Access tokens expire daily at 6:00 AM IST.

**Daily auth flow:**
1. **8:30 AM** — System checks if access token is valid
2. If expired, sends email with Kite login link
3. User clicks link, logs into Kite (2FA), system captures `request_token`
4. System exchanges `request_token` for `access_token`
5. Token cached in Redis with TTL until 6:00 AM next day
6. **9:00 AM** — Reminder email if still not authenticated
7. **9:15 AM** — Final reminder ("market is open, you're missing opportunities")

**If user never authenticates:**
- Dashboard shows banner: "Broker disconnected — click to re-authenticate"
- Analysis and recommendations continue (using yfinance + cached data)
- Order placement blocked — recommendations queued, not lost
- Once authenticated, system shows pending queue: "These trades were suggested while offline. Execute?"
- Dashboard always has a "Reconnect Broker" button
- Any reminder email contains the login link

### 3.3 Adapter Interface

```python
class BrokerAdapter(ABC):
    def authenticate(self, credentials) -> str  # returns token
    def get_holdings(self) -> list[Holding]
    def get_positions(self) -> list[Position]
    def get_funds(self) -> Funds
    def get_live_quote(self, symbols: list[str]) -> dict[str, Quote]
    def place_order(self, order: OrderRequest) -> OrderResponse
    def modify_order(self, order_id: str, changes: dict) -> OrderResponse
    def cancel_order(self, order_id: str) -> bool
    def get_orders(self) -> list[Order]
    def get_historical(self, symbol, from_dt, to_dt, interval) -> list[Candle]
    def subscribe_live(self, symbols, callback) -> None  # WebSocket
```

**Implementations:**
- `ZerodhaBroker` — active (Kite Connect)
- `GrowwBroker` — future
- `UpstoxBroker` — future

---

## 4. Analysis Engine

Three independent analyzers produce scores that feed into the AI engine.

### 4.1 Technical Analyzer

- **Library:** TA-Lib + pandas
- **Indicators:** RSI, MACD, Bollinger Bands, EMA (20/50/200), VWAP, Support/Resistance, Volume analysis
- **Timeframes:** 15min, 1hr, daily, weekly
- **Data source:** Kite Connect (live) + yfinance (historical/supplementary)
- **Output:** Signal score per stock: `-100` (strong sell) to `+100` (strong buy)

### 4.2 Fundamental Analyzer

- **Data source:** yfinance (P/E, P/B, EPS, market cap, debt ratios, promoter holding, dividend yield)
- **Checks:** Earnings growth trend, debt-to-equity ratio, promoter holding changes, sector comparison
- **Output:** Health score per stock: `0` (poor) to `100` (excellent)

### 4.3 Sentiment Analyzer

- **News sources:** Google News RSS, MoneyControl RSS, Economic Times RSS (all free)
- **Method:** LLM (Gemini) reads recent headlines for stock/sector and scores sentiment
- **Output:** Sentiment score per stock: `-100` (bearish) to `+100` (bullish) + confidence level

### 4.4 Combined Scoring

```
Combined Score = (Technical * 0.40) + (Fundamental * 0.35) + (Sentiment * 0.25)
```

Weights are configurable from the dashboard Settings page.

### 4.5 Scan Schedule

| Scan | Time | Scope |
|------|------|-------|
| Pre-market | 9:00 AM IST | Nifty 50 + watchlist + holdings |
| Market hours | Every 15 min (9:15 AM - 3:30 PM) | Watchlist stocks |
| Post-market | 4:00 PM IST | All holdings — EOD analysis |

---

## 5. AI Engine (LLM Layer)

### 5.1 Provider Architecture

```python
class LLMAdapter(ABC):
    def generate_recommendation(self, context: AnalysisContext) -> Recommendation
    def generate_market_outlook(self, data: MarketData) -> str
    def analyze_sentiment(self, headlines: list[str], stock: str) -> SentimentResult
    def generate_report(self, portfolio: Portfolio, trades: list[Trade]) -> str
```

**Implementations:**
- `GeminiLLM` — primary (free tier: 15 RPM, 1M tokens/day on Gemini Flash). Rate limit handling: requests are queued with exponential backoff; if daily token limit is exhausted, system logs a warning and skips non-critical LLM calls (sentiment analysis) while preserving capacity for trade recommendations.
- `ClaudeLLM` — pluggable (requires Anthropic API key)
- `OpenAILLM` — pluggable (requires OpenAI API key)

### 5.2 Recommendation Output Format

Each recommendation includes:
- **Stock:** name, symbol, exchange
- **Action:** BUY or SELL
- **Quantity:** based on available funds and risk rules
- **Price:** limit price or market
- **Stop Loss:** calculated from volatility and configurable default %
- **Target Price:** based on technical levels
- **Duration:** expected holding period
- **Confidence:** 0-100% based on combined analysis score
- **Reasoning:** human-readable explanation covering technical, fundamental, and sentiment factors

### 5.3 Context Provided to LLM

The LLM receives:
- Combined scores from all three analyzers with raw indicator values
- Current portfolio (holdings, positions, funds)
- Risk rules and thresholds
- Recent trade history (last 30 days)
- Watchlist stocks
- Current market conditions (Nifty/Sensex levels, sector indices)

---

## 6. Trade Engine

### 6.1 Order Flow

```
Recommendation Generated
    |
    v
Risk Manager Validation
    |-- Position size within limits?
    |-- Sufficient funds/margin?
    |-- Sector concentration ok?
    |-- Daily trade count ok?
    |-- Daily loss limit not breached?
    |-- Confidence >= minimum threshold?
    |
    v (all checks pass)
Trading Mode Check
    |
    |-- PAPER MODE --> Simulate order in DB, update virtual P&L
    |
    |-- LIVE MODE --> Tiered Decision
         |
         |-- Trade value <= auto-limit --> Execute via Kite --> Email confirmation
         |
         |-- Trade value > auto-limit --> Email approval request
              |-- User approves --> Execute via Kite --> Email confirmation
              |-- User rejects --> Log & discard
              |-- No response (30 min) --> Expire & notify
```

### 6.2 Risk Management Rules

All rules are configurable from the Settings page.

| Rule | Default Value | Description |
|------|--------------|-------------|
| Max trade value (auto-execute) | Rs.5,000 | Trades below this execute without approval |
| Max trade value (absolute cap) | Rs.1,00,000 | Hard ceiling even with approval |
| Max trades per day | 10 | Prevents over-trading |
| Max sector exposure | 30% of portfolio | Diversification enforcement |
| Max single stock exposure | 15% of portfolio | Concentration risk limit |
| Stop loss mandatory | Yes | Every trade must have a stop loss |
| Default stop loss % | 3% below entry | Applied when not specified |
| Max F&O lots | 2 lots | Derivatives risk limit |
| Approval expiry time | 30 minutes | Pending approvals auto-expire |
| Max daily loss limit | Rs.10,000 | Circuit breaker — halts all trading for the day |
| Trading hours only | Yes (9:15 AM - 3:30 PM) | Orders only during market hours |
| Min recommendation confidence | 70% | Below this, recommendation is logged but not acted on |

### 6.3 Order Types

- **Market Order** — execute at current market price
- **Limit Order** — execute at specified price or better
- **SL (Stop Loss)** — stop loss limit order
- **SL-M (Stop Loss Market)** — stop loss market order

### 6.4 Trading Mode Toggle

Two modes, switchable from the dashboard header:

- **Paper Trading (default)** — orders simulated in DB using real market prices. Virtual funds tracked separately. No real money at risk.
- **Live Trading** — real orders placed via Kite Connect.

**Safety guardrails:**
- Paper to Live switch requires: password/PIN confirmation + warning dialog + valid Kite token
- Live to Paper switch: instant, no confirmation
- Dashboard shows persistent badge: green "PAPER" or red "LIVE"
- All emails include mode in subject: `[PAPER]` or `[LIVE]`
- Paper mode uses real portfolio data for context but simulates orders in a separate DB table
- Paper trading starts with Rs.10,00,000 virtual funds (configurable from Settings)

---

## 7. Notification System

### 7.1 Email (Gmail SMTP) — Active

**Implementation:** Python `smtplib` with Gmail App Password (not regular password). HTML-formatted emails.

### 7.2 Notification Events

| Event | Type | Timing |
|-------|------|--------|
| Token expired / auth needed | Auth reminder | 8:30, 9:00, 9:15 AM IST |
| Trade recommendation (needs approval) | Approval request | Real-time |
| Auto-executed trade | Confirmation | Immediately after execution |
| Approved trade executed | Confirmation | Immediately after execution |
| Trade rejected / expired | Status update | On rejection / expiry |
| EOD portfolio report | Daily summary | 4:00 PM IST |
| Daily loss limit hit | Alert | Immediately |
| Broker disconnected | Warning | On detection |
| Weekly performance summary | Report | Saturday 10:00 AM |

### 7.3 Approval Email Format

```
Subject: [StockBot] [LIVE] Approval Needed: Buy 50 INFY @ Rs.1,450

Body:
--- Trade Recommendation ---
Action:     BUY
Stock:      INFOSYS (INFY) - NSE
Quantity:   50 shares
Price:      Rs.1,450 (Limit Order)
Total:      Rs.72,500
Stop Loss:  Rs.1,407 (3%)
Target:     Rs.1,520 (4.8%)
Duration:   5-7 days

--- Why This Trade? ---
- Technical: Bullish MACD crossover on daily chart, RSI at 55
- Fundamental: P/E 22.3 (sector avg 28.1), strong earnings growth
- Sentiment: Positive - 3 recent analyst upgrades
- Confidence: 82%

--- Your Portfolio Context ---
Available Funds: Rs.2,15,000
Current INFY Holding: 0 shares
Post-trade INFY exposure: 8.2% of portfolio

[APPROVE]    [REJECT]

Expires in 30 minutes
```

Approve/Reject buttons are links to the API with a signed JWT containing trade ID, action, and expiry. Prevents unauthorized approvals.

### 7.4 EOD Report Content

Sent daily at 4:00 PM IST:

1. **Today's Summary** — total P&L (realized + unrealized), trades executed with individual P&L, portfolio value
2. **Holdings Overview** — all holdings with today's movement, open F&O positions with margin
3. **Tomorrow's Market Status** — "Market OPEN tomorrow" or "Market CLOSED — [Holiday Name]". If holiday, shows next trading day. Flags truncated sessions (e.g., Muhurat Trading).
4. **Pending Actions** — unapproved recommendations still valid, stop losses needing attention, F&O nearing expiry
5. **AI Outlook** — brief market outlook for next session based on global cues (US close, Asian futures, overnight news)

Holiday calendar sourced from NSE's published annual holiday list.

### 7.5 Adapter Interface

```python
class NotificationAdapter(ABC):
    def send_alert(self, user, subject, body) -> bool
    def send_approval_request(self, user, trade: TradeRecommendation) -> bool
    def send_confirmation(self, user, order: ExecutedOrder) -> bool
    def send_report(self, user, report: Report) -> bool
```

**Implementations:**
- `EmailNotifier` (Gmail SMTP) — active
- `SMSNotifier` — future (MSG91 / Twilio)
- `WhatsAppNotifier` — future
- `TelegramNotifier` — future

---

## 8. Dashboard (Next.js Frontend)

### 8.1 Pages

**Page 1: Home / Portfolio Dashboard**
- Portfolio summary cards: total value, today's P&L (amount + %), overall P&L
- Holdings table: stock, qty, avg price, current price, P&L, % change
- Positions table (intraday/F&O): real-time updates via WebSocket
- Available funds & margin summary
- Quick Buy/Sell action buttons per row
- Trading mode badge (PAPER/LIVE) in header

**Page 2: Stock Detail**
- Accessible by clicking any stock or via search bar
- Live candlestick chart (Lightweight Charts) with timeframes: 1D, 1W, 1M, 3M, 1Y
- Toggleable technical indicator overlays (RSI, MACD, Bollinger Bands)
- Fundamental snapshot panel (P/E, EPS, market cap, sector comparison)
- Recent news feed with sentiment score
- AI recommendation panel: "What does StockBot think about this stock?"
- Inline Buy/Sell order form

**Page 3: Recommendations**
- Active recommendations with confidence scores
- Filters: action (buy/sell), confidence, sector, status (pending/approved/expired)
- Each card: stock, action, qty, price, stop loss, target, reasoning summary
- Inline Approve/Reject for pending trades
- History tab: past recommendations with actual outcome (P&L)

**Page 4: Orders & Trade History**
- All orders: pending, executed, cancelled, rejected
- Filters: date range, stock, status, mode (paper/live)
- Order detail: entry price, exit price, P&L, brokerage fees

**Page 5: Settings**
- Risk management rules (all 12 configurable values)
- Analysis weights (technical/fundamental/sentiment sliders)
- Notification preferences (which events trigger emails)
- Broker connection status + re-auth button
- Watchlist management (add/remove stocks)
- LLM provider selection (Gemini / Claude / GPT)
- Trading mode toggle (Paper/Live) with safety confirmation

**Page 6: Reports**
- Daily / weekly / monthly P&L line charts
- Win rate and average profit/loss per trade
- Sector-wise performance breakdown (pie/bar chart)
- Best & worst performing stocks table

### 8.2 Frontend Tech

- **Charts:** Lightweight Charts (TradingView open-source) for candlestick and P&L charts
- **Real-time:** WebSocket connection to FastAPI for live price updates
- **Styling:** TailwindCSS with dark mode default, light mode toggle
- **Responsive:** Mobile-friendly layout for all pages
- **State management:** React Query (TanStack Query) for server state, Zustand for client state

---

## 9. Scheduler (Automated Jobs)

**Tech:** APScheduler running within the FastAPI process. Migrate to Celery + Redis when scale requires it.

| Job | Schedule | Description |
|-----|----------|-------------|
| Morning Auth Check | 8:30 AM IST | Validate Kite token, send login email if expired |
| Auth Reminder 1 | 9:00 AM IST | Follow-up if still not authenticated |
| Auth Reminder 2 | 9:15 AM IST | Final reminder — market is open |
| Pre-market Scan | 9:00 AM IST | Full analysis: Nifty 50 + watchlist + holdings |
| Market Hours Scan | Every 15 min (9:15 AM - 3:30 PM) | Scan watchlist, update scores, trigger recommendations |
| Stop Loss Monitor | Every 1 min (market hours) | Check open positions against stop loss, auto-exit if hit |
| Approval Expiry Check | Every 5 min | Expire pending approvals past timeout |
| EOD Report | 4:00 PM IST | Daily P&L, portfolio summary, tomorrow's market status, AI outlook |
| Historical Data Sync | 6:00 PM IST | Pull EOD candle data from yfinance, update DB |
| Weekly Summary | Saturday 10:00 AM | Weekly P&L, win rate, top/bottom trades |

**Market Holiday Awareness:** All market-related jobs check NSE holiday calendar and skip on holidays.

---

## 10. Database Schema (Key Tables)

| Table | Purpose |
|-------|---------|
| `users` | User profile, preferences, API keys (encrypted) |
| `broker_tokens` | Encrypted Kite access tokens with expiry |
| `holdings_snapshot` | Daily snapshot of holdings for historical tracking |
| `watchlist` | User's watchlist stocks |
| `analysis_scores` | Latest technical/fundamental/sentiment scores per stock |
| `recommendations` | AI-generated trade recommendations |
| `trade_approvals` | Pending approval requests with signed tokens |
| `orders` | All orders (paper + live) with status and P&L |
| `paper_portfolio` | Virtual portfolio for paper trading mode |
| `paper_funds` | Virtual funds balance for paper trading |
| `risk_config` | User's risk management rules and thresholds |
| `notifications_log` | Log of all sent notifications |
| `scheduler_log` | Job execution history for debugging |
| `market_holidays` | NSE holiday calendar |
| `stock_metadata` | Cached instrument data from Kite/yfinance |

---

## 11. API Endpoints (Key Routes)

### Auth
- `POST /api/auth/login` — user login (JWT)
- `GET /api/auth/kite/callback` — Kite OAuth callback
- `POST /api/auth/kite/reconnect` — trigger re-authentication

### Portfolio
- `GET /api/portfolio/holdings` — current holdings
- `GET /api/portfolio/positions` — open positions
- `GET /api/portfolio/funds` — available funds and margin
- `GET /api/portfolio/summary` — aggregated portfolio stats

### Stocks
- `GET /api/stocks/search?q=` — search stocks by name/symbol
- `GET /api/stocks/{symbol}` — stock detail (price, fundamentals)
- `GET /api/stocks/{symbol}/chart` — historical candle data
- `GET /api/stocks/{symbol}/analysis` — latest analysis scores
- `GET /api/stocks/{symbol}/news` — recent news + sentiment

### Watchlist
- `GET /api/watchlist` — get watchlist
- `POST /api/watchlist` — add stock to watchlist
- `DELETE /api/watchlist/{symbol}` — remove stock

### Recommendations
- `GET /api/recommendations` — list recommendations (filterable)
- `GET /api/recommendations/{id}` — recommendation detail
- `POST /api/recommendations/{id}/approve` — approve trade (signed token)
- `POST /api/recommendations/{id}/reject` — reject trade

### Orders
- `POST /api/orders` — place manual order (buy/sell)
- `GET /api/orders` — list orders (filterable)
- `GET /api/orders/{id}` — order detail
- `PUT /api/orders/{id}` — modify pending order
- `DELETE /api/orders/{id}` — cancel pending order

### Settings
- `GET /api/settings/risk` — get risk configuration
- `PUT /api/settings/risk` — update risk configuration
- `GET /api/settings/analysis` — get analysis weights
- `PUT /api/settings/analysis` — update analysis weights
- `GET /api/settings/notifications` — notification preferences
- `PUT /api/settings/notifications` — update preferences
- `PUT /api/settings/trading-mode` — toggle paper/live (with PIN)

### Reports
- `GET /api/reports/daily?date=` — daily PnL report
- `GET /api/reports/weekly?week=` — weekly summary
- `GET /api/reports/monthly?month=` — monthly summary
- `GET /api/reports/performance` — overall performance stats

### WebSocket
- `WS /ws/prices` — live price stream for subscribed symbols
- `WS /ws/orders` — real-time order status updates

---

## 12. Security

- **Kite API keys & tokens** — encrypted at rest in PostgreSQL (Fernet/AES-256)
- **Gmail App Password** — stored in environment variables, never in code or DB
- **JWT auth** — short-lived access tokens (15 min) + refresh tokens (7 days)
- **Trade approval links** — signed JWT with trade ID, action, expiry. Single-use.
- **PIN for live mode toggle** — prevents accidental switch to real trading
- **Environment variables** — all secrets via `.env` file, never committed to git
- **CORS** — restricted to frontend origin only
- **Rate limiting** — on all public endpoints

---

## 13. Deployment (Initial — Personal Use)

- **Backend:** Single server (local Mac or VPS) running FastAPI with Uvicorn
- **Frontend:** Next.js running on same server or Vercel (free tier)
- **Database:** PostgreSQL (local or free tier — Supabase/Neon)
- **Redis:** Local instance or free tier (Upstash)
- **Process manager:** Docker Compose to run all services together

### Future Scale
- Containerize each module separately
- Move to cloud (AWS/GCP) with managed PostgreSQL and Redis
- Add Nginx reverse proxy with SSL
- CI/CD pipeline for automated deployments

---

## 14. MVP Feature Summary

### Build Now (Phase 1)
- Zerodha Kite Connect integration (auth, portfolio, orders)
- Technical + Fundamental + Sentiment analysis engine
- AI recommendation engine (Gemini free tier)
- Trade engine with tiered approval and risk management
- Email notifications (Gmail) for all events
- Next.js dashboard (all 6 pages)
- Watchlist management
- Paper trading mode (default)
- Live trading mode (toggle with safety guardrails)
- Scheduled jobs (auth, scans, EOD report, stop loss monitor)
- Configurable risk rules and analysis weights

### Build Later (Phase 2+)
- Telegram / WhatsApp / SMS notifications
- Multi-broker support (Groww, Upstox, Angel One)
- Options strategy builder
- Stock screener with custom filters
- Social sentiment (Twitter/Reddit)
- Portfolio rebalancing suggestions
- Trade journal with notes
- Backtesting engine
- Mobile app (React Native)
- Multi-user auth and subscription tiers
