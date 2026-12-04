"""Business Rules Engine (BRE) — evaluates active rules and assigns severity & priority (Section 7)."""
import json
from typing import Any, Callable, Optional
from sqlalchemy.orm import Session

from ..config import CONFIG_DIR
from ..models import Rule, RuleEvaluation

SEVERITY_WEIGHTS = {
    "CRITICAL": 4,
    "HIGH": 3,
    "WARNING": 2,
    "NORMAL": 0,
}

AUTHORITY_WEIGHTS = {
    "government": 3,
    "company": 2,
    "internal": 1,
}


def _load_impl_config() -> dict[str, Any]:
    with open(CONFIG_DIR / "implemented_rules.json", "r", encoding="utf-8") as f:
        return json.load(f).get("implemented_rules", {})


def _load_field_mapping() -> dict[str, Any]:
    with open(CONFIG_DIR / "field_mapping.json", "r", encoding="utf-8") as f:
        return json.load(f)


# --- Individual implemented formula functions (returning float or None if insufficient inputs) ---

def eval_revenue_attainment(m: dict[str, Any]) -> Optional[float]:
    return m.get("revenue_attainment_pct")


def eval_net_revenue_leakage(m: dict[str, Any]) -> Optional[float]:
    return m.get("leakage_pct")


def eval_cogs_ratio(m: dict[str, Any]) -> Optional[float]:
    return m.get("cogs_pct")


def eval_gross_margin(m: dict[str, Any]) -> Optional[float]:
    return m.get("gross_margin_pct")


def eval_operating_margin(m: dict[str, Any]) -> Optional[float]:
    return m.get("operating_margin_pct")


def eval_net_margin(m: dict[str, Any]) -> Optional[float]:
    return m.get("net_margin_pct")


def eval_fixed_cost_ratio(m: dict[str, Any]) -> Optional[float]:
    return m.get("fixed_cost_ratio_pct")


def eval_variable_cost_ratio(m: dict[str, Any]) -> Optional[float]:
    return m.get("variable_cost_ratio_pct")


def eval_contribution_margin(m: dict[str, Any]) -> Optional[float]:
    return m.get("contribution_margin_pct")


def eval_margin_of_safety(m: dict[str, Any]) -> Optional[float]:
    return m.get("margin_of_safety_pct")


def eval_roi_annualised(m: dict[str, Any]) -> Optional[float]:
    return m.get("roi_annualised_pct")


def eval_sim_profit_positive(m: dict[str, Any]) -> Optional[float]:
    return m.get("sim_profit_positive_pct")


def eval_cost_plus_markup(m: dict[str, Any]) -> Optional[float]:
    return m.get("cost_plus_markup_pct")


def eval_competitor_price_gap(m: dict[str, Any]) -> Optional[float]:
    return m.get("competitor_gap_pct")


def eval_volume_attainment(m: dict[str, Any]) -> Optional[float]:
    return m.get("volume_attainment_pct")


def eval_discount_depth(m: dict[str, Any]) -> Optional[float]:
    return m.get("discount_pct")


def eval_raw_material_share(m: dict[str, Any]) -> Optional[float]:
    return m.get("raw_material_share_pct")


def eval_salary_share(m: dict[str, Any]) -> Optional[float]:
    return m.get("salary_share_pct")


def eval_rent_share(m: dict[str, Any]) -> Optional[float]:
    return m.get("rent_share_pct")


def eval_utilities_share(m: dict[str, Any]) -> Optional[float]:
    return m.get("utilities_share_pct")


def eval_delivery_share(m: dict[str, Any]) -> Optional[float]:
    return m.get("delivery_share_pct")


def eval_packaging_share(m: dict[str, Any]) -> Optional[float]:
    return m.get("packaging_share_pct")


def eval_maintenance_share(m: dict[str, Any]) -> Optional[float]:
    return m.get("maintenance_share_pct")


