"""Vectorised Monte Carlo Simulation Engine (Section 8).

Runs N independent monthly paths over horizon H (12/24/36 months) using NumPy.
10,000 runs x 36 months completes in < 1 second on a standard laptop.
"""
import time
from typing import Any, Optional
import numpy as np

from .calc import PERIOD_FACTORS


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or val == "":
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _run_paths(
    rng: np.random.Generator,
    n_runs: int,
    horizon: int,
    d0: float,
    annual_growth: float,
    market_cv: float,
    demand_mult: float,
    marketing_param: float,
    marketing_base: float,
    price: float,
    competitor_price: Optional[float],
    competitor_cut: float,
    capacity: float,
    var_cost_unit: float,
    supply_change: float,
    discount_pct: float,
    fixed_costs: float,
) -> dict[str, np.ndarray]:
    """Generate vectorised N x H arrays for demand, units, revenue, net profit, and cash."""
    months = np.arange(1, horizon + 1, dtype=np.float64)[None, :]  # (1, H)

    # S_t ~ TruncatedNormal(mean=1, sd=market_cv, [0.3, 1.7])
    s_t = np.clip(rng.normal(loc=1.0, scale=market_cv, size=(n_runs, horizon)), 0.3, 1.7)

    marketing_factor = ((marketing_param / marketing_base) ** 0.15) if marketing_base > 0 and marketing_param > 0 else (
        1.2 if (marketing_base == 0 and marketing_param > 0) else 1.0
    )

    competitor_factor = 1.0
    if competitor_price and competitor_price > 0:
        eff_comp = max(competitor_price * (1.0 - competitor_cut), 1.0)
        gap = (price - eff_comp) / eff_comp
        # Guard against negative base for power
        base = max(1.0 + gap, 0.25)
        competitor_factor = float(np.clip(base ** (-1.2), 0.35, 2.0))

    growth_curve = (1.0 + annual_growth) ** (months / 12.0)
    d_t = d0 * growth_curve * demand_mult * marketing_factor * competitor_factor * s_t
    units_t = np.minimum(d_t, capacity)

    # Lognormal multipliers with median=1 => mu_ln = 0
    price_t = price * rng.lognormal(mean=0.0, sigma=0.08, size=(n_runs, horizon))
    inflation_t = 1.003 ** months
    unit_cost_t = (
        var_cost_unit
        * (1.0 + supply_change)
        * inflation_t
        * rng.lognormal(mean=0.0, sigma=0.10, size=(n_runs, horizon))
    )

    revenue_t = units_t * price_t * (1.0 - discount_pct / 100.0)
    variable_t = units_t * unit_cost_t
    fixed_t = fixed_costs * rng.lognormal(mean=0.0, sigma=0.05, size=(n_runs, horizon))
    net_t = revenue_t - variable_t - fixed_t - marketing_param

    return {
        "d_t": d_t,
        "units_t": units_t,
        "revenue_t": revenue_t,
        "net_t": net_t,
        "competitor_factor": competitor_factor,
    }


