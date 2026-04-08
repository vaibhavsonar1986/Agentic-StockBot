import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.config import settings
from app.notifications.base import NotificationAdapter

logger = logging.getLogger(__name__)


class EmailNotifier(NotificationAdapter):
    """Gmail SMTP email notifier."""

    def __init__(
        self,
        smtp_server: str = "smtp.gmail.com",
        smtp_port: int = 587,
        email: str | None = None,
        password: str | None = None,
    ):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.email = email or settings.gmail_address
        self.password = password or settings.gmail_app_password

    def send_alert(self, to: str, subject: str, body: str) -> bool:
        return self._send_email(to, f"[StockBot] {subject}", body)

    def send_approval_request(
        self, to: str, trade_data: dict, approve_url: str, reject_url: str
    ) -> bool:
        mode = trade_data.get("mode", "PAPER").upper()
        symbol = trade_data["symbol"]
        action = trade_data["action"]
        qty = trade_data["quantity"]
        price = trade_data["price"]

        subject = f"[StockBot] [{mode}] Approval Needed: {action} {qty} {symbol} @ Rs.{price}"

        body = f"""
<html>
<body style="font-family: Arial, sans-serif; color: #333; max-width: 600px;">
<h2 style="color: #e94560;">Trade Recommendation</h2>
<table style="border-collapse: collapse; width: 100%;">
    <tr><td style="padding: 8px; font-weight: bold;">Action</td><td style="padding: 8px;">{action}</td></tr>
    <tr style="background: #f5f5f5;"><td style="padding: 8px; font-weight: bold;">Stock</td><td style="padding: 8px;">{symbol} - {trade_data.get('exchange', 'NSE')}</td></tr>
    <tr><td style="padding: 8px; font-weight: bold;">Quantity</td><td style="padding: 8px;">{qty} shares</td></tr>
    <tr style="background: #f5f5f5;"><td style="padding: 8px; font-weight: bold;">Price</td><td style="padding: 8px;">Rs.{price}</td></tr>
    <tr><td style="padding: 8px; font-weight: bold;">Total</td><td style="padding: 8px;">Rs.{qty * price:,.0f}</td></tr>
    <tr style="background: #f5f5f5;"><td style="padding: 8px; font-weight: bold;">Stop Loss</td><td style="padding: 8px;">Rs.{trade_data.get('stop_loss', 'N/A')}</td></tr>
    <tr><td style="padding: 8px; font-weight: bold;">Target</td><td style="padding: 8px;">Rs.{trade_data.get('target_price', 'N/A')}</td></tr>
    <tr style="background: #f5f5f5;"><td style="padding: 8px; font-weight: bold;">Confidence</td><td style="padding: 8px;">{trade_data.get('confidence', 'N/A')}%</td></tr>
</table>

<h3>Why This Trade?</h3>
<p>{trade_data.get('reasoning', 'No details available.')}</p>

<div style="margin: 24px 0;">
    <a href="{approve_url}" style="background: #28a745; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; margin-right: 12px; font-weight: bold;">APPROVE</a>
    <a href="{reject_url}" style="background: #dc3545; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold;">REJECT</a>
</div>

<p style="color: #888; font-size: 12px;">This approval expires in {trade_data.get('expiry_minutes', 30)} minutes. Mode: {mode}</p>
</body>
</html>
"""
        return self._send_email(to, subject, body, html=True)

    def send_confirmation(self, to: str, order_data: dict) -> bool:
        mode = order_data.get("mode", "PAPER").upper()
        symbol = order_data["symbol"]
        action = order_data["action"]
        status = order_data["status"]

        subject = f"[StockBot] [{mode}] Order {status.title()}: {action} {symbol}"

        body = f"""
<html>
<body style="font-family: Arial, sans-serif; color: #333;">
<h2>Order {status.title()}</h2>
<table style="border-collapse: collapse;">
    <tr><td style="padding: 6px; font-weight: bold;">Stock</td><td style="padding: 6px;">{symbol}</td></tr>
    <tr><td style="padding: 6px; font-weight: bold;">Action</td><td style="padding: 6px;">{action}</td></tr>
    <tr><td style="padding: 6px; font-weight: bold;">Quantity</td><td style="padding: 6px;">{order_data.get('quantity', 'N/A')}</td></tr>
    <tr><td style="padding: 6px; font-weight: bold;">Price</td><td style="padding: 6px;">Rs.{order_data.get('executed_price', order_data.get('price', 'N/A'))}</td></tr>
    <tr><td style="padding: 6px; font-weight: bold;">Status</td><td style="padding: 6px;">{status}</td></tr>
    <tr><td style="padding: 6px; font-weight: bold;">Mode</td><td style="padding: 6px;">{mode}</td></tr>
</table>
</body>
</html>
"""
        return self._send_email(to, subject, body, html=True)

    def send_report(self, to: str, report_data: dict) -> bool:
        subject = f"[StockBot] Daily Report — {report_data.get('date', 'Today')}"

        tomorrow_status = report_data.get("tomorrow_status", "Market OPEN tomorrow")

        body = f"""
<html>
<body style="font-family: Arial, sans-serif; color: #333; max-width: 600px;">
<h2>Daily Portfolio Report</h2>

<h3>Today's Summary</h3>
<table style="border-collapse: collapse; width: 100%;">
    <tr><td style="padding: 6px; font-weight: bold;">Portfolio Value</td><td style="padding: 6px;">Rs.{report_data.get('total_value', 0):,.0f}</td></tr>
    <tr style="background: #f5f5f5;"><td style="padding: 6px; font-weight: bold;">Today's P&L</td><td style="padding: 6px; color: {'green' if report_data.get('today_pnl', 0) >= 0 else 'red'};">Rs.{report_data.get('today_pnl', 0):,.0f}</td></tr>
    <tr><td style="padding: 6px; font-weight: bold;">Trades Today</td><td style="padding: 6px;">{report_data.get('trades_count', 0)}</td></tr>
</table>

<h3>Tomorrow</h3>
<p style="font-size: 16px; font-weight: bold; color: {'#28a745' if 'OPEN' in tomorrow_status else '#dc3545'};">{tomorrow_status}</p>

<h3>AI Outlook</h3>
<p>{report_data.get('ai_outlook', 'No outlook available.')}</p>

{f"<h3>Pending Actions</h3><p>{report_data.get('pending_actions', '')}</p>" if report_data.get('pending_actions') else ""}

<p style="color: #888; font-size: 11px;">Generated by StockBot</p>
</body>
</html>
"""
        return self._send_email(to, subject, body, html=True)

    def _send_email(self, to: str, subject: str, body: str, html: bool = False) -> bool:
        if not self.email or not self.password:
            logger.warning("Email not configured — skipping notification")
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = self.email
            msg["To"] = to
            msg["Subject"] = subject

            content_type = "html" if html else "plain"
            msg.attach(MIMEText(body, content_type))

            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email, self.password)
                server.sendmail(self.email, to, msg.as_string())

            logger.info(f"Email sent to {to}: {subject}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
