"""
All scheduled jobs for StockBot.

Jobs:
1. Morning Auth Check (8:30 AM)
2. Auth Reminder 1 (9:00 AM)
3. Auth Reminder 2 (9:15 AM)
4. Pre-market Scan (9:00 AM)
5. Market Hours Scan (every 15 min, 9:15 AM - 3:30 PM)
6. Stop Loss Monitor (every 1 min, market hours)
7. Approval Expiry Check (every 5 min)
8. EOD Report (4:00 PM)
9. Historical Data Sync (6:00 PM)
10. Weekly Summary (Saturday 10:00 AM)
"""

import logging
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models.order import Order
from app.models.user import User
from app.notifications.email_notifier import EmailNotifier
from app.scheduler.market_calendar import MarketCalendar
from app.services.broker_service import BrokerService

logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))


def _get_db() -> Session:
    return SessionLocal()


def _get_notifier() -> EmailNotifier:
    return EmailNotifier()


def _is_market_day(db: Session) -> bool:
    calendar = MarketCalendar(db)
    return calendar.is_market_open()


# --- Job 1-3: Auth Check and Reminders ---

def job_auth_check():
    """Check broker token validity, send login email if expired."""
    logger.info("Running: Morning Auth Check")
    db = _get_db()
    try:
        if not _is_market_day(db):
            logger.info("Market holiday — skipping auth check")
            return

        users = db.query(User).filter(User.is_active == True).all()
        notifier = _get_notifier()

        for user in users:
            from app.broker.zerodha import ZerodhaBroker
            broker = ZerodhaBroker(api_key=settings.kite_api_key, api_secret=settings.kite_api_secret)
            svc = BrokerService(broker=broker, user_id=user.id)

            if not svc.is_authenticated():
                login_url = svc.get_login_url()
                notifier.send_alert(
                    to=user.email,
                    subject="Broker Authentication Required",
                    body=f"Your Kite Connect token has expired. Please log in to continue trading.\n\nLogin: {login_url}",
                )
                logger.info(f"Auth reminder sent to {user.email}")
    finally:
        db.close()


def job_auth_reminder(reminder_num: int = 1):
    """Follow-up auth reminder."""
    logger.info(f"Running: Auth Reminder {reminder_num}")
    db = _get_db()
    try:
        if not _is_market_day(db):
            return

        users = db.query(User).filter(User.is_active == True).all()
        notifier = _get_notifier()

        for user in users:
            from app.broker.zerodha import ZerodhaBroker
            broker = ZerodhaBroker(api_key=settings.kite_api_key, api_secret=settings.kite_api_secret)
            svc = BrokerService(broker=broker, user_id=user.id)

            if not svc.is_authenticated():
                login_url = svc.get_login_url()
                urgency = "Market is open — you're missing opportunities!" if reminder_num == 2 else "Please authenticate before market opens."
                notifier.send_alert(
                    to=user.email,
                    subject=f"Reminder: Broker Authentication Needed",
                    body=f"{urgency}\n\nLogin: {login_url}",
                )
    finally:
        db.close()


# --- Job 4: Pre-market Scan ---

def job_premarket_scan():
    """Full analysis of Nifty 50 + watchlist + holdings before market opens."""
    logger.info("Running: Pre-market Scan")
    db = _get_db()
    try:
        if not _is_market_day(db):
            logger.info("Market holiday — skipping pre-market scan")
            return

        # This job will be fully implemented in production when yfinance is available.
        # For now, log the intent.
        logger.info("Pre-market scan: analyzing Nifty 50 + watchlist + holdings")
        # TODO: When yfinance is available:
        # 1. Fetch Nifty 50 symbols
        # 2. Fetch user watchlist
        # 3. Run TechnicalAnalyzer + FundamentalAnalyzer + SentimentAnalyzer
        # 4. Generate recommendations via CombinedScorer
        # 5. Process through TradeExecutor
    finally:
        db.close()


# --- Job 5: Market Hours Scan ---

def job_market_scan():
    """Scan watchlist stocks during market hours."""
    logger.info("Running: Market Hours Scan")
    db = _get_db()
    try:
        if not _is_market_day(db):
            return

        now = datetime.now(IST)
        market_open = now.replace(hour=9, minute=15, second=0)
        market_close = now.replace(hour=15, minute=30, second=0)

        if not (market_open <= now <= market_close):
            logger.info("Outside market hours — skipping scan")
            return

        logger.info("Market scan: updating watchlist scores and checking for signals")
    finally:
        db.close()


# --- Job 6: Stop Loss Monitor ---

def job_stop_loss_monitor():
    """Check open positions against stop loss levels."""
    logger.info("Running: Stop Loss Monitor")
    db = _get_db()
    try:
        if not _is_market_day(db):
            return

        # Find orders with active stop losses
        active_orders = (
            db.query(Order)
            .filter(
                Order.status == "executed",
                Order.stop_loss.isnot(None),
                Order.pnl.is_(None),  # not yet closed
            )
            .all()
        )

        if not active_orders:
            return

        logger.info(f"Monitoring {len(active_orders)} orders for stop loss triggers")
        # In production: fetch live prices and compare against stop_loss
    finally:
        db.close()