def eval_marketing_share(m: dict[str, Any]) -> Optional[float]:
    return m.get("marketing_share_pct")


def eval_cash_runway(m: dict[str, Any]) -> Optional[float]:
    return m.get("cash_runway_months")


def eval_sim_insolvency_risk(m: dict[str, Any]) -> Optional[float]:
    return m.get("sim_insolvency_pct")


def eval_fill_rate(m: dict[str, Any]) -> Optional[float]:
    return m.get("fill_rate_pct")


def eval_wastage_pct(m: dict[str, Any]) -> Optional[float]:
    return m.get("wastage_pct")


def eval_staffing_coverage(m: dict[str, Any]) -> Optional[float]:
    return m.get("staffing_coverage_pct")


def eval_retention_rate(m: dict[str, Any]) -> Optional[float]:
    return m.get("retention_pct")


def eval_csat_pct(m: dict[str, Any]) -> Optional[float]:
    return m.get("csat_pct")


def eval_complaint_pct(m: dict[str, Any]) -> Optional[float]:
    return m.get("complaint_pct")


def eval_capacity_utilisation(m: dict[str, Any]) -> Optional[float]:
    return m.get("capacity_utilisation_pct")


def eval_sim_demand_decline(m: dict[str, Any]) -> Optional[float]:
    return m.get("sim_demand_decline_pct")


def eval_sim_demand_cv(m: dict[str, Any]) -> Optional[float]:
    return m.get("sim_demand_cv")


def eval_food_cost_pct(m: dict[str, Any]) -> Optional[float]:
    # Prefer raw material purchase share if provided; otherwise COGS %
    if m.get("raw_material_share_pct") is not None:
        return m.get("raw_material_share_pct")
    return m.get("cogs_pct")


FORMULA_REGISTRY: dict[str, Callable[[dict[str, Any]], Optional[float]]] = {
    "eval_revenue_attainment": eval_revenue_attainment,
    "eval_net_revenue_leakage": eval_net_revenue_leakage,
    "eval_cogs_ratio": eval_cogs_ratio,
    "eval_gross_margin": eval_gross_margin,
    "eval_operating_margin": eval_operating_margin,
    "eval_net_margin": eval_net_margin,
    "eval_fixed_cost_ratio": eval_fixed_cost_ratio,
    "eval_variable_cost_ratio": eval_variable_cost_ratio,
    "eval_contribution_margin": eval_contribution_margin,
    "eval_margin_of_safety": eval_margin_of_safety,
    "eval_roi_annualised": eval_roi_annualised,
    "eval_sim_profit_positive": eval_sim_profit_positive,
    "eval_cost_plus_markup": eval_cost_plus_markup,
    "eval_competitor_price_gap": eval_competitor_price_gap,
    "eval_volume_attainment": eval_volume_attainment,
    "eval_discount_depth": eval_discount_depth,
    "eval_raw_material_share": eval_raw_material_share,
    "eval_salary_share": eval_salary_share,
    "eval_rent_share": eval_rent_share,
    "eval_utilities_share": eval_utilities_share,
    "eval_delivery_share": eval_delivery_share,
    "eval_packaging_share": eval_packaging_share,
    "eval_maintenance_share": eval_maintenance_share,
    "eval_marketing_share": eval_marketing_share,
    "eval_cash_runway": eval_cash_runway,
    "eval_sim_insolvency_risk": eval_sim_insolvency_risk,
    "eval_fill_rate": eval_fill_rate,
    "eval_wastage_pct": eval_wastage_pct,
    "eval_staffing_coverage": eval_staffing_coverage,
    "eval_retention_rate": eval_retention_rate,
    "eval_csat_pct": eval_csat_pct,
    "eval_complaint_pct": eval_complaint_pct,
    "eval_capacity_utilisation": eval_capacity_utilisation,
    "eval_sim_demand_decline": eval_sim_demand_decline,
    "eval_sim_demand_cv": eval_sim_demand_cv,
    "eval_food_cost_pct": eval_food_cost_pct,
}


