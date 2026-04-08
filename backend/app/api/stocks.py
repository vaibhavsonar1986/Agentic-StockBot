import logging

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_broker_service, get_current_user
from app.analysis.fundamental import FundamentalAnalyzer
from app.analysis.scorer import CombinedScorer
from app.analysis.sentiment import SentimentAnalyzer
from app.analysis.technical import TechnicalAnalyzer
from app.config import settings
from app.llm.gemini import GeminiLLM
from app.models.user import User
from app.schemas.stock import AnalysisScores, StockDetail
from app.services.broker_service import BrokerService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/stocks", tags=["stocks"])


def _get_llm():
    if settings.gemini_api_key:
        return GeminiLLM(api_key=settings.gemini_api_key)
    raise HTTPException(status_code=503, detail="No LLM configured")


@router.get("/search")
def search_stocks(
    q: str = Query(..., min_length=1),
    broker_svc: BrokerService = Depends(get_broker_service),
):
    """Search stocks by name or symbol using broker's live quote."""
    symbols = [f"NSE:{q.upper()}"]
    try:
        quotes = broker_svc.broker.get_live_quote(symbols)
        results = []
        for key, quote in quotes.items():
            results.append({
                "symbol": q.upper(),
                "exchange": "NSE",
                "last_price": quote.last_price,
            })
        return results
    except Exception:
        return [{"symbol": q.upper(), "exchange": "NSE", "last_price": 0}]


@router.get("/{symbol}", response_model=StockDetail)
def get_stock_detail(
    symbol: str,
    user: User = Depends(get_current_user),
):
    """Get stock detail with fundamental data from yfinance."""
    try:
        import yfinance as yf
        ticker = yf.Ticker(f"{symbol}.NS")
        info = ticker.info
        current = info.get("currentPrice", info.get("regularMarketPrice", 0))
        previous = info.get("previousClose", current)
        change = current - previous
        change_pct = (change / previous * 100) if previous else 0

        return StockDetail(
            symbol=symbol,
            exchange="NSE",
            name=info.get("longName", symbol),
            current_price=current,
            change=round(change, 2),
            change_pct=round(change_pct, 2),
            volume=info.get("volume", 0),
            market_cap=info.get("marketCap"),
            pe_ratio=info.get("trailingPE"),
            sector=info.get("sector"),
        )
    except ImportError:
        raise HTTPException(status_code=503, detail="yfinance not installed")
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Stock not found: {e}")


@router.get("/{symbol}/chart")
def get_stock_chart(
    symbol: str,
    period: str = Query("1mo", pattern="^(1d|5d|1mo|3mo|6mo|1y|5y)$"),
    interval: str = Query("1d", pattern="^(1m|5m|15m|1h|1d|1wk)$"),
    user: User = Depends(get_current_user),
):
    """Get historical OHLCV candle data."""
    try:
        import yfinance as yf
        ticker = yf.Ticker(f"{symbol}.NS")
        hist = ticker.history(period=period, interval=interval)

        candles = []
        for idx, row in hist.iterrows():
            candles.append({
                "timestamp": str(idx),
                "open": round(row["Open"], 2),
                "high": round(row["High"], 2),
                "low": round(row["Low"], 2),
                "close": round(row["Close"], 2),
                "volume": int(row["Volume"]),
            })
        return candles
    except ImportError:
        raise HTTPException(status_code=503, detail="yfinance not installed")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chart data error: {e}")


@router.get("/{symbol}/analysis", response_model=AnalysisScores)
def get_stock_analysis(
    symbol: str,
    user: User = Depends(get_current_user),
):
    """Run full analysis (technical + fundamental + sentiment) for a stock."""
    try:
        # Technical analysis
        tech_analyzer = TechnicalAnalyzer()
        try:
            import yfinance as yf
            ticker = yf.Ticker(f"{symbol}.NS")
            hist = ticker.history(period="3mo", interval="1d")
            df = hist.rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"})
            tech_result = tech_analyzer.analyze(df)
        except ImportError:
            tech_result = {"score": 0.0, "details": "yfinance not installed"}

        # Fundamental analysis
        fund_analyzer = FundamentalAnalyzer()
        try:
            fund_result = fund_analyzer.analyze(f"{symbol}.NS")
        except ImportError:
            fund_result = {"score": 50.0, "details": "yfinance not installed"}

        # Sentiment analysis
        try:
            llm = _get_llm()
            sent_analyzer = SentimentAnalyzer(llm=llm)
            sent_result = sent_analyzer.analyze(symbol)
        except Exception:
            sent_result = {"score": 0.0, "confidence": 0.0, "details": "LLM unavailable"}

        # Combined score
        scorer = CombinedScorer(llm=_get_llm() if settings.gemini_api_key else None)
        combined = scorer.compute_combined_score(
            tech_result["score"], fund_result["score"], sent_result["score"]
        )

        return AnalysisScores(
            technical_score=tech_result["score"],
            fundamental_score=fund_result["score"],
            sentiment_score=sent_result["score"],
            combined_score=combined,
            technical_details=tech_result["details"],
            fundamental_details=fund_result["details"],
            sentiment_details=sent_result.get("details", ""),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {e}")


@router.get("/{symbol}/news")
def get_stock_news(
    symbol: str,
    user: User = Depends(get_current_user),
):
    """Get recent news and sentiment for a stock."""
    try:
        llm = _get_llm()
        sent_analyzer = SentimentAnalyzer(llm=llm)
        result = sent_analyzer.analyze(symbol)
        return {
            "symbol": symbol,
            "sentiment_score": result["score"],
            "confidence": result.get("confidence", 0),
            "summary": result.get("details", ""),
            "headlines": result.get("headlines", []),
        }
    except Exception as e:
        return {
            "symbol": symbol,
            "sentiment_score": 0,
            "confidence": 0,
            "summary": f"News unavailable: {e}",
            "headlines": [],
        }