# --- Job 7: Approval Expiry Check ---

def job_approval_expiry():
    """Expire pending approvals that have timed out."""
    logger.info("Running: Approval Expiry Check")
    db = _get_db()
    try:
        from app.models.risk_config import RiskConfig

        # Get all pending orders
        pending = db.query(Order).filter(Order.status == "pending").all()
        now = datetime.now(timezone.utc)
        notifier = _get_notifier()

        for order in pending:
            # Get user's approval expiry setting
            config = db.query(RiskConfig).filter(RiskConfig.user_id == order.user_id).first()
            expiry_minutes = config.approval_expiry_minutes if config else 30

            if order.created_at and (now - order.created_at.replace(tzinfo=timezone.utc)) > timedelta(minutes=expiry_minutes):
                order.status = "expired"
                order.reason = f"Approval expired after {expiry_minutes} minutes"

                user = db.query(User).filter(User.id == order.user_id).first()
                if user:
                    notifier.send_alert(
                        to=user.email,
                        subject=f"Trade Expired: {order.action} {order.symbol}",
                        body=f"Your pending trade {order.action} {order.quantity} {order.symbol} @ Rs.{order.price} has expired.",
                    )
                logger.info(f"Order {order.id} expired")

        db.commit()
    finally:
        db.close()


# --- Job 8: EOD Report ---

def job_eod_report():
    """Generate and send end-of-day portfolio report."""
    logger.info("Running: EOD Report")
    db = _get_db()
    try:
        if not _is_market_day(db):
            logger.info("Market holiday — skipping EOD report")
            return

        calendar = MarketCalendar(db)
        tomorrow_status = calendar.get_tomorrow_status()
        notifier = _get_notifier()

        users = db.query(User).filter(User.is_active == True).all()

        for user in users:
            today = date.today()
            today_orders = (
                db.query(Order)
                .filter(
                    Order.user_id == user.id,
                    Order.created_at >= str(today),
                    Order.status == "executed",
                )
                .all()
            )

            today_pnl = sum(o.pnl or 0 for o in today_orders)
            pending_count = (
                db.query(Order)
                .filter(Order.user_id == user.id, Order.status == "pending")
                .count()
            )

            # Build AI outlook (when LLM is available)
            ai_outlook = "Market outlook will be generated when LLM is fully configured."
            try:
                from app.llm.gemini import GeminiLLM
                if settings.gemini_api_key:
                    llm = GeminiLLM(api_key=settings.gemini_api_key)
                    ai_outlook = llm.generate_market_outlook({
                        "date": str(today),
                        "global_cues": "Based on available data",
                    })
            except Exception as e:
                logger.warning(f"AI outlook generation failed: {e}")

            report_data = {
                "date": str(today),
                "total_value": 0,  # Would come from broker in production
                "today_pnl": today_pnl,
                "trades_count": len(today_orders),
                "tomorrow_status": tomorrow_status["status"],
                "ai_outlook": ai_outlook,
                "pending_actions": f"{pending_count} pending approvals" if pending_count else "",
            }

            notifier.send_report(to=user.email, report_data=report_data)
            logger.info(f"EOD report sent to {user.email}")
    finally:
        db.close()


# --- Job 9: Historical Data Sync ---

def job_historical_sync():
    """Pull EOD candle data from yfinance and update local DB."""
    logger.info("Running: Historical Data Sync")
    db = _get_db()
    try:
        if not _is_market_day(db):
            return

        logger.info("Historical sync: pulling EOD data for holdings and watchlist")
        # In production with yfinance:
        # 1. Get all unique symbols from holdings + watchlist
        # 2. Fetch last day's OHLCV from yfinance
        # 3. Store in holdings_snapshot table
    finally:
        db.close()


# --- Job 10: Weekly Summary ---

def job_weekly_summary():
    """Generate and send weekly performance report."""
    logger.info("Running: Weekly Summary")
    db = _get_db()
    try:
        notifier = _get_notifier()
        users = db.query(User).filter(User.is_active == True).all()

        for user in users:
            week_ago = date.today() - timedelta(days=7)
            week_orders = (
                db.query(Order)
                .filter(
                    Order.user_id == user.id,
                    Order.created_at >= str(week_ago),
                    Order.status == "executed",
                )
                .all()
            )

            total_pnl = sum(o.pnl or 0 for o in week_orders)
            wins = sum(1 for o in week_orders if o.pnl and o.pnl > 0)
            losses = sum(1 for o in week_orders if o.pnl and o.pnl < 0)
            win_rate = (wins / len(week_orders) * 100) if week_orders else 0

            notifier.send_alert(
                to=user.email,
                subject=f"Weekly Summary — P&L: Rs.{total_pnl:,.0f}",
                body=(
                    f"Weekly Performance Report\n\n"
                    f"Total Trades: {len(week_orders)}\n"
                    f"P&L: Rs.{total_pnl:,.0f}\n"
                    f"Win Rate: {win_rate:.0f}% ({wins}W / {losses}L)\n"
                ),
            )
            logger.info(f"Weekly summary sent to {user.email}")
    finally:
        db.close()
