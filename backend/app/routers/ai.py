"""AI guidance prompt builder & Google web reference links router (Section 11)."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alert, BusinessEntry, Company, SimulationRun
from ..schemas import AIPromptRequest
from ..security import require_api_key
from ..services.prompt_builder import build_ai_prompt, build_web_references
from .companies import get_setup_cards_dict

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/prompt", dependencies=[Depends(require_api_key)])
def generate_prompt(req: AIPromptRequest, db: Session = Depends(get_db)):
    comp = db.get(Company, req.company_id)
    if not comp:
        raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})

    setup_cards = get_setup_cards_dict(db, comp.id)
    cd = setup_cards.get("company_details", {})
    mr = setup_cards.get("market_research", {})

    sim = None
    if req.simulation_id:
        sim = db.get(SimulationRun, req.simulation_id)
    if sim is None:
        sim = (
            db.query(SimulationRun)
            .filter(SimulationRun.company_id == comp.id)
            .order_by(SimulationRun.id.desc())
            .first()
        )

    entry = (
        db.query(BusinessEntry)
        .filter(BusinessEntry.company_id == comp.id)
        .order_by(BusinessEntry.id.desc())
        .first()
    )

    alerts = (
        db.query(Alert)
        .filter(Alert.company_id == comp.id, Alert.status.in_(["new", "read"]))
        .order_by(Alert.priority_score.desc(), Alert.id.desc())
        .limit(5)
        .all()
    )

    prompt = build_ai_prompt(
        company_name=comp.name,
        industry=comp.industry or cd.get("industry") or "",
        location=comp.location or cd.get("location") or "India",
        target_customers=mr.get("target_customers") or cd.get("target_customers") or "",
        entry_payload=entry.payload if entry else None,
        sim_results=sim.results if sim else None,
        viability_score=sim.viability if sim else None,
        top_alerts=[
            {
                "severity": a.severity,
                "title": a.title,
                "message": a.message,
                "corrective_action": a.corrective_action,
            }
            for a in alerts
        ],
    )
    return {"prompt": prompt, "length": len(prompt)}


@router.get("/web-references")
def get_web_references(company_id: int = Query(...), db: Session = Depends(get_db)):
    comp = db.get(Company, company_id)
    if not comp:
        raise HTTPException(status_code=404, detail={"error": "Company not found.", "fields": []})

    setup_cards = get_setup_cards_dict(db, comp.id)
    cd = setup_cards.get("company_details", {})
    mr = setup_cards.get("market_research", {})
    comps_list = [c.get("name", "") for c in (mr.get("competitors") or []) if isinstance(c, dict) and c.get("name")]

    links = build_web_references(
        company_name=comp.name,
        industry=comp.industry or cd.get("industry") or "",
        location=comp.location or cd.get("location") or "India",
        product_desc=cd.get("product_description") or comp.name,
        competitors=comps_list,
    )
    return {"company_id": company_id, "links": links}
