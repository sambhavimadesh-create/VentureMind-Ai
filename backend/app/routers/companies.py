"""Company management and Company Setup cards router."""
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alert, AuditLog, BusinessEntry, Company, CompanySetup, SimulationRun
from ..schemas import CompanyCreate, CompanyUpdate, SetupCardUpdate
from ..security import require_api_key
from ..services.calc import INDUSTRY_TO_SECTOR
from ..services.setup_helper import (
    SETUP_CARDS_SPEC,
    compute_card_completion,
    compute_overall_progress,
)

router = APIRouter(prefix="/companies", tags=["companies"])


def _serialize_company(db: Session, comp: Company) -> dict[str, Any]:
    setups = db.query(CompanySetup).filter(CompanySetup.company_id == comp.id).all()
    pct_map = {s.card_key: s.completion_pct for s in setups}
    overall_pct, sim_ready = compute_overall_progress(pct_map)

    latest_entry = (
        db.query(BusinessEntry)
        .filter(BusinessEntry.company_id == comp.id)
        .order_by(BusinessEntry.id.desc())
        .first()
    )
    latest_sim = (
        db.query(SimulationRun)
        .filter(SimulationRun.company_id == comp.id)
        .order_by(SimulationRun.id.desc())
        .first()
    )
    open_alerts = (
        db.query(Alert)
        .filter(Alert.company_id == comp.id, Alert.status == "new")
        .count()
    )
    return {
        "id": comp.id,
        "name": comp.name,
        "team_code": comp.team_code,
        "industry": comp.industry,
        "sector_id": comp.sector_id,
        "location": comp.location,
        "company_state": comp.company_state,
        "setup_progress_pct": overall_pct,
        "simulation_ready": sim_ready,
        "open_alerts_count": open_alerts,
        "latest_entry_id": latest_entry.id if latest_entry else None,
        "latest_viability": latest_sim.viability if latest_sim else None,
        "created_at": comp.created_at,
        "updated_at": comp.updated_at,
    }


def get_setup_cards_dict(db: Session, company_id: int) -> dict[str, dict[str, Any]]:
    rows = db.query(CompanySetup).filter(CompanySetup.company_id == company_id).all()
    return {r.card_key: (r.data or {}) for r in rows}


@router.get("")
def list_companies(db: Session = Depends(get_db)):
    companies = db.query(Company).order_by(Company.id.asc()).all()
    return [_serialize_company(db, c) for c in companies]


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_api_key)])
def create_company(body: CompanyCreate, db: Session = Depends(get_db)):
    if body.team_code:
        existing_team = db.query(Company).filter(Company.team_code == body.team_code).first()
        if existing_team:
            raise HTTPException(
                status_code=400,
                detail={"error": f"Team '{body.team_code}' is already assigned to {existing_team.name}.", "fields": []},
            )

    sector_id = INDUSTRY_TO_SECTOR.get(body.industry or "")
    comp = Company(
        name=body.name.strip(),
        team_code=body.team_code,
        industry=body.industry,
        sector_id=sector_id,
        location=body.location,
        company_state=body.company_state,
    )
    db.add(comp)
    db.flush()

    card_data = {
        "name": comp.name,
        "industry": comp.industry,
        "location": comp.location,
        "company_state": comp.company_state,
    }
    pct = compute_card_completion("company_details", card_data)
    db.add(CompanySetup(company_id=comp.id, card_key="company_details", data=card_data, completion_pct=pct))
    db.add(AuditLog(actor="user", action="company_created", entity_type="company", entity_id=str(comp.id), details={"name": comp.name}))
    db.commit()
    db.refresh(comp)
    return _serialize_company(db, comp)


@router.get("/{company_id}")
def get_company(company_id: int, db: Session = Depends(get_db)):
    comp = db.get(Company, company_id)
    if not comp:
        raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})
    return _serialize_company(db, comp)


