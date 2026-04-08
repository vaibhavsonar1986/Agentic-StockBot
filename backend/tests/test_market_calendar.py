from datetime import date

from app.models.market_holiday import MarketHoliday
from app.scheduler.market_calendar import MarketCalendar


def test_seed_holidays(db):
    cal = MarketCalendar(db)
    count = cal.seed_holidays()
    assert count > 0

    # Second seed should add zero
    count2 = cal.seed_holidays()
    assert count2 == 0


def test_is_market_open_weekday(db):
    cal = MarketCalendar(db)
    # 2026-04-06 is a Monday
    assert cal.is_market_open(date(2026, 4, 6)) is True


def test_is_market_closed_weekend(db):
    cal = MarketCalendar(db)
    # 2026-04-11 is a Saturday
    assert cal.is_market_open(date(2026, 4, 11)) is False


def test_is_market_closed_holiday(db):
    cal = MarketCalendar(db)
    cal.seed_holidays()
    # Republic Day 2026
    assert cal.is_market_open(date(2026, 1, 26)) is False


def test_get_tomorrow_status_open(db):
    cal = MarketCalendar(db)
    # Mock: just check structure
    status = cal.get_tomorrow_status()
    assert "date" in status
    assert "status" in status
    assert "Market" in status["status"]


def test_get_holiday_name(db):
    cal = MarketCalendar(db)
    cal.seed_holidays()
    name = cal.get_holiday_name(date(2026, 1, 26))
    assert name == "Republic Day"


def test_get_holiday_name_not_holiday(db):
    cal = MarketCalendar(db)
    name = cal.get_holiday_name(date(2026, 4, 6))
    assert name is None
