import json
import logging

from app.llm.base import LLMAdapter
from app.llm.types import Recommendation, SentimentResult

logger = logging.getLogger(__name__)


class GeminiLLM(LLMAdapter):
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)

    def analyze_sentiment(self, headlines: list[str], stock: str) -> SentimentResult:
        prompt = f"""Analyze the sentiment of these news headlines about {stock}.

Headlines:
{chr(10).join(f'- {h}' for h in headlines)}

Respond ONLY with valid JSON (no markdown, no code blocks):
{{"score": <float -100 to 100>, "confidence": <float 0 to 100>, "summary": "<one sentence>"}}

Score: -100 = extremely bearish, 0 = neutral, 100 = extremely bullish.
"""
        try:
            response = self.model.generate_content(prompt)
            data = json.loads(response.text.strip())
            return SentimentResult(
                score=float(data["score"]),
                confidence=float(data["confidence"]),
                summary=data["summary"],
            )
        except Exception as e:
            logger.error(f"Gemini sentiment analysis failed: {e}")
            return SentimentResult(score=0.0, confidence=0.0, summary="Analysis unavailable")

    def generate_recommendation(self, context: dict) -> Recommendation:
        prompt = f"""You are a stock trading advisor. Based on the analysis below, generate a trade recommendation.

Stock: {context['symbol']} ({context['exchange']})
Current Price: Rs.{context['current_price']}
Available Funds: Rs.{context['available_funds']}

Technical Score: {context['technical_score']}/100 (40% weight)
Fundamental Score: {context['fundamental_score']}/100 (35% weight)
Sentiment Score: {context['sentiment_score']}/100 (25% weight)
Combined Score: {context['combined_score']}/100

Technical Details: {context.get('technical_details', 'N/A')}
Fundamental Details: {context.get('fundamental_details', 'N/A')}
Sentiment Details: {context.get('sentiment_details', 'N/A')}

Risk Rules:
- Max trade value: Rs.{context.get('max_trade_value', 100000)}
- Default stop loss: {context.get('default_stop_loss_pct', 3)}%
- Max single stock exposure: {context.get('max_stock_exposure_pct', 15)}%

Respond ONLY with valid JSON (no markdown, no code blocks):
{{
  "action": "BUY" or "SELL",
  "quantity": <int>,
  "price": <float>,
  "stop_loss": <float>,
  "target_price": <float>,
  "duration": "<string, e.g. 5-7 days>",
  "confidence": <float 0-100>,
  "reasoning": "<2-3 sentences explaining why>"
}}
"""
        try:
            response = self.model.generate_content(prompt)
            data = json.loads(response.text.strip())
            return Recommendation(
                symbol=context["symbol"],
                exchange=context["exchange"],
                action=data["action"],
                quantity=int(data["quantity"]),
                price=float(data["price"]),
                stop_loss=float(data["stop_loss"]),
                target_price=float(data["target_price"]),
                duration=data["duration"],
                confidence=float(data["confidence"]),
                reasoning=data["reasoning"],
                technical_score=context["technical_score"],
                fundamental_score=context["fundamental_score"],
                sentiment_score=context["sentiment_score"],
            )
        except Exception as e:
            logger.error(f"Gemini recommendation failed: {e}")
            return Recommendation(
                symbol=context["symbol"],
                exchange=context["exchange"],
                action="HOLD",
                quantity=0,
                price=context["current_price"],
                stop_loss=0,
                target_price=0,
                duration="N/A",
                confidence=0,
                reasoning=f"Recommendation unavailable: {e}",
            )

    def generate_market_outlook(self, data: dict) -> str:
        prompt = f"""Generate a brief market outlook for the next trading session.

Market Data:
- Nifty 50: {data.get('nifty_level', 'N/A')}
- Sensex: {data.get('sensex_level', 'N/A')}
- Top gainers: {data.get('top_gainers', 'N/A')}
- Top losers: {data.get('top_losers', 'N/A')}
- Global cues: {data.get('global_cues', 'N/A')}

Write 3-4 sentences about what to expect tomorrow. Be concise.
"""
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini market outlook failed: {e}")
            return "Market outlook unavailable."

    def generate_report(self, portfolio: dict, trades: list[dict]) -> str:
        prompt = f"""Generate a daily portfolio report.

Portfolio Value: Rs.{portfolio.get('total_value', 0)}
Today's P&L: Rs.{portfolio.get('today_pnl', 0)}
Total Holdings: {portfolio.get('holdings_count', 0)}

Today's Trades:
{json.dumps(trades, indent=2) if trades else 'No trades today.'}

Write a brief summary (5-6 sentences) covering today's performance, notable trades, and any concerns.
"""
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini report generation failed: {e}")
            return "Report generation unavailable."
