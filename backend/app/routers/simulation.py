"""Monte Carlo simulation router."""
from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import BusinessEntry, Company, SimulationRun
from ..schemas import SimulationRequest
from ..security import require_api_key
from ..services.calc import build_metric_dictionary
from ..services.monte_carlo import run_monte_carlo
from ..services.rules_engine import evaluate_rules_for_entry
from ..services.scoring import compute_viability_and_risk
from .companies import get_setup_cards_dict

router = APIRouter(tags=["simulations"])


def _serialize_sim(sim: SimulationRun) -> dict[str, Any]:
    return {
        "id": sim.id,
        "company_id": sim.company_id,
        "entry_id": sim.entry_id,
        "params": sim.params,
        "results": sim.results,
        "viability": sim.viability,
        "duration_ms": sim.duration_ms,
        "created_at": sim.created_at,
    }


@router.post("/simulations", dependencies=[Depends(require_api_key)])
def create_simulation(req: SimulationRequest, db: Session = Depends(get_db)):
    comp = db.get(Company, req.company_id)
    if not comp:
        raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})

    setup_cards = get_setup_cards_dict(db, comp.id)

    entry = None
    if req.entry_id:
        entry = db.get(BusinessEntry, req.entry_id)
        if entry and entry.company_id != comp.id:
            entry = None
    if entry is None:
        entry = (
            db.query(BusinessEntry)
            .filter(BusinessEntry.company_id == comp.id)
            .order_by(BusinessEntry.id.desc())
            .first()
        )

    if entry and entry.payload:
        entry_payload = dict(entry.payload)
    else:
        # Build synthetic baseline from company setup if no entry submitted yet
        fin = setup_cards.get("financial_details", {})
        ops = setup_cards.get("operations", {})
        mkt = setup_cards.get("market_research", {})
        inv = setup_cards.get("inventory", {})
        daily_orders = float(ops.get("daily_orders") or 20)
        aov = float(mkt.get("average_order_value") or 300)
        unit_cost = float(inv.get("unit_cost") or aov * 0.5)
        units = int(daily_orders * 30)
        entry_payload = {
            "team": comp.team_code or "Team A",
            "period_type": "Monthly",
            "units_sold": units,
            "sales_revenue": units * aov,
            "current_demand": units,
            "expected_demand": int(units * 1.15),
            "fixed_costs": float(fin.get("monthly_expenses") or 80000),
            "variable_costs": units * unit_cost * 0.25,
            "marketing_spend": float(fin.get("marketing_budget") or 15000),
            "current_price": aov,
            "production_cost_per_unit": unit_cost,
        }

    params_dict = req.params.model_dump()
    sim_results = run_monte_carlo(entry_payload, setup_cards, params_dict, include_sensitivity=True)

    derived = build_metric_dictionary(entry_payload, setup_cards)
    if entry is not None:
        evaluations = evaluate_rules_for_entry(
            db=db,
            company_id=comp.id,
            entry_id=entry.id,
            sector_id=comp.sector_id,
            metrics=derived,
            sim_results=sim_results,
        )
    else:
        evaluations = []

    scoring = compute_viability_and_risk(evaluations, sim_results)
    sim_results["scoring"] = scoring

    sim = SimulationRun(
        company_id=comp.id,
        entry_id=entry.id if entry else None,
        params=params_dict,
        results=sim_results,
        viability=scoring["viability_score"],
        duration_ms=sim_results.get("duration_ms", 0),
    )
    db.add(sim)
    db.commit()
    db.refresh(sim)
    return _serialize_sim(sim)


@router.get("/simulations/{sim_id}")
def get_simulation(sim_id: int, db: Session = Depends(get_db)):
    sim = db.get(SimulationRun, sim_id)
    if not sim:
        raise HTTPException(status_code=404, detail={"error": "Simulation not found.", "fields": []})
    return _serialize_sim(sim)


@router.get("/companies/{company_id}/simulations")
def list_company_simulations(company_id: int, db: Session = Depends(get_db)):
    comp = db.get(Company, company_id)
    if not comp:
        raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})
    sims = (
        db.query(SimulationRun)
        .filter(SimulationRun.company_id == company_id)
        .order_by(SimulationRun.id.desc())
        .limit(25)
        .all()
    )
    return [_serialize_sim(s) for s in sims]


@router.get("/companies/{company_id}/simulations/latest")
def get_latest_simulation(company_id: int, db: Session = Depends(get_db)):
    comp = db.get(Company, company_id)
    if not comp:
        raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})
    sim = (
        db.query(SimulationRun)
        .filter(SimulationRun.company_id == company_id)
        .order_by(SimulationRun.id.desc())
        .first()
    )
    if not sim:
        return None
    return _serialize_sim(sim)
