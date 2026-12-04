"""Business entries router: validation, rules evaluation, optional simulation, and alert emails."""
from datetime import date, timedelta
from typing import Any, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    AuditLog,
    BusinessEntry,
    Company,
    CompanySetup,
    DerivedMetric,
    SimulationRun,
)
from ..security import require_api_key
from ..services.alerts_service import create_alerts_from_evaluations
from ..services.calc import (
    INDUSTRY_TO_SECTOR,
    PERIOD_FACTORS,
    build_metric_dictionary,
    clean_optional_payload,
    compute_entry_calculations,
    validate_entry_payload,
)
from ..services.email_service import send_entry_summary_email
from ..services.monte_carlo import run_monte_carlo
from ..services.rules_engine import evaluate_rules_for_entry
from ..services.scoring import compute_viability_and_risk
from ..services.setup_helper import compute_card_completion
from .companies import get_setup_cards_dict

router = APIRouter(tags=["entries"])


def _resolve_or_create_company(db: Session, team: str, payload: dict[str, Any]) -> Company:
    comp = db.query(Company).filter(Company.team_code == team).first()
    if comp:
        # Update industry/name only if company had placeholder name and user supplied one
        if payload.get("industry") and not comp.industry:
            comp.industry = payload["industry"]
            comp.sector_id = INDUSTRY_TO_SECTOR.get(comp.industry)
        return comp

    ind = payload.get("industry") or "Food & Beverage"
    name = (payload.get("business_name") or "").strip() or f"{team} Venture"
    comp = Company(
        name=name,
        team_code=team,
        industry=ind,
        sector_id=INDUSTRY_TO_SECTOR.get(ind),
        location="Bengaluru, India",
        company_state="launched",
    )
    db.add(comp)
    db.flush()

    cd = {
        "name": comp.name,
        "industry": comp.industry,
        "location": comp.location,
        "business_model": "B2C",
        "company_state": "launched",
    }
    db.add(CompanySetup(
        company_id=comp.id,
        card_key="company_details",
        data=cd,
        completion_pct=compute_card_completion("company_details", cd),
    ))
    return comp


def process_entry_submission(
    db: Session,
    raw_payload: dict[str, Any],
    run_simulation: bool = True,
    background_tasks: Optional[BackgroundTasks] = None,
    explicit_company_id: Optional[int] = None,
) -> dict[str, Any]:
    cleaned = clean_optional_payload(raw_payload)
    errors, warnings = validate_entry_payload(cleaned)
    if errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "Validation failed. Please fix the highlighted fields.", "fields": errors},
        )

    team = str(cleaned["team"])
    if explicit_company_id is not None:
        comp = db.get(Company, explicit_company_id)
        if not comp:
            raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})
    else:
        comp = _resolve_or_create_company(db, team, cleaned)

    setup_cards = get_setup_cards_dict(db, comp.id)
    period_type = str(cleaned.get("period_type") or "Monthly")
    factor = PERIOD_FACTORS.get(period_type, 1.0)

    p_start = cleaned["period_start"]
    p_end = cleaned["period_end"]
    if isinstance(p_start, str):
        p_start = date.fromisoformat(p_start)
    if isinstance(p_end, str):
        p_end = date.fromisoformat(p_end)

    entry = BusinessEntry(
        company_id=comp.id,
        team=team,
        business_name=cleaned.get("business_name") or comp.name,
        industry=cleaned.get("industry") or comp.industry,
        period_type=period_type,
        period_start=p_start,
        period_end=p_end,
        normalisation_factor=factor,
        units_sold=int(cleaned["units_sold"]),
        sales_revenue=float(cleaned["sales_revenue"]),
        fixed_costs=float(cleaned["fixed_costs"]),
        variable_costs=float(cleaned["variable_costs"]),
        current_price=float(cleaned["current_price"]),
        production_cost_per_unit=float(cleaned["production_cost_per_unit"]),
        current_demand=int(cleaned["current_demand"]),
        expected_demand=int(cleaned["expected_demand"]),
        payload=cleaned,
    )
    db.add(entry)
    db.flush()

    calculated = compute_entry_calculations(cleaned)
    derived = build_metric_dictionary(cleaned, setup_cards)
    db.add(DerivedMetric(entry_id=entry.id, metrics=derived))

    sim_id: Optional[int] = None
    sim_results: Optional[dict[str, Any]] = None
    if run_simulation:
        sim_results = run_monte_carlo(cleaned, setup_cards, {"horizon_months": 36, "num_runs": 10000})

    evaluations = evaluate_rules_for_entry(
        db=db,
        company_id=comp.id,
        entry_id=entry.id,
        sector_id=comp.sector_id,
        metrics=derived,
        sim_results=sim_results,
    )
    scoring = compute_viability_and_risk(evaluations, sim_results)
    viability_score = scoring["viability_score"]

    if run_simulation and sim_results is not None:
        sim_results["scoring"] = scoring
        sim_row = SimulationRun(
            company_id=comp.id,
            entry_id=entry.id,
            params={"horizon_months": 36, "num_runs": 10000, "source": "entry_submit"},
            results=sim_results,
            viability=viability_score,
            duration_ms=sim_results.get("duration_ms", 0),
        )
        db.add(sim_row)
        db.flush()
        sim_id = sim_row.id

    alerts = create_alerts_from_evaluations(
        db=db,
        company_id=comp.id,
        entry_id=entry.id,
        simulation_id=sim_id,
        evaluations=evaluations,
    )

    db.add(AuditLog(
        actor=team,
        action="entry_submitted",
        entity_type="business_entry",
        entity_id=str(entry.id),
        details={"company_id": comp.id, "alerts_created": len(alerts), "viability": viability_score},
    ))
    db.commit()

    alert_ids = [a.id for a in alerts]
    if background_tasks is not None and alert_ids:
        background_tasks.add_task(send_entry_summary_email, comp.id, entry.id, viability_score, alert_ids)

    return {
        "entry_id": entry.id,
        "company_id": comp.id,
        "company_name": comp.name,
        "warnings": warnings,
        "calculated": calculated,
        "derived": derived,
        "simulation_id": sim_id,
        "viability": viability_score,
        "scoring": scoring,
        "alerts": [
            {
                "id": a.id,
                "rule_id": a.rule_id,
                "severity": a.severity,
                "title": a.title,
                "message": a.message,
                "corrective_action": a.corrective_action,
                "field_link": a.field_link,
                "authority_type": a.authority_type,
                "priority_score": a.priority_score,
                "status": a.status,
            }
            for a in alerts
        ],
    }


