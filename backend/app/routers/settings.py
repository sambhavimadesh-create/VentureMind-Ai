"""Application settings and test email router."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Alert, AppSetting
from ..schemas import SettingsUpdate
from ..security import require_api_key
from ..services.email_service import is_smtp_configured, send_smtp_message

router = APIRouter(prefix="/settings", tags=["settings"])

DEFAULT_AI_PROVIDER = "chatgpt"
DEFAULT_IDEABUDDY_URL = "https://ideabuddy.com/"


def _get_val(db: Session, key: str, default: str) -> str:
    row = db.get(AppSetting, key)
    if row and row.setting_value is not None:
        return row.setting_value
    return default


def _set_val(db: Session, key: str, value: str) -> None:
    row = db.get(AppSetting, key)
    if row:
        row.setting_value = value
    else:
        db.add(AppSetting(setting_key=key, setting_value=value))


@router.get("")
def get_settings(db: Session = Depends(get_db)):
    last_err = (
        db.query(Alert)
        .filter(Alert.email_error.isnot(None))
        .order_by(Alert.id.desc())
        .first()
    )
    return {
        "smtp_configured": is_smtp_configured(),
        "smtp_host": settings.smtp_host or None,
        "smtp_port": settings.smtp_port,
        "alert_email_to": _get_val(db, "alert_email_to", settings.alert_email_to),
        "email_min_severity": _get_val(db, "email_min_severity", settings.email_min_severity),
        "default_ai_provider": _get_val(db, "default_ai_provider", DEFAULT_AI_PROVIDER),
        "ideabuddy_url": _get_val(db, "ideabuddy_url", DEFAULT_IDEABUDDY_URL),
        "last_email_error": last_err.email_error if last_err else None,
    }


@router.put("", dependencies=[Depends(require_api_key)])
def update_settings(body: SettingsUpdate, db: Session = Depends(get_db)):
    if body.alert_email_to is not None:
        _set_val(db, "alert_email_to", body.alert_email_to.strip())
    if body.email_min_severity is not None:
        _set_val(db, "email_min_severity", body.email_min_severity)
    if body.default_ai_provider is not None:
        _set_val(db, "default_ai_provider", body.default_ai_provider)
    if body.ideabuddy_url is not None:
        _set_val(db, "ideabuddy_url", body.ideabuddy_url.strip())
    db.commit()
    return get_settings(db)


@router.post("/test-email", dependencies=[Depends(require_api_key)])
def trigger_test_email(db: Session = Depends(get_db)):
    if not is_smtp_configured():
        raise HTTPException(
            status_code=400,
            detail={"error": "SMTP is not configured in .env. Set SMTP_HOST, SMTP_USER, and SMTP_PASSWORD.", "fields": []},
        )
    to_addr = _get_val(db, "alert_email_to", settings.alert_email_to)
    if not to_addr:
        raise HTTPException(
            status_code=400,
            detail={"error": "No recipient email configured. Save an Alert Recipient Email first.", "fields": []},
        )
    try:
        send_smtp_message(
            to_addr,
            "[VentureMind AI] Test Alert Email",
            "This is a test email from VentureMind AI.\nYour SMTP STARTTLS alert configuration is working.",
        )
        return {"sent": True, "to": to_addr}
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={"error": f"Email failed to send: {exc}", "fields": []},
        )
