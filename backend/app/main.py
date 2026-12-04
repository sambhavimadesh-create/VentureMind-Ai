"""VentureMind AI — FastAPI entrypoint serving APIs and the production React SPA."""
import json
from pathlib import Path
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import CONFIG_DIR, PROJECT_ROOT, settings
from .database import get_db, init_db
from .models import AuditLog, Company
from .routers import ai, alerts, companies, entries, rules, settings as settings_router, simulation

app = FastAPI(
    title="VentureMind AI API",
    description="Startup Validation, Market Simulation & Live Business Rules Engine",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        return JSONResponse(status_code=503, content={"status": "error", "db": False, "detail": str(exc)})
    company_count = db.query(Company).count()
    return {"status": "ok", "db": db_ok, "companies": company_count}


@app.get("/api/public-config")
def public_config():
    """Provides client configuration for the standalone LAN /entry form and SPA."""
    return {
        "api_key": settings.api_key,
        "app_name": "VentureMind AI",
    }


@app.get("/api/form-schema")
def get_form_schema():
    with open(CONFIG_DIR / "form_schema.json", "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/api/audit-log")
def get_audit_log(limit: int = 30, db: Session = Depends(get_db)):
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 100)).all()
    return [
        {
            "id": r.id,
            "actor": r.actor,
            "action": r.action,
            "entity_type": r.entity_type,
            "entity_id": r.entity_id,
            "details": r.details,
            "created_at": r.created_at,
        }
        for r in rows
    ]


app.include_router(companies.router, prefix="/api")
app.include_router(entries.router, prefix="/api")
app.include_router(simulation.router, prefix="/api")
app.include_router(rules.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")
app.include_router(settings_router.router, prefix="/api")
app.include_router(ai.router, prefix="/api")

# Serve production React build on port 8000 if present
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(request: Request, full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"error": "API endpoint not found"})
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
