# Plan 2: Analysis Engine + AI

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the three analyzers (technical, fundamental, sentiment), the pluggable LLM adapter (Gemini primary), the recommendation engine, and the stocks API endpoints.

**Architecture:** Three independent analyzer modules produce scores that feed into an AI engine (Gemini LLM). The AI engine generates human-readable recommendations. Stocks API endpoints expose analysis data and search functionality.

**Tech Stack:** Python, pandas, ta (technical analysis library), yfinance, feedparser (RSS), google-generativeai (Gemini), FastAPI

---

## File Structure

```
backend/app/
├── analysis/
│   ├── __init__.py
│   ├── technical.py        # Technical analyzer (RSI, MACD, EMA, etc.)
│   ├── fundamental.py      # Fundamental analyzer (P/E, EPS, etc.)
│   ├── sentiment.py        # Sentiment analyzer (news RSS + LLM)
│   └── scorer.py           # Combined scoring engine
├── llm/
│   ├── __init__.py
│   ├── base.py             # LLMAdapter ABC
│   ├── gemini.py           # Gemini implementation
│   └── types.py            # Recommendation, SentimentResult types
├── api/
│   └── stocks.py           # /api/stocks/* routes
├── schemas/
│   └── stock.py            # Stock search/detail/analysis schemas
backend/tests/
├── test_technical.py
├── test_fundamental.py
├── test_sentiment.py
├── test_scorer.py
├── test_llm.py
├── test_api_stocks.py
```

---

## Task 1: Add Dependencies

**Files:**
- Modify: `backend/pyproject.toml`

- [ ] **Step 1: Add analysis dependencies to pyproject.toml**

Add to the `dependencies` list:
```
"pandas>=2.0.0",
"ta>=0.11.0",
"yfinance>=0.2.0",
"feedparser>=6.0.0",
"google-generativeai>=0.8.0",
```

- [ ] **Step 2: Install**

```bash
cd backend && source .venv/bin/activate && pip install -e ".[dev]"
```

- [ ] **Step 3: Commit**

```bash
git add backend/pyproject.toml
git commit -m "feat: add analysis dependencies — pandas, ta, yfinance, feedparser, gemini"
```

---

## Task 2: LLM Types and Base Adapter

**Files:**
- Create: `backend/app/llm/types.py`
- Create: `backend/app/llm/base.py`
- Create: `backend/app/llm/__init__.py`
- Test: `backend/tests/test_llm.py`

- [ ] **Step 1: Create LLM types**

```python
# backend/app/llm/types.py
from dataclasses import dataclass, field


@dataclass
class SentimentResult:
    score: float        # -100 to +100
    confidence: float   # 0 to 100
    summary: str


@dataclass
class Recommendation:
    symbol: str
    exchange: str
    action: str         # "BUY" or "SELL"
    quantity: int
    price: float
    stop_loss: float
    target_price: float
    duration: str       # e.g. "5-7 days"
    confidence: float   # 0-100
    reasoning: str
    technical_score: float = 0.0
    fundamental_score: float = 0.0
    sentiment_score: float = 0.0
```

- [ ] **Step 2: Create LLMAdapter ABC**

```python
# backend/app/llm/base.py
from abc import ABC, abstractmethod
from app.llm.types import Recommendation, SentimentResult


class LLMAdapter(ABC):
    @abstractmethod
    def analyze_sentiment(self, headlines: list[str], stock: str) -> SentimentResult:
        ...

    @abstractmethod
    def generate_recommendation(self, context: dict) -> Recommendation:
        ...

    @abstractmethod
    def generate_market_outlook(self, data: dict) -> str:
        ...

    @abstractmethod
    def generate_report(self, portfolio: dict, trades: list[dict]) -> str:
        ...
```

- [ ] **Step 3: Write tests and verify**

- [ ] **Step 4: Commit**

---

## Task 3: Gemini LLM Implementation

**Files:**
- Create: `backend/app/llm/gemini.py`
- Test: `backend/tests/test_llm.py`

Implement GeminiLLM using google-generativeai SDK. Use structured prompts for sentiment analysis and recommendation generation. Mock the API in tests.

---

## Task 4: Technical Analyzer

**Files:**
- Create: `backend/app/analysis/__init__.py`
- Create: `backend/app/analysis/technical.py`
- Test: `backend/tests/test_technical.py`

Implement TechnicalAnalyzer class that computes: RSI, MACD, Bollinger Bands, EMA (20/50/200), VWAP, volume analysis. Takes OHLCV DataFrame, returns signal score (-100 to +100).

---

## Task 5: Fundamental Analyzer

**Files:**
- Create: `backend/app/analysis/fundamental.py`
- Test: `backend/tests/test_fundamental.py`

Implement FundamentalAnalyzer using yfinance to fetch P/E, P/B, EPS, market cap, debt ratios. Returns health score (0-100).

---

## Task 6: Sentiment Analyzer

**Files:**
- Create: `backend/app/analysis/sentiment.py`
- Test: `backend/tests/test_sentiment.py`

Fetch news from Google News RSS, MoneyControl RSS, Economic Times RSS using feedparser. Feed headlines to LLM for sentiment scoring. Returns score (-100 to +100) + confidence.

---

## Task 7: Combined Scorer

**Files:**
- Create: `backend/app/analysis/scorer.py`
- Test: `backend/tests/test_scorer.py`

Combines technical (40%), fundamental (35%), sentiment (25%) scores. Weights configurable. Calls LLM to generate human-readable Recommendation.

---

## Task 8: Stock Schemas and API

**Files:**
- Create: `backend/app/schemas/stock.py`
- Create: `backend/app/api/stocks.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_api_stocks.py`

Endpoints: search, detail, chart (historical candles), analysis scores, news+sentiment.

---

## Task 9: Integration Test and Commit

Run full test suite, verify all endpoints, commit.
