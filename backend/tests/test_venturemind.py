"""Comprehensive pytest suite for VentureMind AI backend."""
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Use isolated test SQLite DB so tests never mutate dev DB
TEST_DB = BACKEND_DIR / "tests" / "test_venturemind.db"
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["API_KEY"] = "test-key-123"

from app.main import app  # noqa: E402
from app.services.calc import (  # noqa: E402
    build_metric_dictionary,
    clean_optional_payload,
    compute_entry_calculations,
    validate_entry_payload,
)
from app.services.monte_carlo import run_monte_carlo  # noqa: E402
from scripts.import_rulebook import import_rulebook, parse_thresholds  # noqa: E402


@pytest.fixture(scope="module")
def client():
    excel_path = BACKEND_DIR.parent / "data" / "rulebook.xlsx"
    import_rulebook(excel_path, ["S30", "S32", "S33", "S34", "S38"])
    with TestClient(app) as c:
        yield c
    if TEST_DB.exists():
        try:
            TEST_DB.unlink()
        except OSError:
            pass


HEADERS = {"X-API-Key": "test-key-123"}


def _base_entry():
    today = date.today()
    start = today - timedelta(days=29)
    return {
        "team": "Team B",
        "business_name": "TestRetail Store",
        "industry": "Retail",
        "period_type": "Monthly",
        "period_start": start.isoformat(),
        "period_end": today.isoformat(),
        "units_sold": 1000,
        "sales_revenue": 500000,
        "current_demand": 1100,
        "expected_demand": 1300,
        "fixed_costs": 120000,
        "variable_costs": 80000,
        "current_price": 500,
        "production_cost_per_unit": 220,
    }


def test_threshold_parser():
    w, h, c, unit, status = parse_thresholds("90 / 75 / 50 (%)")
    assert (w, h, c, unit, status) == (90.0, 75.0, 50.0, "%", "parsed")

    w2, h2, c2, unit2, status2 = parse_thresholds("3 / 0 / -5 (% per period)")
    assert (w2, h2, c2, status2) == (3.0, 0.0, -5.0, "parsed")
    assert unit2 == "% per period"


def test_validation_mandatory_and_optional_nulls():
    payload = _base_entry()
    payload["discount_pct"] = ""
    cleaned = clean_optional_payload(payload)
    assert cleaned["discount_pct"] is None

    errs, _ = validate_entry_payload(cleaned)
    assert errs == []

    # Missing required field
    bad = dict(cleaned)
    del bad["units_sold"]
    errs_bad, _ = validate_entry_payload(bad)
    assert any(e["field"] == "units_sold" for e in errs_bad)

    # Cancelled + returned > received
    bad_orders = dict(cleaned)
    bad_orders["orders_received"] = 100
    bad_orders["orders_cancelled"] = 60
    bad_orders["orders_returned"] = 50
    errs_orders, _ = validate_entry_payload(bad_orders)
    assert any(e["field"] == "orders_cancelled" for e in errs_orders)


def test_calculations_and_normalisation():
    payload = _base_entry()
    payload["period_type"] = "Daily"
    calc = compute_entry_calculations(payload)
    assert calc["avg_selling_price"] == 500.0
    assert calc["total_expenses"] == 200000.0
    assert calc["estimated_profit"] == 300000.0

    derived = build_metric_dictionary(payload, {})
    assert derived["normalisation_factor"] == 30.0
    assert derived["gross_revenue"] == 500000.0 * 30.0


def test_monte_carlo_reproducibility_and_ordering():
    entry = _base_entry()
    setup = {
        "financial_details": {"initial_capital": 1000000, "funding": 0, "startup_cost": 500000},
        "operations": {"production_capacity": 2000},
        "market_research": {"competitors": [{"name": "CompA", "avg_price": 480}]},
    }
    p1 = {"horizon_months": 36, "num_runs": 1000, "random_seed": 123, "competitor_cut_pct": 0}
    r1 = run_monte_carlo(entry, setup, p1, include_sensitivity=False)
    r2 = run_monte_carlo(entry, setup, p1, include_sensitivity=False)
    assert r1["expected_revenue"] == r2["expected_revenue"]
    assert r1["duration_ms"] < 5000

    for pt in r1["forecast_series"]:
        assert pt["worst_revenue"] <= pt["expected_revenue"] <= pt["best_revenue"]

    # Competitor price cut lowers expected revenue
    p_cut = {"horizon_months": 36, "num_runs": 1000, "random_seed": 123, "competitor_cut_pct": 25}
    r_cut = run_monte_carlo(entry, setup, p_cut, include_sensitivity=False)
    assert r_cut["expected_revenue"] < r1["expected_revenue"]


