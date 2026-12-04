"""Company Setup cards definition, progress calculation, and simulation readiness."""
from typing import Any

SETUP_CARDS_SPEC = {
    "company_details": {
        "title": "Company Details",
        "description": "Core business identity, sector, location, and launch stage.",
        "required": ["name", "industry", "location", "business_model", "company_state"],
    },
    "financial_details": {
        "title": "Financial Details",
        "description": "Initial capital, startup costs, funding, and monthly budgets.",
        "required": ["initial_capital", "startup_cost", "marketing_budget", "monthly_expenses"],
    },
    "market_research": {
        "title": "Market Research",
        "description": "Target audience, average order value, and competitor benchmarks.",
        "required": ["target_customers", "average_order_value", "competitors"],
    },
    "operations": {
        "title": "Operations",
        "description": "Daily order volume, monthly production capacity, and suppliers.",
        "required": ["daily_orders", "production_capacity"],
    },
    "inventory": {
        "title": "Inventory",
        "description": "Primary product stock levels, reorder thresholds, and unit cost.",
        "required": ["product_name", "available_stock", "reorder_level", "unit_cost"],
    },
    "team_attendance": {
        "title": "Team & Attendance",
        "description": "Current headcount, required roles, shifts, and attendance.",
        "required": ["total_employees", "required_employees"],
    },
}


def _is_filled(val: Any) -> bool:
    if val is None:
        return False
    if isinstance(val, str):
        return val.strip() != ""
    if isinstance(val, list):
        return len(val) > 0
    return True


def compute_card_completion(card_key: str, data: dict[str, Any]) -> float:
    spec = SETUP_CARDS_SPEC.get(card_key)
    if not spec:
        return 0.0
    req = spec["required"]
    if not req:
        return 100.0
    filled = 0
    for field in req:
        val = data.get(field)
        if field == "competitors":
            if isinstance(val, list) and any(isinstance(c, dict) and c.get("name") and c.get("avg_price") is not None for c in val):
                filled += 1
        elif _is_filled(val):
            filled += 1
    return round((filled / len(req)) * 100.0, 1)


def compute_overall_progress(cards_map: dict[str, float]) -> tuple[float, bool]:
    """Return (overall_pct, simulation_ready).

    Simulation is unlocked when Company Details and Financial Details are 100%.
    """
    all_keys = list(SETUP_CARDS_SPEC.keys())
    total = sum(cards_map.get(k, 0.0) for k in all_keys)
    overall = round(total / len(all_keys), 1)
    sim_ready = (cards_map.get("company_details", 0.0) >= 100.0) and (
        cards_map.get("financial_details", 0.0) >= 100.0
    )
    return overall, sim_ready
