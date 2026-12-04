"""Send a sample test email using SMTP settings from .env.

Usage:
    python scripts/send_test_email.py
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402
from app.services.email_service import is_smtp_configured, send_smtp_message  # noqa: E402


def main() -> None:
    if not is_smtp_configured():
        print("SMTP is not configured in .env (SMTP_HOST, SMTP_USER, SMTP_PASSWORD required).")
        sys.exit(1)
    if not settings.alert_email_to:
        print("ALERT_EMAIL_TO is empty in .env.")
        sys.exit(1)

    send_smtp_message(
        settings.alert_email_to,
        "[VentureMind AI] Sample Test Alert Email",
        (
            "VentureMind AI Test Email\n\n"
            "If you received this message, your SMTP STARTTLS configuration is working.\n"
            "High and Critical alerts from Laptop A entries will be delivered here automatically."
        ),
    )
    print(f"Test email sent successfully to {settings.alert_email_to}")


if __name__ == "__main__":
    main()