def test_api_flow_rules_mandatory_lock_and_isolation(client: TestClient):
    # Health
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["db"] is True

    # Rulebook loaded >= 150 rules and idempotent
    cov = client.get("/api/rules/coverage").json()
    assert cov["total_rules"] >= 150
    assert cov["implemented_evaluable"] >= 25

    # Mandatory rule cannot be deleted
    del_resp = client.delete("/api/rules/CMN-FIN-003", headers=HEADERS)
    assert del_resp.status_code == 403

    # Add custom government rule
    add_resp = client.post(
        "/api/rules",
        headers=HEADERS,
        json={
            "name": "Minimum Net Margin Policy",
            "type": "government",
            "category": "Financial Management",
            "input_metric": "net_margin_pct",
            "direction": "min",
            "thr_warning": 70,
            "thr_high": 65,
            "thr_critical": 50,
            "message_template": "[{severity}] Margin low: {actual}%",
            "corrective_action": "Reduce overheads",
            "priority_boost": 2,
        },
    )
    assert add_resp.status_code == 201
    custom_id = add_resp.json()["rule_id"]

    # Submit entry with ONLY required fields (optional omitted)
    entry_resp = client.post("/api/entries?run_simulation=true", headers=HEADERS, json=_base_entry())
    assert entry_resp.status_code == 200
    edata = entry_resp.json()
    assert edata["company_id"] > 0
    assert edata["simulation_id"] is not None
    assert any(a["rule_id"] == custom_id and a["authority_type"] == "government" for a in edata["alerts"])

    # Clean up custom rule works (403 was only for mandatory)
    del_custom = client.delete(f"/api/rules/{custom_id}", headers=HEADERS)
    assert del_custom.status_code == 200

    # AI prompt & web links
    cid = edata["company_id"]
    p_resp = client.post("/api/ai/prompt", headers=HEADERS, json={"company_id": cid})
    assert p_resp.status_code == 200
    assert len(p_resp.json()["prompt"]) <= 3500

    w_resp = client.get(f"/api/ai/web-references?company_id={cid}")
    assert w_resp.status_code == 200
    assert len(w_resp.json()["links"]) == 6

    # Simulation history & direct simulation run
    sim_post = client.post(
        "/api/simulations",
        headers=HEADERS,
        json={"company_id": cid, "params": {"horizon_months": 24, "num_runs": 1000, "random_seed": 99}},
    )
    assert sim_post.status_code == 200
    sim_hist = client.get(f"/api/companies/{cid}/simulations")
    assert sim_hist.status_code == 200
    assert len(sim_hist.json()) >= 2

    # Company setup update & progress calculation
    setup_put = client.put(
        f"/api/companies/{cid}/setup",
        headers=HEADERS,
        json={
            "card_key": "financial_details",
            "data": {
                "initial_capital": 500000,
                "startup_cost": 250000,
                "marketing_budget": 20000,
                "monthly_expenses": 100000,
            },
        },
    )
    assert setup_put.status_code == 200
    assert setup_put.json()["cards"][1]["completion_pct"] == 100.0

    # Alerts list & mark read
    al_list = client.get(f"/api/alerts?company_id={cid}").json()
    assert len(al_list) > 0
    read_resp = client.post(f"/api/alerts/{al_list[0]['id']}/read", headers=HEADERS)
    assert read_resp.status_code == 200
    assert read_resp.json()["status"] == "read"

    # Settings read & update
    set_get = client.get("/api/settings")
    assert set_get.status_code == 200
    set_put = client.put("/api/settings", headers=HEADERS, json={"email_min_severity": "CRITICAL"})
    assert set_put.status_code == 200
    assert set_put.json()["email_min_severity"] == "CRITICAL"
