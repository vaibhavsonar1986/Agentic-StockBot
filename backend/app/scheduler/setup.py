"""
APScheduler configuration — registers all jobs with their schedules.
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.scheduler.jobs import (
    job_approval_expiry,
    job_auth_check,
    job_auth_reminder,
    job_eod_report,
    job_historical_sync,
    job_market_scan,
    job_premarket_scan,
    job_stop_loss_monitor,
    job_weekly_summary,
)

logger = logging.getLogger(__name__)


def create_scheduler() -> BackgroundScheduler:
    """Create and configure the scheduler with all jobs."""
    scheduler = BackgroundScheduler(timezone="Asia/Kolkata")

    # Job 1: Morning Auth Check — 8:30 AM IST, weekdays
    scheduler.add_job(
        job_auth_check,
        CronTrigger(hour=8, minute=30, day_of_week="mon-fri"),
        id="auth_check",
        name="Morning Auth Check",
        replace_existing=True,
    )

    # Job 2: Auth Reminder 1 — 9:00 AM IST, weekdays
    scheduler.add_job(
        lambda: job_auth_reminder(1),
        CronTrigger(hour=9, minute=0, day_of_week="mon-fri"),
        id="auth_reminder_1",
        name="Auth Reminder 1",
        replace_existing=True,
    )

    # Job 3: Auth Reminder 2 — 9:15 AM IST, weekdays
    scheduler.add_job(
        lambda: job_auth_reminder(2),
        CronTrigger(hour=9, minute=15, day_of_week="mon-fri"),
        id="auth_reminder_2",
        name="Auth Reminder 2",
        replace_existing=True,
    )

    # Job 4: Pre-market Scan — 9:00 AM IST, weekdays
    scheduler.add_job(
        job_premarket_scan,
        CronTrigger(hour=9, minute=0, day_of_week="mon-fri"),
        id="premarket_scan",
        name="Pre-market Scan",
        replace_existing=True,
    )

    # Job 5: Market Hours Scan — every 15 min, 9:15-15:30, weekdays
    scheduler.add_job(
        job_market_scan,
        IntervalTrigger(minutes=15),
        id="market_scan",
        name="Market Hours Scan",
        replace_existing=True,
    )

    # Job 6: Stop Loss Monitor — every 1 min during market hours
    scheduler.add_job(
        job_stop_loss_monitor,
        IntervalTrigger(minutes=1),
        id="stop_loss_monitor",
        name="Stop Loss Monitor",
        replace_existing=True,
    )

    # Job 7: Approval Expiry Check — every 5 min
    scheduler.add_job(
        job_approval_expiry,
        IntervalTrigger(minutes=5),
        id="approval_expiry",
        name="Approval Expiry Check",
        replace_existing=True,
    )

    # Job 8: EOD Report — 4:00 PM IST, weekdays
    scheduler.add_job(
        job_eod_report,
        CronTrigger(hour=16, minute=0, day_of_week="mon-fri"),
        id="eod_report",
        name="EOD Report",
        replace_existing=True,
    )

    # Job 9: Historical Data Sync — 6:00 PM IST, weekdays
    scheduler.add_job(
        job_historical_sync,
        CronTrigger(hour=18, minute=0, day_of_week="mon-fri"),
        id="historical_sync",
        name="Historical Data Sync",
        replace_existing=True,
    )

    # Job 10: Weekly Summary — Saturday 10:00 AM IST
    scheduler.add_job(
        job_weekly_summary,
        CronTrigger(hour=10, minute=0, day_of_week="sat"),
        id="weekly_summary",
        name="Weekly Summary",
        replace_existing=True,
    )

    logger.info(f"Scheduler configured with {len(scheduler.get_jobs())} jobs")
    return scheduler
