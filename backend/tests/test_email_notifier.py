from unittest.mock import MagicMock, patch

from app.notifications.email_notifier import EmailNotifier


def test_send_alert_no_config():
    notifier = EmailNotifier(email="", password="")
    result = notifier.send_alert("to@test.com", "Test", "Body")
    assert result is False


@patch("app.notifications.email_notifier.smtplib.SMTP")
def test_send_alert_success(mock_smtp):
    mock_server = MagicMock()
    mock_smtp.return_value.__enter__ = lambda s: mock_server
    mock_smtp.return_value.__exit__ = MagicMock(return_value=False)

    notifier = EmailNotifier(email="bot@test.com", password="pass123")
    result = notifier.send_alert("user@test.com", "Alert", "Something happened")

    assert result is True
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("bot@test.com", "pass123")
    mock_server.sendmail.assert_called_once()


@patch("app.notifications.email_notifier.smtplib.SMTP")
def test_send_approval_request(mock_smtp):
    mock_server = MagicMock()
    mock_smtp.return_value.__enter__ = lambda s: mock_server
    mock_smtp.return_value.__exit__ = MagicMock(return_value=False)

    notifier = EmailNotifier(email="bot@test.com", password="pass123")
    result = notifier.send_approval_request(
        to="user@test.com",
        trade_data={
            "symbol": "INFY", "action": "BUY", "quantity": 50,
            "price": 1450.0, "exchange": "NSE", "stop_loss": 1407.0,
            "target_price": 1520.0, "confidence": 82.0, "mode": "paper",
            "reasoning": "Strong buy signal.",
        },
        approve_url="http://localhost:8000/api/recommendations/1/approve?token=abc",
        reject_url="http://localhost:8000/api/recommendations/1/reject?token=xyz",
    )
    assert result is True


@patch("app.notifications.email_notifier.smtplib.SMTP")
def test_send_report(mock_smtp):
    mock_server = MagicMock()
    mock_smtp.return_value.__enter__ = lambda s: mock_server
    mock_smtp.return_value.__exit__ = MagicMock(return_value=False)

    notifier = EmailNotifier(email="bot@test.com", password="pass123")
    result = notifier.send_report(
        to="user@test.com",
        report_data={
            "date": "2026-04-08",
            "total_value": 1250000,
            "today_pnl": 15000,
            "trades_count": 3,
            "tomorrow_status": "Market OPEN tomorrow",
            "ai_outlook": "Positive outlook based on global cues.",
        },
    )
    assert result is True
