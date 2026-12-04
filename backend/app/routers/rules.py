"""Rule Book management router: list, coverage, add government/company rules, edit, reset, delete (403 on mandatory)."""
import json
import uuid
from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..config import CONFIG_DIR
from ..database import get_db
from ..models import AuditLog, BusinessEntry, Rule, RuleAssumption, RuleEvaluation
from ..schemas import RuleCreate, RuleUpdate
from ..security import require_api_key

router = APIRouter(prefix="/rules", tags=["rules"])


def _load_configs():
    with open(CONFIG_DIR / "field_mapping.json", "r", encoding="utf-8") as f:
        mapping = json.load(f)
    with open(CONFIG_DIR / "implemented_rules.json", "r", encoding="utf-8") as f:
        impl = json.load(f).get("implemented_rules", {})
    return mapping, impl


def _validate_threshold_order(direction: str, w: float, h: float, c: float) -> None:
    if direction == "min":
        if not (w >= h >= c):
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "For 'below' (min) rules, thresholds must be descending: Warning >= High >= Critical.",
                    "fields": [{"field": "thr_warning", "message": "Must satisfy Warning >= High >= Critical"}],
                },
            )
    elif direction == "max":
        if not (w <= h <= c):
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "For 'above' (max) rules, thresholds must be ascending: Warning <= High <= Critical.",
                    "fields": [{"field": "thr_warning", "message": "Must satisfy Warning <= High <= Critical"}],
                },
            )


def _serialize_rule(r: Rule, eval_map: dict[str, RuleEvaluation] | None = None) -> dict[str, Any]:
    ev = eval_map.get(r.rule_id) if eval_map else None
    return {
        "rule_id": r.rule_id,
        "name": r.name,
        "type": r.type,
        "category": r.category,
        "authority_text": r.authority_text,
        "authority_type": r.authority_type,
        "sector_id": r.sector_id,
        "applies_to": r.applies_to,
        "required_inputs": r.required_inputs or [],
        "formula_id": r.formula_id,
        "formula_text": r.formula_text,
        "direction": r.direction,
        "thr_warning": r.thr_warning,
        "thr_high": r.thr_high,
        "thr_critical": r.thr_critical,
        "unit": r.unit,
        "message_template": r.message_template,
        "corrective_action": r.corrective_action,
        "financial_impact": r.financial_impact,
        "operational_impact": r.operational_impact,
        "field_link_key": r.field_link_key,
        "priority_boost": r.priority_boost,
        "is_mandatory": r.is_mandatory,
        "is_active": r.is_active,
        "verification_status": r.verification_status,
        "source_url": r.source_url,
        "effective_date": r.effective_date,
        "version": r.version,
        "parse_status": r.parse_status,
        "created_by": r.created_by,
        "latest_evaluation": {
            "status": ev.status,
            "severity": ev.severity,
            "actual_value": ev.actual_value,
            "threshold_hit": ev.threshold_hit,
            "message": ev.message,
        } if ev else None,
    }


@router.get("/metrics")
def list_custom_rule_metrics():
    mapping, _ = _load_configs()
    return mapping.get("custom_rule_metrics", [])


@router.get("/coverage")
def rule_coverage(company_id: Optional[int] = Query(default=None), db: Session = Depends(get_db)):
    mapping, impl = _load_configs()
    input_to_metric = mapping.get("excel_input_to_metric", {})
    all_rules = db.query(Rule).all()

    evaluable = 0
    advisory = 0
    insufficient = 0
    pending = 0
    for r in all_rules:
        if r.type == "legal":
            advisory += 1
        elif r.rule_id in impl or r.created_by != "rulebook":
            evaluable += 1
        else:
            reqs = r.required_inputs or []
            if reqs and all(inp in input_to_metric for inp in reqs):
                pending += 1
            else:
                insufficient += 1

    latest_breakdown = {}
    if company_id is not None:
        latest_entry = (
            db.query(BusinessEntry)
            .filter(BusinessEntry.company_id == company_id)
            .order_by(BusinessEntry.id.desc())
            .first()
        )
        if latest_entry:
            evals = db.query(RuleEvaluation).filter(RuleEvaluation.entry_id == latest_entry.id).all()
            for ev in evals:
                latest_breakdown[ev.status] = latest_breakdown.get(ev.status, 0) + 1

    return {
        "total_rules": len(all_rules),
        "implemented_evaluable": evaluable,
        "advisory_legal": advisory,
        "insufficient_unmapped": insufficient,
        "formula_pending": pending,
        "latest_entry_breakdown": latest_breakdown,
    }