def run_monte_carlo(
    entry_payload: dict[str, Any],
    setup_cards: dict[str, dict[str, Any]],
    params: dict[str, Any],
    include_sensitivity: bool = True,
) -> dict[str, Any]:
    """Execute Monte Carlo simulation and return structured results + simulation arrays for rule eval."""
    t0 = time.perf_counter()

    fin = setup_cards.get("financial_details", {})
    ops = setup_cards.get("operations", {})
    mkt = setup_cards.get("market_research", {})

    period_type = str(entry_payload.get("period_type") or "Monthly")
    factor = PERIOD_FACTORS.get(period_type, 1.0)

    # Base monthly values from entry (fallback to setup if entry not yet present)
    units_sold = _safe_float(entry_payload.get("units_sold"), _safe_float(ops.get("daily_orders"), 30.0) * 30.0)
    current_demand = _safe_float(entry_payload.get("current_demand"), units_sold) * factor
    expected_demand = _safe_float(entry_payload.get("expected_demand"), current_demand / factor) * factor
    d0 = max(expected_demand, 1.0)

    horizon = int(params.get("horizon_months") or 36)
    n_runs = int(params.get("num_runs") or 10000)

    # Derived default growth rate from entry: (expected_demand / current_demand - 1), capped -50%..+100%
    if params.get("annual_growth_rate_pct") is not None:
        annual_growth = float(params["annual_growth_rate_pct"]) / 100.0
    elif current_demand > 0:
        raw_g = (expected_demand / current_demand - 1.0)
        annual_growth = float(np.clip(raw_g, -0.50, 1.00))
    else:
        annual_growth = 0.15

    market_cv = float(params.get("market_uncertainty_pct") or 20.0) / 100.0
    demand_mult = float(params.get("demand_multiplier_pct") or 100.0) / 100.0

    marketing_base = _safe_float(entry_payload.get("marketing_spend"), _safe_float(fin.get("marketing_budget"), 0.0) / factor) * factor
    marketing_param = (
        float(params["marketing_budget"])
        if params.get("marketing_budget") is not None
        else marketing_base
    )

    entry_supply_chg = _safe_float(entry_payload.get("supplier_cost_change_pct"), 0.0)
    supply_change = (float(params.get("supply_cost_change_pct") or 0.0) + entry_supply_chg) / 100.0
    competitor_cut = float(params.get("competitor_cut_pct") or 0.0) / 100.0

    init_cap = _safe_float(fin.get("initial_capital"), 500000.0)
    funding = _safe_float(fin.get("funding"), 0.0)
    available_capital = (
        float(params["available_capital"])
        if params.get("available_capital") is not None
        else (init_cap + funding)
    )
    startup_cost = _safe_float(fin.get("startup_cost"), init_cap * 0.6)

    use_proposed = bool(params.get("use_proposed_price", False))
    base_price = _safe_float(entry_payload.get("proposed_price") if use_proposed else None, 0.0)
    if base_price <= 0:
        base_price = _safe_float(entry_payload.get("current_price"), _safe_float(mkt.get("average_order_value"), 500.0))
    price = float(params["selling_price"]) if params.get("selling_price") is not None else max(base_price, 1.0)

    prod_cost = _safe_float(entry_payload.get("production_cost_per_unit"), price * 0.5)
    raw_var_costs = _safe_float(entry_payload.get("variable_costs"), 0.0)
    if units_sold > 0 and raw_var_costs > 0:
        var_cost_unit = max(raw_var_costs / units_sold, prod_cost)
    else:
        var_cost_unit = prod_cost

    fixed_costs = _safe_float(entry_payload.get("fixed_costs"), _safe_float(fin.get("monthly_expenses"), 50000.0) / factor) * factor
    discount_pct = _safe_float(entry_payload.get("discount_pct"), 0.0)

    # Competitor average price
    comp_price: Optional[float] = None
    if entry_payload.get("competitor_avg_price"):
        comp_price = float(entry_payload["competitor_avg_price"])
    else:
        comps = mkt.get("competitors") or []
        c_prices = [_safe_float(c.get("avg_price")) for c in comps if isinstance(c, dict) and _safe_float(c.get("avg_price")) > 0]
        if c_prices:
            comp_price = sum(c_prices) / len(c_prices)

    capacity = _safe_float(ops.get("production_capacity"), 0.0)
    if capacity <= 0:
        capacity = 1.5 * d0

    seed = params.get("random_seed")
    rng = np.random.default_rng(int(seed) if seed is not None else None)

    paths = _run_paths(
        rng=rng,
        n_runs=n_runs,
        horizon=horizon,
        d0=d0,
        annual_growth=annual_growth,
        market_cv=market_cv,
        demand_mult=demand_mult,
        marketing_param=marketing_param,
        marketing_base=marketing_base,
        price=price,
        competitor_price=comp_price,
        competitor_cut=competitor_cut,
        capacity=capacity,
        var_cost_unit=var_cost_unit,
        supply_change=supply_change,
        discount_pct=discount_pct,
        fixed_costs=fixed_costs,
    )

    d_t = paths["d_t"]
    units_t = paths["units_t"]
    revenue_t = paths["revenue_t"]
    net_t = paths["net_t"]

    cum_rev = np.cumsum(revenue_t, axis=1)
    cum_net = np.cumsum(net_t, axis=1)
    cash_t = available_capital + cum_net

    # Forecast chart (P10 / P50 / P90 of cumulative revenue)
    rev_p10 = np.percentile(cum_rev, 10, axis=0)
    rev_p50 = np.percentile(cum_rev, 50, axis=0)
    rev_p90 = np.percentile(cum_rev, 90, axis=0)
    net_p10 = np.percentile(cum_net, 10, axis=0)
    net_p50 = np.percentile(cum_net, 50, axis=0)
    net_p90 = np.percentile(cum_net, 90, axis=0)

    forecast_series = [
        {
            "month": int(m + 1),
            "label": f"Y{(m // 12) + 1}M{(m % 12) + 1}" if (m + 1) % 12 != 0 else f"Year {(m + 1) // 12}",
            "worst_revenue": round(float(rev_p10[m]), 2),
            "expected_revenue": round(float(rev_p50[m]), 2),
            "best_revenue": round(float(rev_p90[m]), 2),
            "worst_profit": round(float(net_p10[m]), 2),
            "expected_profit": round(float(net_p50[m]), 2),
            "best_profit": round(float(net_p90[m]), 2),
        }
        for m in range(horizon)
    ]

    final_rev = cum_rev[:, -1]
    final_net = cum_net[:, -1]
    closing_cash = cash_t[:, -1]
    min_cash_per_run = np.min(cash_t, axis=1)

    expected_revenue = float(np.mean(final_rev))
    success_mask = (final_net > 0) & (min_cash_per_run >= 0)
    success_probability = float(np.mean(success_mask) * 100.0)
    probability_of_loss = float(np.mean(final_net < 0) * 100.0)
    insolvency_risk = float(np.mean(min_cash_per_run < 0) * 100.0)

    # Max potential loss = 5th percentile of worst drawdown (min_t(Cash_t - Cash_0))
    worst_drawdown = np.min(cash_t - available_capital, axis=1)
    p5_drawdown = float(np.percentile(worst_drawdown, 5))
    max_potential_loss = max(0.0, -p5_drawdown)

    # Break-even units/month (deterministic) & payback month
    effective_price = price * (1.0 - discount_pct / 100.0)
    contrib_unit = effective_price - var_cost_unit * (1.0 + supply_change)
    break_even_units_month = ((fixed_costs + marketing_param) / contrib_unit) if contrib_unit > 0 else None

    reached_payback = cum_net >= startup_cost
    any_payback = np.any(reached_payback, axis=1)
    payback_pct_unreached = float((1.0 - np.mean(any_payback)) * 100.0)
    if np.any(any_payback):
        first_payback_months = np.argmax(reached_payback[any_payback], axis=1) + 1
        payback_month_median: Optional[int] = int(np.median(first_payback_months))
    else:
        payback_month_median = None

    # Cash runway (median months before cash < 0; or horizon if never negative)
    insolvent_runs = np.any(cash_t < 0, axis=1)
    if np.any(insolvent_runs):
        first_insolvent = np.argmax(cash_t[insolvent_runs] < 0, axis=1) + 1
        median_insolvent_month: Optional[int] = int(np.median(first_insolvent))
    else:
        median_insolvent_month = None

    avg_monthly_burn = max(0.0, -float(np.mean(net_t)))
    if avg_monthly_burn > 0:
        cash_runway_months = round(available_capital / avg_monthly_burn, 1)
    else:
        cash_runway_months = float(horizon)

    # Bottleneck & risk narratives
    capacity_bottleneck_pct = float(np.mean(d_t > capacity) * 100.0)
    demand_below_70_pct = float(np.mean(d_t < 0.70 * d0) * 100.0)
    realised_demand_cv = float(np.std(d_t[:, 0]) / max(np.mean(d_t[:, 0]), 1e-6))

    insights: list[dict[str, str]] = []
    if insolvency_risk > 10 and median_insolvent_month is not None:
        insights.append({
            "type": "risk",
            "title": "Cash Insolvency Risk",
            "text": f"Cash runs out in {insolvency_risk:.1f}% of simulated runs, typically around month {median_insolvent_month}.",
        })
    elif insolvency_risk == 0:
        insights.append({
            "type": "positive",
            "title": "Strong Cash Buffer",
            "text": f"0.0% of simulated runs ran out of cash over the {horizon}-month horizon.",
        })

    if capacity_bottleneck_pct > 15:
        insights.append({
            "type": "warning",
            "title": "Production Capacity Bottleneck",
            "text": f"Demand exceeds your monthly capacity ({capacity:,.0f} units) in {capacity_bottleneck_pct:.1f}% of simulated months.",
        })

    if payback_month_median is not None:
        insights.append({
            "type": "info",
            "title": "Startup Payback Timing",
            "text": f"Median payback of startup cost (₹{startup_cost:,.0f}) is reached in month {payback_month_median} ({100 - payback_pct_unreached:.1f}% of runs).",
        })
    else:
        insights.append({
            "type": "warning",
            "title": "Extended Payback Horizon",
            "text": f"Startup cost payback is not reached within {horizon} months in {payback_pct_unreached:.1f}% of runs.",
        })

    if break_even_units_month is not None:
        insights.append({
            "type": "info",
            "title": "Monthly Break-Even Point",
            "text": f"You need {break_even_units_month:,.0f} units/month to cover monthly fixed + marketing costs (expected base: {d0:,.0f} units/month).",
        })
    else:
        insights.append({
            "type": "risk",
            "title": "Negative Unit Contribution",
            "text": "Variable cost per unit meets or exceeds effective selling price — unit economics are negative.",
        })

    if comp_price and competitor_cut > 0:
        insights.append({
            "type": "warning",
            "title": "Competitor Price Pressure",
            "text": f"A {competitor_cut*100:.0f}% competitor price cut changes demand factor to {paths['competitor_factor']:.2f}x.",
        })

    # Sensitivity tornado (P1): OAT ±10% on 5 levers
    sensitivity_items: list[dict[str, Any]] = []
    if include_sensitivity:
        base_exp_profit = float(np.mean(final_net))
        sens_runs = min(2000, n_runs)
        levers = [
            ("Demand Volume", "demand_mult", 0.9, 1.1),
            ("Selling Price", "price", 0.9, 1.1),
            ("Supply / Unit Cost", "var_cost", 0.9, 1.1),
            ("Marketing Budget", "marketing", 0.9, 1.1),
            ("Competitor Cut (+10pp)", "comp_cut", 0.0, min(0.30, competitor_cut + 0.10)),
        ]
        for label, key, low_m, high_m in levers:
            low_p = _run_paths(
                np.random.default_rng(42), sens_runs, horizon, d0, annual_growth, market_cv,
                demand_mult * low_m if key == "demand_mult" else demand_mult,
                marketing_param * low_m if key == "marketing" else marketing_param, marketing_base,
                price * low_m if key == "price" else price, comp_price,
                low_m if key == "comp_cut" else competitor_cut, capacity,
                var_cost_unit * low_m if key == "var_cost" else var_cost_unit,
                supply_change, discount_pct, fixed_costs,
            )
            high_p = _run_paths(
                np.random.default_rng(42), sens_runs, horizon, d0, annual_growth, market_cv,
                demand_mult * high_m if key == "demand_mult" else demand_mult,
                marketing_param * high_m if key == "marketing" else marketing_param, marketing_base,
                price * high_m if key == "price" else price, comp_price,
                high_m if key == "comp_cut" else competitor_cut, capacity,
                var_cost_unit * high_m if key == "var_cost" else var_cost_unit,
                supply_change, discount_pct, fixed_costs,
            )
            low_profit = float(np.mean(np.sum(low_p["net_t"], axis=1)))
            high_profit = float(np.mean(np.sum(high_p["net_t"], axis=1)))
            sensitivity_items.append({
                "factor": label,
                "low_profit": round(low_profit, 2),
                "high_profit": round(high_profit, 2),
                "delta_low": round(low_profit - base_exp_profit, 2),
                "delta_high": round(high_profit - base_exp_profit, 2),
                "spread": round(abs(high_profit - low_profit), 2),
            })
        sensitivity_items.sort(key=lambda x: x["spread"], reverse=True)

    duration_ms = int((time.perf_counter() - t0) * 1000)

    sim_metrics = {
        "sim_profit_positive_pct": round(100.0 - probability_of_loss, 2),
        "sim_insolvency_pct": round(insolvency_risk, 2),
        "sim_demand_decline_pct": round(demand_below_70_pct, 2),
        "sim_demand_cv": round(realised_demand_cv, 3),
        "cash_runway_months": cash_runway_months,
        "capacity_bottleneck_pct": round(capacity_bottleneck_pct, 2),
    }

    results = {
        "horizon_months": horizon,
        "num_runs": n_runs,
        "duration_ms": duration_ms,
        "expected_revenue": round(expected_revenue, 2),
        "expected_net_profit": round(float(np.mean(final_net)), 2),
        "success_probability": round(success_probability, 2),
        "probability_of_loss": round(probability_of_loss, 2),
        "insolvency_risk": round(insolvency_risk, 2),
        "max_potential_loss": round(max_potential_loss, 2),
        "cash_runway_months": cash_runway_months,
        "median_insolvent_month": median_insolvent_month,
        "break_even_units_month": round(break_even_units_month, 1) if break_even_units_month is not None else None,
        "payback_month_median": payback_month_median,
        "payback_unreached_pct": round(payback_pct_unreached, 1),
        "capacity_bottleneck_pct": round(capacity_bottleneck_pct, 1),
        "percentiles": {
            "revenue": {
                "p10": round(float(np.percentile(final_rev, 10)), 2),
                "p50": round(float(np.percentile(final_rev, 50)), 2),
                "p90": round(float(np.percentile(final_rev, 90)), 2),
            },
            "net_profit": {
                "p10": round(float(np.percentile(final_net, 10)), 2),
                "p50": round(float(np.percentile(final_net, 50)), 2),
                "p90": round(float(np.percentile(final_net, 90)), 2),
            },
            "closing_cash": {
                "p10": round(float(np.percentile(closing_cash, 10)), 2),
                "p50": round(float(np.percentile(closing_cash, 50)), 2),
                "p90": round(float(np.percentile(closing_cash, 90)), 2),
            },
        },
        "scenarios": {
            "best": {
                "revenue": round(float(np.percentile(final_rev, 90)), 2),
                "profit": round(float(np.percentile(final_net, 90)), 2),
                "closing_cash": round(float(np.percentile(closing_cash, 90)), 2),
                "risk_label": "Low",
            },
            "expected": {
                "revenue": round(float(np.percentile(final_rev, 50)), 2),
                "profit": round(float(np.percentile(final_net, 50)), 2),
                "closing_cash": round(float(np.percentile(closing_cash, 50)), 2),
                "risk_label": "Moderate" if insolvency_risk > 5 else "Low",
            },
            "worst": {
                "revenue": round(float(np.percentile(final_rev, 10)), 2),
                "profit": round(float(np.percentile(final_net, 10)), 2),
                "closing_cash": round(float(np.percentile(closing_cash, 10)), 2),
                "risk_label": "High" if insolvency_risk > 15 or probability_of_loss > 40 else "Moderate",
            },
        },
        "forecast_series": forecast_series,
        "sensitivity": sensitivity_items,
        "insights": insights,
        "assumptions": {
            "annual_growth_rate_pct": round(annual_growth * 100.0, 2),
            "market_uncertainty_cv_pct": round(market_cv * 100.0, 2),
            "demand_multiplier_pct": round(demand_mult * 100.0, 2),
            "marketing_budget_monthly": round(marketing_param, 2),
            "marketing_elasticity": 0.15,
            "competitor_price_cut_pct": round(competitor_cut * 100.0, 2),
            "competitor_elasticity": -1.2,
            "monthly_capacity_units": round(capacity, 1),
            "available_capital": round(available_capital, 2),
            "selling_price": round(price, 2),
            "unit_variable_cost": round(var_cost_unit, 2),
            "monthly_fixed_costs": round(fixed_costs, 2),
            "tax_and_interest": "Excluded in v1 (illustrative pre-tax estimate)",
        },
        "sim_metrics": sim_metrics,
        "disclaimer": "These results are estimates based on the inputs and assumptions provided. They are not guarantees.",
    }
    return results
