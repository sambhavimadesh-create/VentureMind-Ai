# VentureMind AI — Startup Validation, Market Simulation & Live Business Alert Platform

VentureMind AI is a full-stack startup validation platform built for **Track: FinTech & Business Innovation (PS-FIN-02)**. It combines a database-driven **Business Rules Engine (BRE)**, a vectorised **10,000-path Monte Carlo simulation engine**, and a **two-laptop live entry & alert architecture**.

## Architecture

- **Backend (`backend/`)**: Python 3.11+, FastAPI, SQLAlchemy 2, PyMySQL, NumPy, pandas, openpyxl, SMTP (`smtplib`).
- **Database (`db/schema.sql`)**: MySQL 8 (`InnoDB`, `utf8mb4`) storing companies, setup cards, business entries, derived metrics, 282 imported rules, simulation runs, alerts, and settings.
- **Frontend (`frontend/`)**: React + Vite + TypeScript + Tailwind CSS + Lucide Icons + Recharts.
  - `/` — Master Dashboard, Company Setup, Simulation Centre (with Company Map & collapsed-by-default AI Suggestions), Alerts, Reports, Settings & Rule Book.
  - `/entry` — Standalone schema-driven Input Form for Laptop A over the LAN.
- **Single-port deployment**: FastAPI serves both `/api/*` and the built React SPA on port `8000`.

## Quick Start

See **[INSTRUCTIONS.md](./INSTRUCTIONS.md)** for a complete beginner-friendly step-by-step guide (Database → Backend → Frontend → Two-Laptop Demo → Email).

```bash
# 1. Import rulebook (282 rules) & seed QuickBite demo company
cd backend
python scripts/import_rulebook.py
python scripts/seed_demo.py

# 2. Build frontend
cd ../frontend
npm install
npm run build

# 3. Start unified server on port 8000
cd ../backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000` (Master Dashboard) and `http://localhost:8000/entry` (Entry Form).
