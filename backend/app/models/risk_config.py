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