def compare_thresholds(
    value: float,
    direction: Optional[str],
    thr_w: Optional[float],
    thr_h: Optional[float],
    thr_c: Optional[float],
) -> tuple[str, Optional[float]]:
    """Highest applicable severity wins."""
    if direction == "min":
        if thr_c is not None and value < thr_c:
            return "CRITICAL", thr_c
        if thr_h is not None and value < thr_h:
            return "HIGH", thr_h
        if thr_w is not None and value < thr_w:
            return "WARNING", thr_w
        return "NORMAL", None
    if direction == "max":
        if thr_c is not None and value > thr_c:
            return "CRITICAL", thr_c
        if thr_h is not None and value > thr_h:
            return "HIGH", thr_h
        if thr_w is not None and value > thr_w:
            return "WARNING", thr_w
        return "NORMAL", None
    return "NORMAL", None


def format_rule_message(
    template: Optional[str],
    rule_name: str,
    severity: str,
    actual: Optional[float],
    threshold: Optional[float],
    unit: Optional[str],
    sim_metrics: dict[str, Any] | None = None,
    is_simulation_based: bool = False,
) -> str:
    act_str = f"{actual:.2f}" if actual is not None else "—"
    thr_str = f"{threshold:.2f}" if threshold is not None else "—"
    diff_str = f"{abs(actual - threshold):.2f}" if (actual is not None and threshold is not None) else "—"
    if not template:
        return f"[{severity}] {rule_name}: actual {act_str} {unit or ''} vs threshold {thr_str}".strip()

    sm = sim_metrics or {}
    total_runs = int(sm.get("total_runs") or 10000)
    insolvency = sm.get("sim_insolvency_pct")
    survival_str = (
        f"insolvency risk {insolvency:.1f}% / cash runway {sm.get('cash_runway_months', '—')} months"
        if insolvency is not None
        else "direct impact on monthly cash flow & profitability"
    )

    if is_simulation_based and actual is not None:
        freq_pct = actual if "%" in (unit or "") else (insolvency or 0.0)
        runs_violated = str(int(round((freq_pct / 100.0) * total_runs)))
    else:
        runs_violated = str(total_runs) if severity in ("WARNING", "HIGH", "CRITICAL") else "0"

    msg = template
    # For deterministic single-entry rules, replace the generic simulation tail with an accurate entry-level clause
    if not is_simulation_based and "; violated in {runs_violated} of {total_runs} runs" in msg:
        msg = msg.split("; violated in {runs_violated} of {total_runs} runs")[0] + f" (evaluated from latest period entry; {survival_str})."

    replacements = {
        "{severity}": severity,
        "{actual}": act_str,
        "{threshold}": thr_str,
        "{difference}": diff_str,
        "{runs_violated}": runs_violated,
        "{total_runs}": str(total_runs),
        "{frequency_pct}": act_str,
        "{survival_impact}": survival_str,
    }
    for k, v in replacements.items():
        msg = msg.replace(k, v)
    return msg


def compute_priority_score(severity: str, authority_type: str, priority_boost: int = 0) -> int:
    sw = SEVERITY_WEIGHTS.get(severity, 0)
    aw = AUTHORITY_WEIGHTS.get(authority_type, 1)
    return sw * aw + int(priority_boost or 0)