@router.put("/{company_id}", dependencies=[Depends(require_api_key)])
def update_company(company_id: int, body: CompanyUpdate, db: Session = Depends(get_db)):
    comp = db.get(Company, company_id)
    if not comp:
        raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})
    if body.name is not None:
        comp.name = body.name.strip()
    if body.team_code is not None:
        comp.team_code = body.team_code
    if body.industry is not None:
        comp.industry = body.industry
        comp.sector_id = INDUSTRY_TO_SECTOR.get(body.industry)
    if body.location is not None:
        comp.location = body.location
    if body.company_state is not None:
        comp.company_state = body.company_state

    # Sync company_details card
    cd = (
        db.query(CompanySetup)
        .filter(CompanySetup.company_id == company_id, CompanySetup.card_key == "company_details")
        .first()
    )
    if cd:
        merged = dict(cd.data or {})
        merged.update({
            "name": comp.name,
            "industry": comp.industry,
            "location": comp.location,
            "company_state": comp.company_state,
        })
        cd.data = merged
        cd.completion_pct = compute_card_completion("company_details", merged)

    db.commit()
    db.refresh(comp)
    return _serialize_company(db, comp)


@router.get("/{company_id}/setup")
def get_company_setup(company_id: int, db: Session = Depends(get_db)):
    comp = db.get(Company, company_id)
    if not comp:
        raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})

    rows = db.query(CompanySetup).filter(CompanySetup.company_id == company_id).all()
    by_key = {r.card_key: r for r in rows}

    cards = []
    pct_map = {}
    for key, spec in SETUP_CARDS_SPEC.items():
        row = by_key.get(key)
        data = row.data if row else {}
        if key == "company_details" and not data:
            data = {
                "name": comp.name,
                "industry": comp.industry,
                "location": comp.location,
                "company_state": comp.company_state,
            }
        pct = compute_card_completion(key, data)
        pct_map[key] = pct
        cards.append({
            "card_key": key,
            "title": spec["title"],
            "description": spec["description"],
            "required_fields": spec["required"],
            "data": data,
            "completion_pct": pct,
            "status": "Completed" if pct >= 100.0 else "Details Pending",
        })

    overall_pct, sim_ready = compute_overall_progress(pct_map)
    return {
        "company_id": company_id,
        "company_name": comp.name,
        "company_state": comp.company_state,
        "overall_progress_pct": overall_pct,
        "simulation_ready": sim_ready,
        "cards": cards,
    }


@router.put("/{company_id}/setup", dependencies=[Depends(require_api_key)])
def update_company_setup(company_id: int, body: SetupCardUpdate, db: Session = Depends(get_db)):
    comp = db.get(Company, company_id)
    if not comp:
        raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})

    pct = compute_card_completion(body.card_key, body.data)
    row = (
        db.query(CompanySetup)
        .filter(CompanySetup.company_id == company_id, CompanySetup.card_key == body.card_key)
        .first()
    )
    if row:
        row.data = body.data
        row.completion_pct = pct
    else:
        row = CompanySetup(
            company_id=company_id,
            card_key=body.card_key,
            data=body.data,
            completion_pct=pct,
        )
        db.add(row)

    if body.card_key == "company_details":
        if body.data.get("name"):
            comp.name = str(body.data["name"]).strip()
        if body.data.get("industry"):
            comp.industry = str(body.data["industry"])
            comp.sector_id = INDUSTRY_TO_SECTOR.get(comp.industry)
        if body.data.get("location") is not None:
            comp.location = str(body.data["location"])
        if body.data.get("company_state") in ("pre_launch", "launched"):
            comp.company_state = body.data["company_state"]

    db.add(AuditLog(
        actor="user",
        action="setup_card_updated",
        entity_type="company",
        entity_id=str(company_id),
        details={"card_key": body.card_key, "completion_pct": pct},
    ))
    db.commit()
    return get_company_setup(company_id, db)
