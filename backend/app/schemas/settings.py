from pydantic import BaseModel


class RiskConfigSchema(BaseModel):
    max_trade_value_auto: float = 5000.0
    max_trade_value_absolute: float = 100000.0
    max_trades_per_day: int = 10
    max_sector_exposure_pct: float = 30.0
    max_single_stock_exposure_pct: float = 15.0
    stop_loss_mandatory: bool = True
    default_stop_loss_pct: float = 3.0
    max_fno_lots: int = 2
    approval_expiry_minutes: int = 30
    max_daily_loss: float = 10000.0
    trading_hours_only: bool = True
    min_recommendation_confidence: float = 70.0
    paper_trading_initial_funds: float = 1000000.0

    model_config = {"from_attributes": True}


class RiskConfigUpdate(BaseModel):
    max_trade_value_auto: float | None = None
    max_trade_value_absolute: float | None = None
    max_trades_per_day: int | None = None
    max_sector_exposure_pct: float | None = None
    max_single_stock_exposure_pct: float | None = None
    stop_loss_mandatory: bool | None = None
    default_stop_loss_pct: float | None = None
    max_fno_lots: int | None = None
    approval_expiry_minutes: int | None = None
    max_daily_loss: float | None = None
    trading_hours_only: bool | None = None
    min_recommendation_confidence: float | None = None
    paper_trading_initial_funds: float | None = None


class AnalysisWeights(BaseModel):
    technical: float = 0.40
    fundamental: float = 0.35
    sentiment: float = 0.25