@router.get("")
def list_rules(
    type: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    authority: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    company_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Rule)
    if type:
        query = query.filter(Rule.type == type)
    if category:
        query = query.filter(Rule.category == category)
    if authority:
        query = query.filter(Rule.authority_type == authority)
    if q:
        pat = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Rule.rule_id.ilike(pat),
                Rule.name.ilike(pat),
                Rule.category.ilike(pat),
                Rule.formula_text.ilike(pat),
            )
        )

    rules = query.order_by(Rule.is_mandatory.asc(), Rule.type.asc(), Rule.rule_id.asc()).all()

    eval_map: dict[str, RuleEvaluation] = {}
    if company_id is not None:
        latest_entry = (
            db.query(BusinessEntry)
            .filter(BusinessEntry.company_id == company_id)
            .order_by(BusinessEntry.id.desc())
            .first()
        )
        if latest_entry:
            evals = db.query(RuleEvaluation).filter(RuleEvaluation.entry_id == latest_entry.id).all()
            eval_map = {e.rule_id: e for e in evals}

    return [_serialize_rule(r, eval_map) for r in rules]


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_api_key)])
def create_custom_rule(body: RuleCreate, db: Session = Depends(get_db)):
    _validate_threshold_order(body.direction, body.thr_warning, body.thr_high, body.thr_critical)
    mapping, _ = _load_configs()
    metrics_list = mapping.get("custom_rule_metrics", [])
    metric_meta = next((m for m in metrics_list if m["key"] == body.input_metric), None)
    if not metric_meta:
        raise HTTPException(
            status_code=422,
            detail={"error": f"Unknown input metric '{body.input_metric}'.", "fields": [{"field": "input_metric", "message": "Select a valid metric"}]},
        )

    prefix = "GOV" if body.type == "government" else "CMP"
    rule_id = f"USR-{prefix}-{uuid.uuid4().hex[:6].upper()}"
    auth_text = "Government Rule (User Added)" if body.type == "government" else "Company Policy Rule (User Added)"

    rule = Rule(
        rule_id=rule_id,
        name=body.name.strip(),
        type=body.type,
        category=body.category.strip(),
        authority_text=auth_text,
        authority_type=body.type,
        sector_id=body.sector_id,
        applies_to="ALL",
        required_inputs=[body.input_metric],
        formula_id="CUSTOM",
        formula_text=f"{metric_meta['label']} ({body.direction})",
        direction=body.direction,
        thr_warning=body.thr_warning,
        thr_high=body.thr_high,
        thr_critical=body.thr_critical,
        unit=metric_meta["unit"],
        message_template=body.message_template,
        corrective_action=body.corrective_action,
        field_link_key=metric_meta["field_link"],
        priority_boost=body.priority_boost,
        is_mandatory=False,
        is_active=True,
        verification_status="User-defined rule",
        version="1.0.0",
        parse_status="parsed",
        created_by="user",
    )
    db.add(rule)
    db.add(AuditLog(actor="user", action="rule_created", entity_type="rule", entity_id=rule_id, details={"type": body.type, "name": body.name}))
    db.commit()
    db.refresh(rule)
    return _serialize_rule(rule)


@router.put("/{rule_id}", dependencies=[Depends(require_api_key)])
def update_rule(rule_id: str, body: RuleUpdate, db: Session = Depends(get_db)):
    rule = db.get(Rule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail={"error": "Rule not found.", "fields": []})

    if rule.is_mandatory and rule.authority_type == "government":
        raise HTTPException(
            status_code=403,
            detail={"error": "Mandatory legal/government rules are read-only.", "fields": []},
        )

    if rule.is_mandatory and body.is_active is False:
        raise HTTPException(
            status_code=403,
            detail={"error": "Mandatory rules cannot be deactivated.", "fields": []},
        )

    new_w = body.thr_warning if body.thr_warning is not None else rule.thr_warning
    new_h = body.thr_high if body.thr_high is not None else rule.thr_high
    new_c = body.thr_critical if body.thr_critical is not None else rule.thr_critical
    if rule.direction and new_w is not None and new_h is not None and new_c is not None:
        _validate_threshold_order(rule.direction, new_w, new_h, new_c)

    if rule.is_mandatory:
        # Mandatory internal rules: thresholds & priority boost editable only
        rule.thr_warning = new_w
        rule.thr_high = new_h
        rule.thr_critical = new_c
        if body.priority_boost is not None:
            rule.priority_boost = body.priority_boost
    else:
        if body.name is not None:
            rule.name = body.name.strip()
        if body.category is not None:
            rule.category = body.category.strip()
        rule.thr_warning = new_w
        rule.thr_high = new_h
        rule.thr_critical = new_c
        if body.message_template is not None:
            rule.message_template = body.message_template
        if body.corrective_action is not None:
            rule.corrective_action = body.corrective_action
        if body.priority_boost is not None:
            rule.priority_boost = body.priority_boost
        if body.is_active is not None:
            rule.is_active = body.is_active

    db.add(AuditLog(actor="user", action="rule_updated", entity_type="rule", entity_id=rule_id, details={"thr_warning": new_w, "thr_high": new_h, "thr_critical": new_c}))
    db.commit()
    db.refresh(rule)
    return _serialize_rule(rule)


@router.post("/{rule_id}/reset", dependencies=[Depends(require_api_key)])
def reset_rule_thresholds(rule_id: str, db: Session = Depends(get_db)):
    rule = db.get(Rule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail={"error": "Rule not found.", "fields": []})
    assump = db.query(RuleAssumption).filter(RuleAssumption.rule_id == rule_id).first()
    if not assump or assump.default_thr_warning is None:
        raise HTTPException(status_code=400, detail={"error": "No default assumption stored for this rule.", "fields": []})

    rule.thr_warning = assump.default_thr_warning
    rule.thr_high = assump.default_thr_high
    rule.thr_critical = assump.default_thr_critical
    rule.priority_boost = 0
    db.commit()
    db.refresh(rule)
    return _serialize_rule(rule)


@router.delete("/{rule_id}", dependencies=[Depends(require_api_key)])
def delete_rule(rule_id: str, db: Session = Depends(get_db)):
    rule = db.get(Rule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail={"error": "Rule not found.", "fields": []})
    if rule.is_mandatory:
        raise HTTPException(
            status_code=403,
            detail={"error": "Mandatory rules from the rule book cannot be deleted.", "fields": []},
        )
    db.delete(rule)
    db.add(AuditLog(actor="user", action="rule_deleted", entity_type="rule", entity_id=rule_id))
    db.commit()
    return {"deleted": True, "rule_id": rule_id}
