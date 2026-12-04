"""Alert generation, deduplication, superseding, and priority sorting (Section 10)."""
from typing import Any, Optional
from sqlalchemy.orm import Session

from ..models import Alert, NotificationTemplate
from .rules_engine import compute_priority_score


def create_alerts_from_evaluations(
    db: Session,
    company_id: int,
    entry_id: Optional[int],
    simulation_id: Optional[int],
    evaluations: list[dict[str, Any]],
) -> list[Alert]:
    """Create alerts for WARNING/HIGH/CRITICAL evaluations.

    De-duplicates per (company, rule, severity) per entry and marks older active
    alerts for the same (company, rule) as 'superseded'.
    """
    created: list[Alert] = []
    seen_keys: set[tuple[int, str, str]] = set()

    for ev in evaluations:
        sev = ev.get("severity")
        if sev not in ("WARNING", "HIGH", "CRITICAL"):
            continue

        rule_id = ev["rule_id"]
        dedup_key = (company_id, rule_id, sev)
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)

        # Mark older active alerts of same company + rule as superseded
        older = (
            db.query(Alert)
            .filter(
                Alert.company_id == company_id,
                Alert.rule_id == rule_id,
                Alert.status.in_(["new", "read"]),
            )
            .all()
        )
        for old_a in older:
            old_a.status = "superseded"

        tmpl = (
            db.query(NotificationTemplate)
            .filter(NotificationTemplate.rule_id == rule_id, NotificationTemplate.severity == sev)
            .first()
        )

        title = tmpl.title if tmpl else f"{sev.title()}: {ev.get('name', rule_id)}"
        message = ev.get("message") or (tmpl.message if tmpl else f"[{sev}] {ev.get('name', rule_id)}")
        fin_imp = ev.get("financial_impact") or (tmpl.financial_impact if tmpl else None)
        op_imp = ev.get("operational_impact") or (tmpl.operational_impact if tmpl else None)
        corr = ev.get("corrective_action") or (tmpl.corrective_action if tmpl else None)

        auth_type = ev.get("authority_type") or "internal"
        p_score = compute_priority_score(sev, auth_type, ev.get("priority_boost", 0))

        alert = Alert(
            company_id=company_id,
            entry_id=entry_id,
            simulation_id=simulation_id,
            rule_id=rule_id,
            severity=sev,
            title=title[:255],
            message=message,
            financial_impact=fin_imp,
            operational_impact=op_imp,
            corrective_action=corr,
            field_link=ev.get("field_link") or "/entry",
            authority_type=auth_type,
            priority_score=p_score,
            status="new",
        )
        db.add(alert)
        created.append(alert)

    db.flush()
    created.sort(key=lambda a: (a.priority_score, a.id or 0), reverse=True)
    return created
