"""Background SMTP STARTTLS email summary sender (Section 10.3)."""
import logging
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Optional

from ..config import settings
from ..database import SessionLocal
from ..models import Alert, AppSetting, Company

logger = logging.getLogger(__name__)

SEV_RANK = {"WARNING": 1, "HIGH": 2, "CRITICAL": 3}


def _get_setting(db, key: str, fallback: str) -> str:
    row = db.get(AppSetting, key)
    if row and row.setting_value is not None and row.setting_value != "":
        return row.setting_value
    return fallback


def is_smtp_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_user and settings.smtp_password)


def send_smtp_message(to_addr: str, subject: str, body_text: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from or settings.smtp_user
    msg["To"] = to_addr
    msg.set_content(body_text)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)


def send_entry_summary_email(
    company_id: int,
    entry_id: int,
    viability_score: Optional[float],
    alert_ids: list[int],
) -> None:
    """Send one summary email per entry in a background task. Never raises."""
    db = SessionLocal()
    try:
        to_addr = _get_setting(db, "alert_email_to", settings.alert_email_to)
        min_sev = _get_setting(db, "email_min_severity", settings.email_min_severity).upper()
        min_rank = SEV_RANK.get(min_sev, 2)

        if not is_smtp_configured() or not to_addr:
            return

        company = db.get(Company, company_id)
        company_name = company.name if company else f"Company #{company_id}"

        alerts = db.query(Alert).filter(Alert.id.in_(alert_ids)).all() if alert_ids else []
        eligible = [a for a in alerts if SEV_RANK.get(a.severity, 0) >= min_rank]
        if not eligible:
            return

        eligible.sort(key=lambda a: (a.priority_score, a.id), reverse=True)
        counts = {"CRITICAL": 0, "HIGH": 0, "WARNING": 0}
        for a in alerts:
            if a.severity in counts:
                counts[a.severity] += 1

        lines = [
            f"VentureMind AI — Live Business Alert Summary",
            f"Company: {company_name}",
            f"Entry ID: #{entry_id}",
            f"Viability Score: {viability_score if viability_score is not None else 'N/A'} / 100",
            f"Alert Counts: CRITICAL={counts['CRITICAL']}, HIGH={counts['HIGH']}, WARNING={counts['WARNING']}",
            "",
            f"Top Alerts (severity >= {min_sev}):",
        ]
        for idx, a in enumerate(eligible[:5], start=1):
            lines.append(f"{idx}. [{a.severity}] {a.title}")
            lines.append(f"   Message: {a.message}")
            if a.corrective_action:
                lines.append(f"   Action: {a.corrective_action}")
            lines.append("")

        lines.append(f"Open Dashboard: {settings.dashboard_url}")
        lines.append("Note: Estimates are based on provided inputs and assumptions, not guarantees.")

        subject = f"[VentureMind AI] {company_name}: {counts['CRITICAL']} Critical, {counts['HIGH']} High Alerts"
        send_smtp_message(to_addr, subject, "\n".join(lines))

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for a in eligible:
            a.email_sent_at = now
            a.email_error = None
        db.commit()
    except Exception as exc:
        logger.warning("Failed to send alert summary email: %s", exc)
        try:
            alerts = db.query(Alert).filter(Alert.id.in_(alert_ids)).all() if alert_ids else []
            for a in alerts:
                a.email_error = str(exc)[:500]
            db.commit()
        except Exception:
            pass
    finally:
        db.close()
