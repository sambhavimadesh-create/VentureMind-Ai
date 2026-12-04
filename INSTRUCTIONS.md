# VentureMind AI — Beginner-Friendly Setup, Run & Demo Guide

Welcome! This guide walks you step-by-step from a fresh laptop to a working two-laptop hackathon demo. Every command is shown in a code block with what you should see afterward.

---

## Phase 0 — Before You Start

### How the Pieces Connect
```
[Laptop A: Browser]  ──(Wi-Fi / Hotspot: http://<Laptop-B-IP>:8000/entry)──┐
                                                                           ▼
[Laptop B: Browser]  ──(http://localhost:8000)──▶ [FastAPI Backend :8000] ◀┘
                                                          │
                                       ┌──────────────────┼──────────────────┐
                                       ▼                  ▼                  ▼
                                [MySQL 8 Database]  [Monte Carlo + BRE]  [SMTP Email]
```

- **API (Application Programming Interface):** The bridge (`/api/...`) where the frontend sends and receives JSON data.
- **Port:** A doorway number on your computer. VentureMind runs everything on **port `8000`**.
- **Virtual Environment (`venv`):** An isolated folder for Python libraries so projects do not clash.
- **`.env` file:** A private settings file holding passwords and database URLs (never commit `.env` to Git).
- **CORS:** Security rule controlling which browser addresses can talk to the backend.

### Install & Verify Required Tools

