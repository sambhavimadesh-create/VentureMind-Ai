"""Viability score and four-indicator risk assessment (Section 8.5 & 8.6)."""
from collections import defaultdict
from typing import Any

CATEGORY_WEIGHTS = {
    "Cash": 0.20,
    "Financial": 0.18,
    "Sector-specific": 0.12,
    "Risk": 0.10,
    "Pricing": 0.08,
    "Cost": 0.08,
    "Operations": 0.07,
    "Marketing": 0.07,
    "Workforce": 0.05,
    "Inventory": 0.03,
    "Growth": 0.02,
}

EXCEL_CAT_TO_WEIGHT_KEY = {
    "Cash Flow and Survival": "Cash",
    "Financial Management": "Financial",
    "Sector-Specific": "Sector-specific",
    "Risk Management": "Risk",
    "Pricing and Revenue": "Pricing",
    "Cost and Expense": "Cost",
    "Operational Efficiency": "Operations",
    "Marketing and Customer": "Marketing",
    "Employee and Workforce": "Workforce",
    "Inventory and Resource": "Inventory",
    "Growth and Sustainability": "Growth",
}

SEVERITY_PENALTY = {
    "NORMAL": 0.0,
    "WARNING": 1.0,
    "HIGH": 3.0,
    "CRITICAL": 8.0,
}


def compute_viability_and_risk(
    evaluations: list[dict[str, Any]],
    sim_results: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute Viability Score (0-100) and 4 risk indicators from rule evaluations + simulation."""
    cat_penalties_raw: dict[str, list[float]] = defaultdict(list)

    eval_by_rule = {ev["rule_id"]: ev for ev in evaluations}

    for ev in evaluations:
        if ev.get("status") not in ("NORMAL", "WARNING", "HIGH", "CRITICAL"):
            continue
        sev = ev.get("severity") or "NORMAL"
        penalty = SEVERITY_PENALTY.get(sev, 0.0)
        cat_raw = ev.get("category") or "Financial Management"
        w_key = EXCEL_CAT_TO_WEIGHT_KEY.get(cat_raw, "Financial")
        cat_penalties_raw[w_key].append(penalty)

    active_weights = {k: CATEGORY_WEIGHTS[k] for k in cat_penalties_raw if k in CATEGORY_WEIGHTS}
    total_w = sum(active_weights.values())

    breakdown: list[dict[str, Any]] = []
    weighted_penalty_sum = 0.0

    if total_w > 0:
        for cat_key, penalties in cat_penalties_raw.items():
            norm_w = active_weights.get(cat_key, 0.0) / total_w
            cat_pen = (sum(penalties) / len(penalties)) / 8.0
            cat_pen = min(max(cat_pen, 0.0), 1.0)
            weighted_penalty_sum += norm_w * cat_pen
            breakdown.append({
                "category": cat_key,
                "default_weight": CATEGORY_WEIGHTS.get(cat_key, 0.0),
                "normalised_weight": round(norm_w, 4),
                "rules_evaluated": len(penalties),
                "category_penalty": round(cat_pen, 4),
                "score": round((1.0 - cat_pen) * 100.0, 1),
            })
        viability = max(0.0, min(100.0, 100.0 * (1.0 - weighted_penalty_sum)))
    else:
        viability = 50.0

    viability = round(viability, 1)
    overall_risk_pct = round(100.0 - viability, 1)
    if overall_risk_pct < 30:
        risk_class = "Low"
    elif overall_risk_pct <= 60:
        risk_class = "Moderate"
    else:
        risk_class = "High"

    def _status_color(rule_ids: list[str], fallback_sev: str = "NORMAL") -> tuple[str, str]:
        worst = "NORMAL"
        order = {"NORMAL": 0, "WARNING": 1, "HIGH": 2, "CRITICAL": 3}
        for rid in rule_ids:
            ev = eval_by_rule.get(rid)
            if ev and ev.get("status") in ("NORMAL", "WARNING", "HIGH", "CRITICAL"):
                sev = ev.get("severity") or "NORMAL"
                if order.get(sev, 0) > order.get(worst, 0):
                    worst = sev
        if worst == "NORMAL" and fallback_sev != "NORMAL":
            worst = fallback_sev
        color = "green" if worst == "NORMAL" else ("yellow" if worst == "WARNING" else "red")
        label = "Healthy" if worst == "NORMAL" else ("Watch" if worst == "WARNING" else ("High Risk" if worst == "HIGH" else "Critical"))
        return color, label

    sim_m = (sim_results or {}).get("sim_metrics", {})
    md_color, md_label = _status_color(["CMN-RSK-001", "CMN-PRC-006"])
    cp_color, cp_label = _status_color(["CMN-PRC-003", "CMN-PRC-002"])
    oc_color, oc_label = _status_color(["CMN-FIN-003", "CMN-FIN-007"])
    fh_color, fh_label = _status_color(["CMN-CSH-012", "CMN-CSH-011", "CMN-FIN-006"])

    indicators = [
        {
            "key": "market_demand",
            "label": "Market Demand",
            "color": md_color,
            "status": md_label,
            "detail": f"P(demand < 70% plan): {sim_m.get('sim_demand_decline_pct', '—')}%" if sim_m else "From demand & volume attainment",
        },
        {
            "key": "competition",
            "label": "Competition",
            "color": cp_color,
            "status": cp_label,
            "detail": eval_by_rule.get("CMN-PRC-003", {}).get("message") or "Price positioning vs competitors",
        },
        {
            "key": "operational_costs",
            "label": "Operational Costs",
            "color": oc_color,
            "status": oc_label,
            "detail": eval_by_rule.get("CMN-FIN-003", {}).get("message") or "COGS % and fixed-cost burden",
        },
        {
            "key": "financial_health",
            "label": "Financial Health",
            "color": fh_color,
            "status": fh_label,
            "detail": f"Insolvency risk: {sim_m.get('sim_insolvency_pct', '—')}%, Runway: {sim_m.get('cash_runway_months', '—')} mo" if sim_m else "From cash & profitability",
        },
    ]

    return {
        "viability_score": viability,
        "overall_risk_pct": overall_risk_pct,
        "risk_classification": risk_class,
        "weight_label": "Default weights — configurable assumptions.",
        "category_breakdown": sorted(breakdown, key=lambda x: x["normalised_weight"], reverse=True),
        "risk_indicators": indicators,
    }
