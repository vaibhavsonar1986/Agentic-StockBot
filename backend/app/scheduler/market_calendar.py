import logging
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models.market_holiday import MarketHoliday

logger = logging.getLogger(__name__)

# NSE 2026 holidays (update annually)
NSE_HOLIDAYS_2026 = [
    (date(2026, 1, 26), "Republic Day"),
    (date(2026, 3, 10), "Maha Shivaratri"),
    (date(2026, 3, 17), "Holi"),
    (date(2026, 3, 30), "Id-Ul-Fitr (Ramadan)"),
    (date(2026, 4, 2), "Ram Navami"),
    (date(2026, 4, 3), "Good Friday"),
    (date(2026, 4, 14), "Dr. Baba Saheb Ambedkar Jayanti"),
    (date(2026, 5, 1), "Maharashtra Day"),
    (date(2026, 5, 25), "Buddha Purnima"),
    (date(2026, 6, 5), "Id-Ul-Adha (Bakri Id)"),
    (date(2026, 7, 6), "Muharram"),
    (date(2026, 8, 15), "Independence Day"),
    (date(2026, 8, 19), "Janmashtami"),
    (date(2026, 9, 4), "Milad-Un-Nabi"),
    (date(2026, 10, 2), "Mahatma Gandhi Jayanti"),
    (date(2026, 10, 20), "Dussehra"),
    (date(2026, 11, 9), "Diwali (Laxmi Pujan)"),
    (date(2026, 11, 10), "Diwali (Balipratipada)"),
    (date(2026, 11, 30), "Guru Nanak Jayanti"),
    (date(2026, 12, 25), "Christmas"),
]


class MarketCalendar:
    """Manages market holidays and trading day checks."""

    def __init__(self, db: Session):
        self.db = db

    def seed_holidays(self) -> int:
        """Seed NSE holidays for 2026. Returns count of holidays added."""
        count = 0
        for holiday_date, name in NSE_HOLIDAYS_2026:
            existing = (
                self.db.query(MarketHoliday)
                .filter(MarketHoliday.holiday_date == holiday_date)
                .first()
            )
            if not existing:
                self.db.add(MarketHoliday(holiday_date=holiday_date, name=name, exchange="NSE"))
                count += 1
        self.db.commit()
        return count

    def is_market_open(self, check_date: date | None = None) -> bool:
        """Check if market is open on given date (default: today)."""
        check_date = check_date or date.today()

        # Weekend check
        if check_date.weekday() >= 5:
            return False

        # Holiday check
        holiday = (
            self.db.query(MarketHoliday)
            .filter(MarketHoliday.holiday_date == check_date)
            .first()
        )
        return holiday is None

    def get_tomorrow_status(self) -> dict:
        """Get market status for tomorrow."""
        tomorrow = date.today() + timedelta(days=1)
        is_open = self.is_market_open(tomorrow)

        if is_open:
            return {"date": str(tomorrow), "status": "Market OPEN tomorrow", "holiday": None}

        # Find why it's closed
        if tomorrow.weekday() >= 5:
            reason = "Weekend"
        else:
            holiday = (
                self.db.query(MarketHoliday)
                .filter(MarketHoliday.holiday_date == tomorrow)
                .first()
            )
            reason = holiday.name if holiday else "Unknown"

        # Find next trading day
        next_day = tomorrow + timedelta(days=1)
        for _ in range(10):
            if self.is_market_open(next_day):
                break
            next_day += timedelta(days=1)

        return {
            "date": str(tomorrow),
            "status": f"Market CLOSED — {reason}",
            "holiday": reason,
            "next_trading_day": str(next_day),
        }

    def get_holiday_name(self, check_date: date) -> str | None:
        """Get holiday name for a date, or None if not a holiday."""
        holiday = (
            self.db.query(MarketHoliday)
            .filter(MarketHoliday.holiday_date == check_date)
            .first()
        )
        return holiday.name if holiday else None