@router.post("/entries", dependencies=[Depends(require_api_key)])
def submit_entry(
    payload: dict[str, Any],
    background_tasks: BackgroundTasks,
    run_simulation: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    try:
        return process_entry_submission(db, payload, run_simulation=run_simulation, background_tasks=background_tasks)
    except HTTPException as exc:
        if exc.status_code == 422 and isinstance(exc.detail, dict):
            return JSONResponse(status_code=422, content=exc.detail)
        raise


@router.get("/entries")
def list_entries(
    company_id: Optional[int] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(BusinessEntry)
    if company_id is not None:
        q = q.filter(BusinessEntry.company_id == company_id)
    rows = q.order_by(BusinessEntry.id.desc()).limit(limit).all()
    out = []
    for r in rows:
        out.append({
            "id": r.id,
            "company_id": r.company_id,
            "team": r.team,
            "business_name": r.business_name,
            "industry": r.industry,
            "period_type": r.period_type,
            "period_start": r.period_start.isoformat(),
            "period_end": r.period_end.isoformat(),
            "normalisation_factor": r.normalisation_factor,
            "units_sold": r.units_sold,
            "sales_revenue": r.sales_revenue,
            "fixed_costs": r.fixed_costs,
            "variable_costs": r.variable_costs,
            "current_price": r.current_price,
            "production_cost_per_unit": r.production_cost_per_unit,
            "current_demand": r.current_demand,
            "expected_demand": r.expected_demand,
            "payload": r.payload,
            "calculated": compute_entry_calculations(r.payload or {}),
            "derived": r.derived.metrics if r.derived else {},
            "created_at": r.created_at,
        })
    return out


@router.post("/demo/entry", dependencies=[Depends(require_api_key)])
def submit_demo_entry(
    background_tasks: BackgroundTasks,
    team: str = Query(default="Team A"),
    scenario: str = Query(default="stress"),
    db: Session = Depends(get_db),
):
    """Submit a realistic built-in sample entry for quick live demos."""
    today = date.today()
    start = today - timedelta(days=29)
    if scenario == "healthy":
        sample = {
            "team": team,
            "business_name": "QuickBite Cloud Kitchen" if team == "Team A" else f"{team} Foods",
            "industry": "Food & Beverage",
            "period_type": "Monthly",
            "period_start": start.isoformat(),
            "period_end": today.isoformat(),
            "units_sold": 3200,
            "sales_revenue": 960000,
            "orders_received": 3300,
            "orders_cancelled": 40,
            "orders_returned": 25,
            "discount_pct": 4,
            "current_demand": 3300,
            "expected_demand": 3400,
            "new_customers": 650,
            "retention_rate_pct": 84,
            "complaints": 18,
            "satisfaction_score": 8.8,
            "raw_material_purchased_qty": 3400,
            "purchase_cost": 260000,
            "stock_wasted_qty": 65,
            "supplier_cost_change_pct": 2,
            "fixed_costs": 180000,
            "salaries": 110000,
            "rent": 45000,
            "utilities": 15000,
            "maintenance": 10000,
            "variable_costs": 95000,
            "delivery_expenses": 55000,
            "packaging_costs": 40000,
            "marketing_spend": 65000,
            "current_price": 300,
            "production_cost_per_unit": 110,
            "competitor_avg_price": 295,
        }
    else:
        sample = {
            "team": team,
            "business_name": "QuickBite Cloud Kitchen" if team == "Team A" else f"{team} Foods",
            "industry": "Food & Beverage",
            "period_type": "Monthly",
            "period_start": start.isoformat(),
            "period_end": today.isoformat(),
            "units_sold": 1450,
            "sales_revenue": 406000,
            "orders_received": 1620,
            "orders_cancelled": 95,
            "orders_returned": 75,
            "discount_pct": 18,
            "current_demand": 1600,
            "expected_demand": 2800,
            "new_customers": 180,
            "retention_rate_pct": 58,
            "complaints": 92,
            "satisfaction_score": 6.2,
            "raw_material_purchased_qty": 1900,
            "purchase_cost": 235000,
            "stock_wasted_qty": 195,
            "supplier_cost_change_pct": 16,
            "supplier_delay_days": 5,
            "fixed_costs": 265000,
            "salaries": 155000,
            "rent": 75000,
            "utilities": 25000,
            "maintenance": 10000,
            "variable_costs": 105000,
            "delivery_expenses": 65000,
            "packaging_costs": 40000,
            "marketing_spend": 95000,
            "current_price": 280,
            "production_cost_per_unit": 215,
            "competitor_avg_price": 225,
        }
    return process_entry_submission(db, sample, run_simulation=True, background_tasks=background_tasks)
