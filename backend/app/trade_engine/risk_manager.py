import logging
from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.risk_config import RiskConfig

logger = logging.getLogger(__name__)


@dataclass
class RiskCheckResult:
    passed: bool
    reason: str = ""


class RiskManager:
    """Validates trades against configurable risk rules."""

    def __init__(self, config: RiskConfig):
        self.config = config

    def check_all(
        self,
        symbol: str,
        exchange: str,
        action: str,
        quantity: int,
        price: float,
        confidence: float,
        db: Session,
        user_id: int,
        available_funds: float,
        portfolio_value: float,
        sector: str | None = None,
        is_fno: bool = False,
    ) -> RiskCheckResult:
        """Run all risk checks. Returns first failure or success."""
        checks = [
            self._check_trade_value(quantity, price),
            self._check_funds(quantity, price, available_funds),
            self._check_daily_trade_count(db, user_id),
            self._check_single_stock_exposure(quantity, price, portfolio_value),
            self._check_daily_loss_limit(db, user_id),
            self._check_confidence(confidence),
            self._check_trading_hours(),
        ]
        if is_fno:
            checks.append(self._check_fno_lots(quantity))

        for check in checks:
            if not check.passed:
                return check

        return RiskCheckResult(passed=True)

    def get_approval_tier(self, trade_value: float) -> str:
        """Determine if trade needs approval. Returns 'auto', 'approve', or 'reject'."""
        if trade_value <= self.config.max_trade_value_auto:
            return "auto"
        elif trade_value <= self.config.max_trade_value_absolute:
            return "approve"
        else:
            return "reject"

    def calculate_stop_loss(self, price: float, action: str) -> float:
        """Calculate default stop loss price."""
        pct = self.config.default_stop_loss_pct / 100
        if action == "BUY":
            return round(price * (1 - pct), 2)
        else:
            return round(price * (1 + pct), 2)

    def _check_trade_value(self, quantity: int, price: float) -> RiskCheckResult:
        trade_value = quantity * price
        if trade_value > self.config.max_trade_value_absolute:
            return RiskCheckResult(
                passed=False,
                reason=f"Trade value Rs.{trade_value:,.0f} exceeds absolute cap Rs.{self.config.max_trade_value_absolute:,.0f}",
            )
        return RiskCheckResult(passed=True)

    def _check_funds(self, quantity: int, price: float, available_funds: float) -> RiskCheckResult:
        trade_value = quantity * price
        if trade_value > available_funds:
            return RiskCheckResult(
                passed=False,
                reason=f"Insufficient funds: need Rs.{trade_value:,.0f}, have Rs.{available_funds:,.0f}",
            )
        return RiskCheckResult(passed=True)

    def _check_daily_trade_count(self, db: Session, user_id: int) -> RiskCheckResult:
        today = date.today()
        count = (
            db.query(Order)
            .filter(
                Order.user_id == user_id,
                Order.created_at >= str(today),
                Order.status.in_(["executed", "placed", "approved"]),
            )
            .count()
        )
        if count >= self.config.max_trades_per_day:
            return RiskCheckResult(
                passed=False,
                reason=f"Daily trade limit reached ({self.config.max_trades_per_day})",
            )
        return RiskCheckResult(passed=True)

    def _check_single_stock_exposure(
        self, quantity: int, price: float, portfolio_value: float
    ) -> RiskCheckResult:
        if portfolio_value <= 0:
            return RiskCheckResult(passed=True)

        exposure_pct = (quantity * price) / portfolio_value * 100
        if exposure_pct > self.config.max_single_stock_exposure_pct:
            return RiskCheckResult(
                passed=False,
                reason=f"Stock exposure {exposure_pct:.1f}% exceeds limit {self.config.max_single_stock_exposure_pct}%",
            )
        return RiskCheckResult(passed=True)

    def _check_daily_loss_limit(self, db: Session, user_id: int) -> RiskCheckResult:
        today = date.today()
        orders = (
            db.query(Order)
            .filter(
                Order.user_id == user_id,
                Order.created_at >= str(today),
                Order.status == "executed",
                Order.pnl.isnot(None),
            )
            .all()
        )
        total_loss = sum(o.pnl for o in orders if o.pnl and o.pnl < 0)
        if abs(total_loss) >= self.config.max_daily_loss:
            return RiskCheckResult(
                passed=False,
                reason=f"Daily loss limit Rs.{self.config.max_daily_loss:,.0f} breached (loss: Rs.{abs(total_loss):,.0f})",
            )
        return RiskCheckResult(passed=True)

    def _check_confidence(self, confidence: float) -> RiskCheckResult:
        if confidence < self.config.min_recommendation_confidence:
            return RiskCheckResult(
                passed=False,
                reason=f"Confidence {confidence}% below minimum {self.config.min_recommendation_confidence}%",
            )
        return RiskCheckResult(passed=True)

    def _check_trading_hours(self) -> RiskCheckResult:
        if not self.config.trading_hours_only:
            return RiskCheckResult(passed=True)

        from datetime import datetime, timezone, timedelta

        ist = timezone(timedelta(hours=5, minutes=30))
        now = datetime.now(ist)
        market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
        market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)

        if now.weekday() >= 5:
            return RiskCheckResult(passed=False, reason="Market closed (weekend)")

        if not (market_open <= now <= market_close):
            return RiskCheckResult(passed=False, reason="Outside trading hours (9:15 AM - 3:30 PM IST)")

        return RiskCheckResult(passed=True)

    def _check_fno_lots(self, quantity: int) -> RiskCheckResult:
        # Simplified: assume 1 lot = quantity (real implementation would check lot size per instrument)
        if quantity > self.config.max_fno_lots:
            return RiskCheckResult(
                passed=False,
                reason=f"F&O lots {quantity} exceed limit {self.config.max_fno_lots}",
            )
        return RiskCheckResult(passed=True)
