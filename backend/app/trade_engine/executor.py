import logging

from sqlalchemy.orm import Session

from app.broker.base import BrokerAdapter
from app.broker.types import OrderRequest
from app.llm.types import Recommendation
from app.models.order import Order
from app.models.risk_config import RiskConfig
from app.models.user import User
from app.trade_engine.risk_manager import RiskManager

logger = logging.getLogger(__name__)


class TradeExecutor:
    """Executes trades based on recommendations, applying risk checks and tiered approval."""

    def __init__(self, db: Session, user: User, broker: BrokerAdapter | None = None):
        self.db = db
        self.user = user
        self.broker = broker

    def process_recommendation(
        self,
        rec: Recommendation,
        available_funds: float,
        portfolio_value: float,
    ) -> Order:
        """
        Process a recommendation through risk checks and execution/approval flow.

        Returns the created Order (with appropriate status).
        """
        config = self._get_risk_config()
        risk_mgr = RiskManager(config)

        # Apply mandatory stop loss if not set
        stop_loss = rec.stop_loss
        if config.stop_loss_mandatory and (not stop_loss or stop_loss <= 0):
            stop_loss = risk_mgr.calculate_stop_loss(rec.price, rec.action)

        # Run risk checks (skip trading hours check for paper mode)
        if self.user.trading_mode == "paper":
            # For paper mode, skip trading hours check
            risk_result = self._paper_risk_check(
                risk_mgr, rec, available_funds, portfolio_value
            )
        else:
            risk_result = risk_mgr.check_all(
                symbol=rec.symbol,
                exchange=rec.exchange,
                action=rec.action,
                quantity=rec.quantity,
                price=rec.price,
                confidence=rec.confidence,
                db=self.db,
                user_id=self.user.id,
                available_funds=available_funds,
                portfolio_value=portfolio_value,
            )

        # Create order record
        order = Order(
            user_id=self.user.id,
            symbol=rec.symbol,
            exchange=rec.exchange,
            action=rec.action,
            order_type="LIMIT",
            quantity=rec.quantity,
            price=rec.price,
            stop_loss=stop_loss,
            target_price=rec.target_price,
            mode=self.user.trading_mode,
            reason=rec.reasoning,
        )

        if not risk_result.passed:
            order.status = "rejected"
            order.reason = f"Risk check failed: {risk_result.reason}"
            self.db.add(order)
            self.db.commit()
            self.db.refresh(order)
            logger.info(f"Order rejected: {risk_result.reason}")
            return order

        trade_value = rec.quantity * rec.price
        tier = risk_mgr.get_approval_tier(trade_value)

        if self.user.trading_mode == "paper":
            order.status = "executed"
            order.executed_price = rec.price
        elif tier == "auto":
            order = self._execute_live(order)
        elif tier == "approve":
            order.status = "pending"
        else:
            order.status = "rejected"
            order.reason = f"Trade value Rs.{trade_value:,.0f} exceeds absolute cap"

        self.db.add(order)
        self.db.commit()
        self.db.refresh(order)
        return order

    def approve_order(self, order_id: int) -> Order:
        """Approve a pending order and execute it."""
        order = (
            self.db.query(Order)
            .filter(Order.id == order_id, Order.user_id == self.user.id)
            .first()
        )
        if not order:
            raise ValueError("Order not found")
        if order.status != "pending":
            raise ValueError(f"Order is not pending (status: {order.status})")

        if order.mode == "paper":
            order.status = "executed"
            order.executed_price = order.price
        else:
            order = self._execute_live(order)

        self.db.commit()
        self.db.refresh(order)
        return order

    def reject_order(self, order_id: int) -> Order:
        """Reject a pending order."""
        order = (
            self.db.query(Order)
            .filter(Order.id == order_id, Order.user_id == self.user.id)
            .first()
        )
        if not order:
            raise ValueError("Order not found")
        if order.status != "pending":
            raise ValueError(f"Order is not pending (status: {order.status})")

        order.status = "rejected"
        order.reason = "Rejected by user"
        self.db.commit()
        self.db.refresh(order)
        return order

    def _execute_live(self, order: Order) -> Order:
        """Place order via broker."""
        if not self.broker:
            order.status = "rejected"
            order.reason = "Broker not connected"
            return order

        try:
            broker_order = OrderRequest(
                symbol=order.symbol,
                exchange=order.exchange,
                action=order.action,
                order_type=order.order_type,
                quantity=order.quantity,
                price=order.price,
            )
            response = self.broker.place_order(broker_order)
            order.broker_order_id = response.order_id
            order.status = "placed"
        except Exception as e:
            order.status = "rejected"
            order.reason = f"Broker error: {e}"
            logger.error(f"Broker order failed: {e}")

        return order

    def _get_risk_config(self) -> RiskConfig:
        """Get or create user's risk config with defaults."""
        config = (
            self.db.query(RiskConfig)
            .filter(RiskConfig.user_id == self.user.id)
            .first()
        )
        if not config:
            config = RiskConfig(user_id=self.user.id)
            self.db.add(config)
            self.db.commit()
            self.db.refresh(config)
        return config

    def _paper_risk_check(self, risk_mgr, rec, available_funds, portfolio_value):
        """Risk checks for paper mode (skips trading hours)."""
        from app.trade_engine.risk_manager import RiskCheckResult

        checks = [
            risk_mgr._check_trade_value(rec.quantity, rec.price),
            risk_mgr._check_funds(rec.quantity, rec.price, available_funds),
            risk_mgr._check_daily_trade_count(self.db, self.user.id),
            risk_mgr._check_single_stock_exposure(rec.quantity, rec.price, portfolio_value),
            risk_mgr._check_daily_loss_limit(self.db, self.user.id),
            risk_mgr._check_confidence(rec.confidence),
        ]
        for check in checks:
            if not check.passed:
                return check
        return RiskCheckResult(passed=True)
