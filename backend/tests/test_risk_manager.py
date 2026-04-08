from unittest.mock import MagicMock

from app.models.risk_config import RiskConfig
from app.trade_engine.risk_manager import RiskManager


def _default_config() -> RiskConfig:
    config = MagicMock(spec=RiskConfig)
    config.max_trade_value_auto = 5000.0
    config.max_trade_value_absolute = 100000.0
    config.max_trades_per_day = 10
    config.max_sector_exposure_pct = 30.0
    config.max_single_stock_exposure_pct = 15.0
    config.stop_loss_mandatory = True
    config.default_stop_loss_pct = 3.0
    config.max_fno_lots = 2
    config.approval_expiry_minutes = 30
    config.max_daily_loss = 10000.0
    config.trading_hours_only = False  # disable for testing
    config.min_recommendation_confidence = 70.0
    return config


def test_get_approval_tier_auto():
    rm = RiskManager(_default_config())
    assert rm.get_approval_tier(3000) == "auto"


def test_get_approval_tier_approve():
    rm = RiskManager(_default_config())
    assert rm.get_approval_tier(50000) == "approve"


def test_get_approval_tier_reject():
    rm = RiskManager(_default_config())
    assert rm.get_approval_tier(150000) == "reject"


def test_calculate_stop_loss_buy():
    rm = RiskManager(_default_config())
    sl = rm.calculate_stop_loss(1000.0, "BUY")
    assert sl == 970.0  # 3% below


def test_calculate_stop_loss_sell():
    rm = RiskManager(_default_config())
    sl = rm.calculate_stop_loss(1000.0, "SELL")
    assert sl == 1030.0  # 3% above


def test_check_trade_value_passes():
    rm = RiskManager(_default_config())
    result = rm._check_trade_value(50, 1000.0)  # 50k
    assert result.passed is True


def test_check_trade_value_fails():
    rm = RiskManager(_default_config())
    result = rm._check_trade_value(200, 1000.0)  # 200k > 100k cap
    assert result.passed is False
    assert "exceeds absolute cap" in result.reason


def test_check_funds_passes():
    rm = RiskManager(_default_config())
    result = rm._check_funds(50, 1000.0, 100000.0)
    assert result.passed is True


def test_check_funds_fails():
    rm = RiskManager(_default_config())
    result = rm._check_funds(50, 1000.0, 10000.0)  # need 50k, have 10k
    assert result.passed is False
    assert "Insufficient funds" in result.reason


def test_check_confidence_passes():
    rm = RiskManager(_default_config())
    result = rm._check_confidence(85.0)
    assert result.passed is True


def test_check_confidence_fails():
    rm = RiskManager(_default_config())
    result = rm._check_confidence(50.0)
    assert result.passed is False
    assert "below minimum" in result.reason


def test_check_single_stock_exposure_passes():
    rm = RiskManager(_default_config())
    result = rm._check_single_stock_exposure(10, 1000.0, 500000.0)  # 2%
    assert result.passed is True


def test_check_single_stock_exposure_fails():
    rm = RiskManager(_default_config())
    result = rm._check_single_stock_exposure(100, 1000.0, 500000.0)  # 20% > 15%
    assert result.passed is False
    assert "exposure" in result.reason