1. **Python 3.11+** — [python.org](https://www.python.org/downloads/) (check "Add Python to PATH" on Windows)
2. **Node.js 20+** — [nodejs.org](https://nodejs.org/)
3. **MySQL 8** — [dev.mysql.com/downloads/installer](https://dev.mysql.com/downloads/installer/) (remember the `root` password you choose!)
4. **Git** — [git-scm.com](https://git-scm.com/)
5. **VS Code** — [code.visualstudio.com](https://code.visualstudio.com/)

Verify versions in your terminal:

```bash
python --version
node --version
npm --version
mysql --version
git --version
```

You should see Python `3.11+`, Node `20+`, npm `10+`, MySQL `8.0+`, and Git `2+`.

---

## Phase 1 — Database (MySQL 8)

1. Start the MySQL 8 service:
   - **Windows:** Open *Services* → find `MySQL80` → click **Start** (or `net start MySQL80` in Administrator PowerShell).
   - **macOS:** `brew services start mysql`
   - **Linux:** `sudo systemctl start mysql`

2. Open a MySQL terminal and create the database and user:
   ```bash
   mysql -u root -p
   ```
   Inside the `mysql>` prompt, run:
   ```sql
   CREATE DATABASE IF NOT EXISTS venturemind CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER IF NOT EXISTS 'venturemind'@'localhost' IDENTIFIED BY 'venturemind';
   GRANT ALL PRIVILEGES ON venturemind.* TO 'venturemind'@'localhost';
   FLUSH PRIVILEGES;
   EXIT;
   ```

3. Load the schema (`db/schema.sql`) from inside the `venturemind/` folder:
   - **Windows (PowerShell):**
     ```powershell
     Get-Content db\schema.sql | mysql -u venturemind -pventuremind venturemind
     ```
   - **macOS/Linux:**
     ```bash
     mysql -u venturemind -pventuremind venturemind < db/schema.sql
     ```

4. Copy `.env.example` to `.env`:
   - **Windows:** `copy .env.example .env`
   - **macOS/Linux:** `cp .env.example .env`

5. Create a Python virtual environment and install backend packages (see Phase 2 steps 1–2), then run the rule book importer:
   ```bash
   python backend/scripts/import_rulebook.py
   ```
   **What you should see:**
   - `Total rules in DB: 282` (`common: 156`, `sector: 31`, `legal: 95`)
   - `Manual/unparseable rows: None`
   - `Coverage report: {"implemented_evaluable": 41, "advisory_legal": 95, ...}`

6. Verify in MySQL:
   ```sql
   USE venturemind;
   SELECT COUNT(*) FROM rules;
   SELECT type, COUNT(*) FROM rules GROUP BY type;
   SELECT COUNT(*) FROM rules WHERE is_mandatory = 1;
   ```
   You should see `282` total rules and `282` mandatory rules.

7. Seed the demo company (**QuickBite**, Team A, with 3 entries):
   ```bash
   python backend/scripts/seed_demo.py
   ```
   **What you should see:**
   `Seeded QuickBite (company_id=1) with 3 entries` — Entry 1 Healthy (`viability ~99.6`), Entry 2 Cost Pressure (`~89.0`), Entry 3 Bad Month (`~43.6`, ~32 alerts).

### Database Tables Explained
- `companies`: Startup profiles and active stage (`pre_launch` / `launched`).
- `company_setup`: The 6 setup cards JSON + completion percentage.
- `business_entries`: Periodic sales, demand, cost, and pricing submissions.
- `derived_metrics`: Normalised monthly financial metrics computed per entry.
- `sectors`: Imported industry profiles (`S30`, `S32`, `S33`, `S34`, `S38`).
- `rules`: All 282 rule book rules + any user-added government/company rules.
- `notification_templates`, `formulas`, `mc_variables`, `rule_assumptions`: Reference tables from Excel.
- `rule_evaluations`: Pass/breach/insufficient status for each rule per entry.
- `simulation_runs`: Monte Carlo results JSON, viability score, and run duration.
- `alerts`: Prioritised in-app and email alerts (`new`, `read`, `superseded`).
- `app_settings` & `audit_log`: App preferences and activity history.

### ✅ Checkpoint 1
`SELECT COUNT(*) FROM companies;` returns at least `1` (`QuickBite`), and `SELECT COUNT(*) FROM rules;` returns `282`.

**If something goes wrong:**
- *Access denied for user*: re-run the `GRANT ALL PRIVILEGES` SQL above or check `DATABASE_URL` in `.env`.
- *No MySQL installed yet?*: For offline quick testing, set `DATABASE_URL=sqlite:///./venturemind_local.db` in `.env` and run `import_rulebook.py` directly.

---

## Phase 2 — Backend (FastAPI)

### Folder Guide (`backend/`)
- `app/main.py`: Starts FastAPI, checks DB health, serves the frontend build.
- `app/routers/`: REST API endpoints (`companies`, `entries`, `simulation`, `rules`, `alerts`, `settings`, `ai`).
- `app/services/`: Core math (`calc.py`, `monte_carlo.py`, `rules_engine.py`, `scoring.py`, `alerts_service.py`, `email_service.py`, `prompt_builder.py`).
- `app/config/`: JSON files (`form_schema.json`, `field_mapping.json`, `implemented_rules.json`).

1. Create and activate the virtual environment inside `venturemind/backend`:
   - **Windows (PowerShell):**
     ```powershell
     cd backend
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
     *(If PowerShell blocks scripts, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.)*
   - **macOS/Linux:**
     ```bash
     cd backend
     python3 -m venv .venv
     source .venv/bin/activate
     ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Start the backend server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   **What you should see:** `Uvicorn running on http://127.0.0.1:8000`

4. Test endpoints:
   - Open `http://localhost:8000/docs` in your browser to see interactive Swagger API docs.
   - Or run in another terminal:
     ```bash
     curl http://localhost:8000/api/health
     curl http://localhost:8000/api/form-schema
     ```
   - Test submitting an entry via `POST /api/demo/entry`:
     ```bash
     curl -X POST "http://localhost:8000/api/demo/entry?team=Team%20B" -H "X-API-Key: venturemind-hackathon-key"
     ```

5. Run automated tests:
   ```bash
   pytest
   ```
   **What you should see:** All tests pass (`passed`).

### ✅ Checkpoint 2
`http://localhost:8000/api/health` returns `{"status":"ok","db":true,...}` and `pytest` passes 100%.

---

## Phase 3 — Frontend (React + Vite)

1. Open a terminal in `venturemind/frontend` and install packages:
   ```bash
   cd frontend
   npm install
   ```
   *(On Windows PowerShell if `npm.ps1` is blocked, use `npm.cmd install`.)*

2. **Development mode** (auto-reloads when editing UI files):
   ```bash
   npm run dev
   ```
   Open `http://localhost:5173`. (Keep backend running on port `8000`.)

3. **Production build** (served directly by FastAPI on port `8000` — required for two-laptop demo):
   ```bash
   npm run build
   ```
   Now restart or visit `http://localhost:8000` and `http://localhost:8000/entry`. Everything runs on a single port (`8000`)!

4. **Where to customise colours/fonts:** `frontend/tailwind.config.js` and `frontend/src/index.css`.

### ✅ Checkpoint 3
Visit `http://localhost:8000` (Master Dashboard) and `http://localhost:8000/entry` (Entry Form) with zero console errors in DevTools (`F12`).

---

## Phase 4 — Two-Laptop Network Connection

1. Connect **Laptop A** (Entry Laptop) and **Laptop B** (Master Laptop) to the **same phone hotspot** *(recommended at hackathon venues because college/public Wi-Fi often blocks device-to-device traffic)*.
2. Find **Laptop B's IP address**:
   - **Windows:** run `ipconfig` → look for `IPv4 Address` (e.g., `192.168.43.120`).
   - **macOS:** `ipconfig getifaddr en0`
   - **Linux:** `hostname -I`
3. Allow port `8000` through the firewall on Laptop B:
   - **Windows (Admin PowerShell):**
     ```powershell
     New-NetFirewallRule -DisplayName "VentureMind 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
     ```
4. Start the unified server on Laptop B bound to all network interfaces (`0.0.0.0`):
   ```bash
   cd backend
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
5. On **Laptop A**, open a browser and go to:
   `http://<LAPTOP-B-IP>:8000/entry`
6. Submit an entry on Laptop A and watch the toast & alert list update live on Laptop B within 3 seconds!

### Connection Troubleshooting Table
| Symptom | Fix |
|---|---|
| Laptop A times out | Check both laptops are on the same hotspot; run the Windows firewall rule for port `8000`. |
| `401 Unauthorized` on Laptop A | Enter the `API_KEY` from `.env` in the `/entry` footer ("Master API Key"). |
| CORS error in dev mode | Ensure `ALLOWED_ORIGINS=*` is in `.env` and restart uvicorn. |

### ✅ Checkpoint 4
Submitting an entry on Laptop A shows the new alert toast on Laptop B within 5 seconds without refreshing.

---

## Phase 5 — Email Setup (Gmail App Password / SMTP)

1. For Gmail: enable **2-Step Verification** on your Google account → go to **Security → App Passwords** → create an App Password for "Mail".
2. Edit `.env` on Laptop B:
   ```ini
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=youraddress@gmail.com
   SMTP_PASSWORD=your-16-char-app-password
   SMTP_FROM=youraddress@gmail.com
   ALERT_EMAIL_TO=recipient@gmail.com
   EMAIL_MIN_SEVERITY=HIGH
   ```
3. Test from terminal:
   ```bash
   python backend/scripts/send_test_email.py
   ```
   Or go to **Settings & Rule Book → Notifications → Send test email** in the UI.
4. **If venue Wi-Fi blocks port 587:** The app never crashes — it logs the error in Settings and continues showing live in-app alerts. Keep a screenshot of a working test email from earlier as backup!

---

## Phase 6 — Using the Product

1. **Create / Select Company:** Use the top header dropdown to switch to **QuickBite** or create a new company.
2. **Company Setup:** Open **Company Setup**, click cards, fill required fields (including **Company State**: Pre-launch / Launched), watch the level indicator fill and **Save** unlock.
3. **Simulation Centre:** Click **Run Simulation** from the Dashboard or sidebar. Verify the Company Map displays immediately, adjust sliders (Competitor Cut %, Supply Cost %, Capital), click **Run Simulation**, and review the P10/P50/P90 chart, Risk Gauge, Insights, and Sensitivity Tornado.
4. **Optional AI Suggestions:** Expand **AI Suggestions & Market Research** at the bottom-left → **Generate AI Prompt** → edit if desired → **Open ChatGPT** → or click **Explore Web References**.
5. **Rule Book Lock & Custom Rules:** Open **Settings & Rule Book** → verify mandatory rules have a lock icon and no delete button (API `DELETE` returns 403). Click **Add Rule**, create a **Government rule**, submit a matching entry, and see it rank higher than company/internal rules.

---

## Phase 7 — 5-Minute Demo Script

1. **(0:00–1:00) Master Dashboard & Multi-Company:** Show **QuickBite** KPIs, setup progress, and priority-sorted alerts. Point out the clean SaaS layout and live polling indicator.
2. **(1:00–2:30) Two-Laptop Live Entry:** On Laptop A (`/entry`), fill or load a stressed month (or omit optional fields to show `null` handling), click **Run Monte Carlo Simulation**. Switch to Laptop B — within 3 seconds, the live toast & new alerts appear!
3. **(2:30–4:00) Simulation Centre & Map:** Click **Run Simulation** → show the Company Map, Best/Expected/Worst forecast, Break-even/Payback month, Competitor Price Cut slider impact, and Sensitivity Tornado. Optionally expand **AI Suggestions** at bottom-left to show the generated prompt & web links.
4. **(4:00–5:00) Business Rules Engine Core:** Open **Settings & Rule Book** → show 282 imported rules, mandatory lock icon, advisory legal/GST source links, and add a live Government rule.
5. **Backup plan:** If hotspot/SMTP drops, open `http://localhost:8000/entry` in a second browser tab on Laptop B and demonstrate the live alert flow locally.

---

## Phase 8 — If the Problem Statement Changes

- **(a) Add/remove form fields:** Edit `backend/app/config/form_schema.json` and refresh `/entry`.
- **(b) Add a rule:** Use **Settings & Rule Book → Add Rule** in the UI, or add rows to `rulebook.xlsx` and re-run `import_rulebook.py`.
- **(c) Map a new Excel input:** Add the token mapping in `backend/app/config/field_mapping.json`.
- **(d) Change simulation defaults:** Edit defaults in `backend/app/services/monte_carlo.py` and `SimulationParams` in `schemas.py`.
- **(e) Re-run importer:** `python backend/scripts/import_rulebook.py` (safe to re-run; upserts without duplicates).

---

## Appendix

### Troubleshooting
- **MySQL won't start:** Check Windows Services (`MySQL80`) or port 3306 conflict (`netstat -ano | findstr 3306`).
- **Port 8000 already in use:** Stop previous `uvicorn` (`Ctrl+C`) or run on `--port 8001`.
- **Blank page on port 8000:** Run `npm run build` inside `frontend/` so `frontend/dist/` exists.
- **Module not found:** Ensure your Python `.venv` is activated (`(.venv)` in terminal prompt).

### Hackathon-Day Checklist
- [ ] Both laptops charged + power strips packed
- [ ] Phone hotspot tested for Laptop A ↔ Laptop B on port 8000
- [ ] `.env` backed up (do not commit to public GitHub)
- [ ] Database snapshot saved: `mysqldump -u venturemind -pventuremind venturemind > backup.sql`
- [ ] `import_rulebook.py` and `seed_demo.py` verified
- [ ] `pytest` passing
