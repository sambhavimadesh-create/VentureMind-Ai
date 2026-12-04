"""Alerts router with priority sorting, filtering, live polling (`since`), and mark-read."""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alert
from ..security import require_api_key

router = APIRouter(prefix="/alerts", tags=["alerts"])


def _serialize_alert(a: Alert) -> dict:
    return {
        "id": a.id,
        "company_id": a.company_id,
        "entry_id": a.entry_id,
        "simulation_id": a.simulation_id,
        "rule_id": a.rule_id,
        "severity": a.severity,
        "title": a.title,
        "message": a.message,
        "financial_impact": a.financial_impact,
        "operational_impact": a.operational_impact,
        "corrective_action": a.corrective_action,
        "field_link": a.field_link,
        "authority_type": a.authority_type,
        "priority_score": a.priority_score,
        "status": a.status,
        "email_sent_at": a.email_sent_at,
        "email_error": a.email_error,
        "created_at": a.created_at,
    }


@router.get("")
def list_alerts(
    company_id: Optional[int] = Query(default=None),
    since: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    authority: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Alert)
    if company_id is not None:
        q = q.filter(Alert.company_id == company_id)

    if status and status != "all":
        q = q.filter(Alert.status == status)
    elif status != "all":
        # Hide superseded alerts from the active list by default
        q = q.filter(Alert.status.in_(["new", "read"]))

    if severity:
        q = q.filter(Alert.severity == severity.upper())
    if authority:
        q = q.filter(Alert.authority_type == authority.lower())
    if since:
        try:
            dt = datetime.fromisoformat(since.replace("Z", "+00:00")).replace(tzinfo=None)
            q = q.filter(Alert.created_at > dt)
        except ValueError:
            pass

    rows = q.order_by(Alert.priority_score.desc(), Alert.created_at.desc(), Alert.id.desc()).all()
    return [_serialize_alert(a) for a in rows]


@router.post("/{alert_id}/read", dependencies=[Depends(require_api_key)])
def mark_alert_read(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail={"error": "Alert not found.", "fields": []})
    if alert.status == "new":
        alert.status = "read"
        db.commit()
    return _serialize_alert(alert)


@router.post("/read-all", dependencies=[Depends(require_api_key)])
def mark_all_read(company_id: Optional[int] = Query(default=None), db: Session = Depends(get_db)):
    q = db.query(Alert).filter(Alert.status == "new")
    if company_id is not None:
        q = q.filter(Alert.company_id == company_id)
    count = q.update({Alert.status: "read"}, synchronize_session=False)
    db.commit()
    return {"updated": count}