def evaluate_rules_for_entry(
    db: Session,
    company_id: int,
    entry_id: int,
    sector_id: Optional[str],
    metrics: dict[str, Any],
    sim_results: Optional[dict[str, Any]] = None,
) -> list[dict[str, Any]]:
    """Evaluate all active rules in scope and persist RuleEvaluation rows."""
    impl_cfg = _load_impl_config()
    combined_metrics = dict(metrics)
    if sim_results and sim_results.get("sim_metrics"):
        combined_metrics.update(sim_results["sim_metrics"])
        combined_metrics["total_runs"] = sim_results.get("num_runs", 10000)

    active_rules = db.query(Rule).filter(Rule.is_active.is_(True)).all()
    results: list[dict[str, Any]] = []

    for rule in active_rules:
        # Scope filter: common/legal/government/company with null sector_id OR matching sector_id
        if rule.sector_id and rule.sector_id != sector_id:
            continue

        # Legal rules imported from REGULATORY/GST are advisory only in v1 (Section 7.4)
        if rule.type == "legal":
            results.append({
                "rule_id": rule.rule_id,
                "name": rule.name,
                "category": rule.category,
                "type": rule.type,
                "authority_type": rule.authority_type,
                "status": "ADVISORY",
                "severity": None,
                "actual_value": None,
                "threshold_hit": None,
                "message": "Advisory legal reference — verify applicability with a compliance professional.",
            })
            continue

        actual_val: Optional[float] = None
        eval_status = "NOT_EVALUATED"
        severity: Optional[str] = None
        threshold_hit: Optional[float] = None
        message: Optional[str] = None

        # User-added custom rule (created_by != 'rulebook')
        if rule.created_by != "rulebook" and rule.required_inputs:
            metric_key = rule.required_inputs[0]
            raw_v = combined_metrics.get(metric_key)
            if raw_v is None:
                eval_status = "INSUFFICIENT_INFORMATION"
                message = f"Insufficient Information: missing '{metric_key}'."
            else:
                actual_val = round(float(raw_v), 2)
                sev, thr_hit = compare_thresholds(
                    actual_val, rule.direction, rule.thr_warning, rule.thr_high, rule.thr_critical
                )
                eval_status = sev
                severity = sev
                threshold_hit = thr_hit
                message = format_rule_message(
                    rule.message_template, rule.name, sev, actual_val, thr_hit, rule.unit, combined_metrics
                )
        elif rule.rule_id in impl_cfg:
            fn_name = impl_cfg[rule.rule_id]["fn"]
            fn = FORMULA_REGISTRY.get(fn_name)
            if fn is None:
                eval_status = "NOT_EVALUATED"
                message = "Formula pending implementation."
            else:
                computed = fn(combined_metrics)
                if computed is None:
                    eval_status = "INSUFFICIENT_INFORMATION"
                    message = "Insufficient Information: optional input(s) not provided."
                else:
                    actual_val = round(float(computed), 2)
                    sev, thr_hit = compare_thresholds(
                        actual_val, rule.direction, rule.thr_warning, rule.thr_high, rule.thr_critical
                    )
                    eval_status = sev
                    severity = sev
                    threshold_hit = thr_hit
                    is_sim = bool(impl_cfg[rule.rule_id].get("simulation_based", False))
                    message = format_rule_message(
                        rule.message_template, rule.name, sev, actual_val, thr_hit, rule.unit, combined_metrics, is_simulation_based=is_sim
                    )
        else:
            # Rule exists in DB without implemented formula
            eval_status = "NOT_EVALUATED"
            message = "Formula pending."

        db.add(
            RuleEvaluation(
                entry_id=entry_id,
                company_id=company_id,
                rule_id=rule.rule_id,
                status=eval_status,
                severity=severity,
                actual_value=actual_val,
                threshold_hit=threshold_hit,
                message=message,
            )
        )

        results.append({
            "rule_id": rule.rule_id,
            "name": rule.name,
            "category": rule.category,
            "type": rule.type,
            "authority_type": rule.authority_type,
            "authority_text": rule.authority_text,
            "priority_boost": rule.priority_boost,
            "financial_impact": rule.financial_impact,
            "operational_impact": rule.operational_impact,
            "corrective_action": rule.corrective_action,
            "field_link": rule.field_link_key,
            "status": eval_status,
            "severity": severity,
            "actual_value": actual_val,
            "threshold_hit": threshold_hit,
            "message": message,
        })

    db.flush()
    return results
