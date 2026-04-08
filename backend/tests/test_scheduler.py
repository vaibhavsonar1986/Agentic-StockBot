from app.scheduler.setup import create_scheduler


def test_scheduler_creation():
    scheduler = create_scheduler()
    jobs = scheduler.get_jobs()

    assert len(jobs) == 10

    job_ids = {j.id for j in jobs}
    assert "auth_check" in job_ids
    assert "auth_reminder_1" in job_ids
    assert "auth_reminder_2" in job_ids
    assert "premarket_scan" in job_ids
    assert "market_scan" in job_ids
    assert "stop_loss_monitor" in job_ids
    assert "approval_expiry" in job_ids
    assert "eod_report" in job_ids
    assert "historical_sync" in job_ids
    assert "weekly_summary" in job_ids


def test_scheduler_does_not_start_by_default():
    scheduler = create_scheduler()
    assert not scheduler.running
