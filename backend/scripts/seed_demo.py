"""Seed realistic demo data: QuickBite (Food & Beverage, Team A) with completed setup & 3 entries.

Usage:
    python scripts/seed_demo.py
"""
import sys
from datetime import date, timedelta
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal, init_db  # noqa: E402
from app.models import Company, CompanySetup  # noqa: E402
from app.routers.entries import process_entry_submission  # noqa: E402
from app.services.setup_helper import compute_card_completion  # noqa: E402


def seed_demo() -> None:
    init_db()
    db = SessionLocal()
    try:
        comp = db.query(Company).filter(Company.team_code == "Team A").first()
        if not comp:
            comp = Company(
                name="QuickBite",
                team_code="Team A",
                industry="Food & Beverage",
                sector_id="S34",
                location="Indiranagar, Bengaluru, Karnataka",
                company_state="launched",
            )
            db.add(comp)
            db.flush()
        else:
            comp.name = "QuickBite"
            comp.industry = "Food & Beverage"
            comp.sector_id = "S34"
            comp.location = "Indiranagar, Bengaluru, Karnataka"
            comp.company_state = "launched"

        cards = {
            "company_details": {
                "name": "QuickBite",
                "industry": "Food & Beverage",
                "location": "Indiranagar, Bengaluru, Karnataka",
                "business_model": "B2C",
                "company_state": "launched",
                "product_description": "Fresh cloud kitchen bowls, wraps, and cold-pressed beverages delivered in 25 minutes.",
                "target_customers": "Urban office professionals and college students in Bengaluru",
            },
            "financial_details": {
                "initial_capital": 1200000,
                "funding": 650000,
                "startup_cost": 750000,
                "marketing_budget": 60000,
                "monthly_expenses": 240000,
            },
            "market_research": {
                "target_customers": "Tech park professionals & young families (ages 21-38)",
                "average_order_value": 310,
                "target_market": "Bengaluru East & Central food delivery zones",
                "competitors": [
                    {"name": "FreshMenu", "avg_price": 290},
                    {"name": "EatFit", "avg_price": 275},
                ],
            },
            "operations": {
                "daily_orders": 95,
                "production_capacity": 3500,
                "suppliers": "Metro Cash & Carry, Local Fresh Farms",
                "delivery_capacity": "120 orders/day via in-house & aggregator fleet",
            },
            "inventory": {
                "product_name": "Signature Meal Bowls",
                "available_stock": 900,
                "reorder_level": 250,
                "unit_cost": 115,
            },
            "team_attendance": {
                "total_employees": 12,
                "required_employees": 12,
                "shifts": "2 shifts (10am-4pm, 4pm-11pm)",
                "attendance_pct": 94,
            },
        }

        for card_key, data in cards.items():
            pct = compute_card_completion(card_key, data)
            row = (
                db.query(CompanySetup)
                .filter(CompanySetup.company_id == comp.id, CompanySetup.card_key == card_key)
                .first()
            )
            if row:
                row.data = data
                row.completion_pct = pct
            else:
                db.add(CompanySetup(company_id=comp.id, card_key=card_key, data=data, completion_pct=pct))
        db.commit()

        today = date.today()
        # Entry 1: Healthy month (2 months ago)
        e1_end = today - timedelta(days=60)
        e1_start = e1_end - timedelta(days=29)
        r1 = process_entry_submission(
            db,
            {
                "team": "Team A",
                "business_name": "QuickBite",
                "industry": "Food & Beverage",
                "period_type": "Monthly",
                "period_start": e1_start.isoformat(),
                "period_end": e1_end.isoformat(),
                "units_sold": 3100,
                "sales_revenue": 961000,
                "orders_received": 3200,
                "orders_cancelled": 35,
                "orders_returned": 20,
                "discount_pct": 4,
                "revenue_online": 710000,
                "revenue_offline": 251000,
                "current_demand": 3200,
                "expected_demand": 3300,
                "new_customers": 620,
                "repeat_customers": 1480,
                "retention_rate_pct": 84,
                "complaints": 15,
                "satisfaction_score": 8.9,
                "raw_material_purchased_qty": 3250,
                "purchase_cost": 265000,
                "stock_wasted_qty": 55,
                "supplier_cost_change_pct": 2,
                "supplier_delay_days": 0,
                "fixed_costs": 175000,
                "salaries": 105000,
                "rent": 45000,
                "utilities": 15000,
                "maintenance": 10000,
                "variable_costs": 92000,
                "delivery_expenses": 54000,
                "packaging_costs": 38000,
                "marketing_spend": 58000,
                "current_price": 310,
                "production_cost_per_unit": 112,
                "competitor_avg_price": 290,
            },
            run_simulation=False,
            explicit_company_id=comp.id,
        )

        # Entry 2: Rising raw material cost & supplier delay (1 month ago)
        e2_end = today - timedelta(days=30)
        e2_start = e2_end - timedelta(days=29)
        r2 = process_entry_submission(
            db,
            {
                "team": "Team A",
                "business_name": "QuickBite",
                "industry": "Food & Beverage",
                "period_type": "Monthly",
                "period_start": e2_start.isoformat(),
                "period_end": e2_end.isoformat(),
                "units_sold": 2550,
                "sales_revenue": 765000,
                "orders_received": 2700,
                "orders_cancelled": 70,
                "orders_returned": 55,
                "discount_pct": 10,
                "revenue_online": 580000,
                "revenue_offline": 185000,
                "current_demand": 2700,
                "expected_demand": 3100,
                "new_customers": 410,
                "repeat_customers": 1150,
                "retention_rate_pct": 74,
                "complaints": 48,
                "satisfaction_score": 7.6,
                "raw_material_purchased_qty": 2800,
                "purchase_cost": 295000,
                "stock_wasted_qty": 140,
                "supplier_cost_change_pct": 14,
                "supplier_delay_days": 4,
                "fixed_costs": 210000,
                "salaries": 125000,
                "rent": 55000,
                "utilities": 20000,
                "maintenance": 10000,
                "variable_costs": 98000,
                "delivery_expenses": 58000,
                "packaging_costs": 40000,
                "marketing_spend": 75000,
                "current_price": 300,
                "production_cost_per_unit": 158,
                "competitor_avg_price": 275,
            },
            run_simulation=False,
            explicit_company_id=comp.id,
        )

        # Entry 3: Bad month (dramatic alerts + lower viability score + full simulation)
        e3_end = today
        e3_start = today - timedelta(days=29)
        r3 = process_entry_submission(
            db,
            {
                "team": "Team A",
                "business_name": "QuickBite",
                "industry": "Food & Beverage",
                "period_type": "Monthly",
                "period_start": e3_start.isoformat(),
                "period_end": e3_end.isoformat(),
                "units_sold": 1480,
                "sales_revenue": 429200,
                "orders_received": 1700,
                "orders_cancelled": 120,
                "orders_returned": 90,
                "discount_pct": 19,
                "revenue_online": 340000,
                "revenue_offline": 89200,
                "current_demand": 1700,
                "expected_demand": 3000,
                "new_customers": 190,
                "repeat_customers": 620,
                "retention_rate_pct": 56,
                "complaints": 110,
                "satisfaction_score": 5.8,
                "raw_material_purchased_qty": 2000,
                "purchase_cost": 265000,
                "stock_wasted_qty": 240,
                "supplier_cost_change_pct": 24,
                "supplier_delay_days": 6,
                "fixed_costs": 285000,
                "salaries": 165000,
                "rent": 80000,
                "utilities": 28000,
                "maintenance": 12000,
                "variable_costs": 115000,
                "delivery_expenses": 72000,
                "packaging_costs": 43000,
                "marketing_spend": 105000,
                "current_price": 290,
                "production_cost_per_unit": 225,
                "proposed_price": 325,
                "competitor_avg_price": 225,
            },
            run_simulation=True,
            explicit_company_id=comp.id,
        )

        print(f"Seeded QuickBite (company_id={comp.id}) with 3 entries:")
        print(f"  Entry 1 (Healthy): id={r1['entry_id']}, viability={r1['viability']}, alerts={len(r1['alerts'])}")
        print(f"  Entry 2 (Cost Pressure): id={r2['entry_id']}, viability={r2['viability']}, alerts={len(r2['alerts'])}")
        print(f"  Entry 3 (Bad Month + Sim): id={r3['entry_id']}, sim_id={r3['simulation_id']}, viability={r3['viability']}, alerts={len(r3['alerts'])}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo()
