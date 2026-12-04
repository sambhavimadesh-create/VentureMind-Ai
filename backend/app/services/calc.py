"""Entry validation, period normalisation, auto-calculations, and metric dictionary (Section 6 & 7.7)."""
from datetime import date
from typing import Any, Optional

INDUSTRY_TO_SECTOR = {
    "Food & Beverage": "S34",
    "Retail": "S32",
    "Manufacturing": "S33",
    "E-commerce": "S38",
    "Services": "S30",
    "Other": None,
}

PERIOD_FACTORS = {
    "Daily": 30.0,
    "Weekly": 4.33,
    "Monthly": 1.0,
}

MANDATORY_ENTRY_FIELDS = [
    "team",
    "period_type",
    "period_start",
    "period_end",
    "units_sold",
    "sales_revenue",
    "current_demand",
    "expected_demand",
    "fixed_costs",
    "variable_costs",
    "current_price",
    "production_cost_per_unit",
]

NON_NEGATIVE_FIELDS = [
    "units_sold",
    "sales_revenue",
    "orders_received",
    "orders_cancelled",
    "orders_returned",
    "discount_pct",
    "revenue_online",
    "revenue_offline",
    "current_demand",
    "expected_demand",
    "customer_enquiries",
    "new_customers",
    "repeat_customers",
    "avg_orders_per_customer",
    "retention_rate_pct",
    "complaints",
    "satisfaction_score",
    "raw_material_purchased_qty",
    "purchase_cost",
    "inventory_value",
    "stock_consumed_qty",
    "stock_wasted_qty",
    "supplier_delay_days",
    "stock_shortage_qty",
    "expected_raw_material_cost",
    "fixed_costs",
    "variable_costs",
    "salaries",
    "rent",
    "utilities",
    "delivery_expenses",
    "packaging_costs",
    "maintenance",
    "other_opex",
    "marketing_spend",
    "social_ads_cost",
    "influencer_cost",
    "promo_discounts",
    "campaigns_count",
    "customers_from_campaigns",
    "campaign_conversion_pct",
    "current_price",
    "production_cost_per_unit",
    "previous_price",
    "proposed_price",
    "competitor_avg_price",
]

COUNT_FIELDS = [
    "units_sold",
    "orders_received",
    "orders_cancelled",
    "orders_returned",
    "current_demand",
    "expected_demand",
    "customer_enquiries",
    "new_customers",
    "repeat_customers",
    "complaints",
    "supplier_delay_days",
    "campaigns_count",
    "customers_from_campaigns",
]

PERCENT_FIELDS = [
    "discount_pct",
    "retention_rate_pct",
    "campaign_conversion_pct",
]


def _is_missing(val: Any) -> bool:
    return val is None or (isinstance(val, str) and val.strip() == "")


def clean_optional_payload(raw: dict[str, Any]) -> dict[str, Any]:
    """Convert empty strings to None so optional empty fields are stored as null, never 0."""
    cleaned: dict[str, Any] = {}
    for k, v in raw.items():
        if isinstance(v, str) and v.strip() == "":
            cleaned[k] = None
        else:
            cleaned[k] = v
    return cleaned


def validate_entry_payload(data: dict[str, Any]) -> tuple[list[dict[str, str]], list[str]]:
    """Validate entry payload per Section 6.4. Returns (errors, warnings)."""
    errors: list[dict[str, str]] = []
    warnings: list[str] = []

    # 1. Mandatory fields not empty
    for field in MANDATORY_ENTRY_FIELDS:
        if _is_missing(data.get(field)):
            errors.append({"field": field, "message": f"{field.replace('_', ' ').title()} is required."})

    # 2. No negative numbers (except supplier_cost_change_pct)
    for field in NON_NEGATIVE_FIELDS:
        val = data.get(field)
        if not _is_missing(val):
            try:
                num = float(val)
                if num < 0:
                    errors.append({"field": field, "message": "Value cannot be negative."})
            except (TypeError, ValueError):
                errors.append({"field": field, "message": "Must be a valid number."})

    # supplier_cost_change_pct bounds (-100 to 500)
    scc = data.get("supplier_cost_change_pct")
    if not _is_missing(scc):
        try:
            scc_num = float(scc)
            if scc_num < -100 or scc_num > 500:
                errors.append({"field": "supplier_cost_change_pct", "message": "Must be between -100% and 500%."})
        except (TypeError, ValueError):
            errors.append({"field": "supplier_cost_change_pct", "message": "Must be a valid number."})

    # 3. Percentages 0-100 and satisfaction_score 0-10
    for field in PERCENT_FIELDS:
        val = data.get(field)
        if not _is_missing(val):
            try:
                num = float(val)
                if num < 0 or num > 100:
                    errors.append({"field": field, "message": "Percentage must be between 0 and 100."})
            except (TypeError, ValueError):
                pass

    sat = data.get("satisfaction_score")
    if not _is_missing(sat):
        try:
            sat_num = float(sat)
            if sat_num < 0 or sat_num > 10:
                errors.append({"field": "satisfaction_score", "message": "Satisfaction score must be between 0 and 10."})
        except (TypeError, ValueError):
            errors.append({"field": "satisfaction_score", "message": "Must be a valid number."})

    # 4. Counts are whole numbers
    for field in COUNT_FIELDS:
        val = data.get(field)
        if not _is_missing(val) and not isinstance(val, bool):
            try:
                num = float(val)
                if not num.is_integer():
                    errors.append({"field": field, "message": "Must be a whole number."})
            except (TypeError, ValueError):
                pass

    # 5. orders_cancelled + orders_returned <= orders_received
    o_rec = data.get("orders_received")
    o_can = data.get("orders_cancelled")
    o_ret = data.get("orders_returned")
    if not _is_missing(o_rec) and (not _is_missing(o_can) or not _is_missing(o_ret)):
        try:
            rec_n = int(o_rec)
            can_n = int(o_can) if not _is_missing(o_can) else 0
            ret_n = int(o_ret) if not _is_missing(o_ret) else 0
            if can_n + ret_n > rec_n:
                errors.append({
                    "field": "orders_cancelled",
                    "message": "Cancelled + returned orders cannot exceed orders received.",
                })
        except (TypeError, ValueError):
            pass

    # 7. revenue_online + revenue_offline <= sales_revenue * 1.01
    r_on = data.get("revenue_online")
    r_off = data.get("revenue_offline")
    s_rev = data.get("sales_revenue")
    if not _is_missing(s_rev) and (not _is_missing(r_on) or not _is_missing(r_off)):
        try:
            rev_n = float(s_rev)
            on_n = float(r_on) if not _is_missing(r_on) else 0.0
            off_n = float(r_off) if not _is_missing(r_off) else 0.0
            if on_n + off_n > rev_n * 1.01 + 1e-6:
                errors.append({
                    "field": "revenue_online",
                    "message": "Online + offline revenue cannot exceed total sales revenue.",
                })
        except (TypeError, ValueError):
            pass

    # 8. period_end >= period_start and not in future
    p_start = data.get("period_start")
    p_end = data.get("period_end")
    p_type = data.get("period_type") or "Monthly"
    if not _is_missing(p_start) and not _is_missing(p_end):
        try:
            d_start = p_start if isinstance(p_start, date) else date.fromisoformat(str(p_start))
            d_end = p_end if isinstance(p_end, date) else date.fromisoformat(str(p_end))
            today = date.today()
            if d_end < d_start:
                errors.append({"field": "period_end", "message": "Period end date must be on or after start date."})
            if d_end > today:
                errors.append({"field": "period_end", "message": "Period end date cannot be in the future."})
            span_days = (d_end - d_start).days + 1
            if p_type == "Daily" and span_days > 2:
                warnings.append(f"Reporting period is Daily, but selected dates span {span_days} days.")
            elif p_type == "Weekly" and (span_days < 5 or span_days > 10):
                warnings.append(f"Reporting period is Weekly, but selected dates span {span_days} days.")
            elif p_type == "Monthly" and (span_days < 25 or span_days > 35):
                warnings.append(f"Reporting period is Monthly, but selected dates span {span_days} days.")
        except ValueError:
            errors.append({"field": "period_start", "message": "Invalid ISO date format (YYYY-MM-DD)."})

    # 6. Warning when sales_revenue vs units_sold * current_price differ by >30%, or ASP vs current_price >25%
    try:
        u = float(data.get("units_sold")) if not _is_missing(data.get("units_sold")) else None
        rev = float(data.get("sales_revenue")) if not _is_missing(data.get("sales_revenue")) else None
        price = float(data.get("current_price")) if not _is_missing(data.get("current_price")) else None
        if u and u > 0 and rev is not None and price and price > 0:
            asp = rev / u
            implied = u * price
            if implied > 0 and abs(rev - implied) / implied > 0.30:
                warnings.append(
                    f"Sales revenue (₹{rev:,.0f}) differs from units × price (₹{implied:,.0f}) by more than 30%."
                )
            elif abs(asp - price) / price > 0.25:
                warnings.append(
                    f"Average selling price (₹{asp:,.2f}) differs from current price (₹{price:,.2f}) by more than 25%."
                )
    except (TypeError, ValueError):
        pass

    # Breakdown vs manual total warning
    try:
        fixed_parts = [data.get(k) for k in ("salaries", "rent", "utilities", "maintenance", "other_opex")]
        fixed_sum = sum(float(x) for x in fixed_parts if not _is_missing(x))
        if fixed_sum > 0 and not _is_missing(data.get("fixed_costs")) and float(data["fixed_costs"]) < fixed_sum:
            warnings.append(
                f"Entered fixed costs (₹{float(data['fixed_costs']):,.0f}) is less than the breakdown sum (₹{fixed_sum:,.0f})."
            )
        var_parts = [data.get(k) for k in ("delivery_expenses", "packaging_costs")]
        var_sum = sum(float(x) for x in var_parts if not _is_missing(x))
        if var_sum > 0 and not _is_missing(data.get("variable_costs")) and float(data["variable_costs"]) < var_sum:
            warnings.append(
                f"Entered variable costs (₹{float(data['variable_costs']):,.0f}) is less than the breakdown sum (₹{var_sum:,.0f})."
            )
    except (TypeError, ValueError):
        pass

    return errors, warnings


def compute_entry_calculations(payload: dict[str, Any]) -> dict[str, Optional[float]]:
    """Section 6.3 read-only automatic calculations for the entered period."""
    units = float(payload.get("units_sold") or 0)
    rev = float(payload.get("sales_revenue") or 0)
    fixed = float(payload.get("fixed_costs") or 0)
    var = float(payload.get("variable_costs") or 0)
    mkt = float(payload.get("marketing_spend") or 0) if payload.get("marketing_spend") is not None else 0.0
    price = float(payload.get("current_price") or 0)
    prod_cost = float(payload.get("production_cost_per_unit") or 0)

    avg_selling_price = (rev / units) if units > 0 else None
    total_expenses = fixed + var + mkt
    profit_per_unit = price - prod_cost
    estimated_profit = rev - total_expenses
    profit_margin_pct = (estimated_profit / rev * 100.0) if rev > 0 else None
    estimated_cogs = units * prod_cost

    return {
        "avg_selling_price": round(avg_selling_price, 2) if avg_selling_price is not None else None,
        "total_expenses": round(total_expenses, 2),
        "profit_per_unit": round(profit_per_unit, 2),
        "estimated_profit": round(estimated_profit, 2),
        "profit_margin_pct": round(profit_margin_pct, 2) if profit_margin_pct is not None else None,
        "estimated_cogs": round(estimated_cogs, 2),
    }


def _opt_float(val: Any) -> Optional[float]:
    if _is_missing(val):
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def build_metric_dictionary(
    payload: dict[str, Any],
    setup_cards: Optional[dict[str, dict[str, Any]]] = None,
) -> dict[str, Optional[float]]:
    """Build monthly normalised metric dictionary per Section 7.7.

    Every line mirrors the SRS metric dictionary and converts ₹ -> million (_m)
    where rules expect millions. Missing optional fields stay None.
    """
    setup = setup_cards or {}
    fin_setup = setup.get("financial_details", {})
    mkt_setup = setup.get("market_research", {})
    ops_setup = setup.get("operations", {})
    team_setup = setup.get("team_attendance", {})

    period_type = str(payload.get("period_type") or "Monthly")
    factor = PERIOD_FACTORS.get(period_type, 1.0)

    units_sold_raw = _opt_float(payload.get("units_sold")) or 0.0
    sales_revenue_raw = _opt_float(payload.get("sales_revenue")) or 0.0
    avg_selling_price = (sales_revenue_raw / units_sold_raw) if units_sold_raw > 0 else _opt_float(payload.get("current_price"))

    gross_revenue = sales_revenue_raw * factor
    units = units_sold_raw * factor

    orders_returned = _opt_float(payload.get("orders_returned"))
    discount_pct = _opt_float(payload.get("discount_pct"))

    returns_value: Optional[float] = None
    if orders_returned is not None and avg_selling_price is not None:
        returns_value = orders_returned * avg_selling_price * factor

    discounts_value: Optional[float] = None
    if discount_pct is not None:
        discounts_value = gross_revenue * (discount_pct / 100.0)

    if returns_value is not None or discounts_value is not None:
        net_revenue = gross_revenue - (returns_value or 0.0) - (discounts_value or 0.0)
    else:
        net_revenue = gross_revenue

    prod_cost = _opt_float(payload.get("production_cost_per_unit")) or 0.0
    cogs = units * prod_cost
    gross_profit = net_revenue - cogs

    fixed_costs = (_opt_float(payload.get("fixed_costs")) or 0.0) * factor
    variable_costs = (_opt_float(payload.get("variable_costs")) or 0.0) * factor

    mkt_raw = _opt_float(payload.get("marketing_spend"))
    marketing = (mkt_raw * factor) if mkt_raw is not None else 0.0

    opex = fixed_costs + marketing
    operating_profit = gross_profit - opex
    # Tax and interest are ignored in v1 (stated in UI & ASSUMPTIONS.md)
    net_profit = net_revenue - variable_costs - fixed_costs - marketing

    current_price = _opt_float(payload.get("current_price")) or 0.0
    if units_sold_raw > 0 and _opt_float(payload.get("variable_costs")) is not None:
        variable_cost_per_unit = (_opt_float(payload.get("variable_costs")) or 0.0) / units_sold_raw
    else:
        variable_cost_per_unit = prod_cost

    # If variable_costs entered is just delivery/packaging and production cost is COGS, use max or prod_cost if var_per_unit < prod_cost?
    # Follow SRS Section 7.7 literally:
    # contribution_per_unit = current_price - variable_cost_per_unit
    # variable_cost_per_unit = variable_costs / units_sold if both exist, else production_cost_per_unit
    contribution_per_unit = current_price - variable_cost_per_unit
    break_even_units = ((fixed_costs + marketing) / contribution_per_unit) if contribution_per_unit > 0 else None

    expected_demand_raw = _opt_float(payload.get("expected_demand"))
    expected_units = (expected_demand_raw * factor) if expected_demand_raw is not None else None
    planned_gross_revenue = (expected_units * current_price) if (expected_units is not None and current_price > 0) else None

    margin_of_safety_pct: Optional[float] = None
    if expected_units and expected_units > 0 and break_even_units is not None:
        margin_of_safety_pct = (expected_units - break_even_units) / expected_units * 100.0
    elif contribution_per_unit <= 0:
        margin_of_safety_pct = -100.0

    # Competitor price (entry or company setup market research)
    comp_price = _opt_float(payload.get("competitor_avg_price"))
    if comp_price is None:
        competitors = mkt_setup.get("competitors") or []
        prices = [_opt_float(c.get("avg_price")) for c in competitors if isinstance(c, dict) and _opt_float(c.get("avg_price"))]
        if prices:
            comp_price = sum(prices) / len(prices)

    competitor_gap_pct: Optional[float] = None
    if comp_price and comp_price > 0 and current_price > 0:
        competitor_gap_pct = (current_price - comp_price) / comp_price * 100.0

    def _share_pct(raw_field: str) -> Optional[float]:
        val = _opt_float(payload.get(raw_field))
        if val is None or net_revenue <= 0:
            return None
        return (val * factor) / net_revenue * 100.0

    salary_share_pct = _share_pct("salaries")
    rent_share_pct = _share_pct("rent")
    utilities_share_pct = _share_pct("utilities")
    delivery_share_pct = _share_pct("delivery_expenses")
    packaging_share_pct = _share_pct("packaging_costs")
    maintenance_share_pct = _share_pct("maintenance")
    raw_material_share_pct = _share_pct("purchase_cost")
    marketing_share_pct = (marketing / net_revenue * 100.0) if (mkt_raw is not None and net_revenue > 0) else None

    new_cust_raw = _opt_float(payload.get("new_customers"))
    new_cust_monthly = (new_cust_raw * factor) if new_cust_raw is not None else None
    cac = (marketing / new_cust_monthly) if (mkt_raw is not None and new_cust_monthly and new_cust_monthly > 0) else None

    retention_pct = _opt_float(payload.get("retention_rate_pct"))
    complaints_raw = _opt_float(payload.get("complaints"))
    orders_rec_raw = _opt_float(payload.get("orders_received"))
    complaint_pct = (complaints_raw / orders_rec_raw * 100.0) if (complaints_raw is not None and orders_rec_raw and orders_rec_raw > 0) else None

    sat_raw = _opt_float(payload.get("satisfaction_score"))
    csat_pct = (sat_raw * 10.0) if sat_raw is not None else None

    wasted_qty = _opt_float(payload.get("stock_wasted_qty"))
    purchased_qty = _opt_float(payload.get("raw_material_purchased_qty"))
    wastage_pct = (wasted_qty / purchased_qty * 100.0) if (wasted_qty is not None and purchased_qty and purchased_qty > 0) else None

    volume_attainment_pct = (units / expected_units * 100.0) if (expected_units and expected_units > 0) else None

    initial_capital = _opt_float(fin_setup.get("initial_capital"))
    funding = _opt_float(fin_setup.get("funding")) or 0.0
    available_capital = (initial_capital + funding) if initial_capital is not None else None

    roi_annualised_pct = (net_profit * 12.0 / initial_capital * 100.0) if (initial_capital and initial_capital > 0) else None

    prod_cap = _opt_float(ops_setup.get("production_capacity"))
    capacity_utilisation_pct = (units / prod_cap * 100.0) if (prod_cap and prod_cap > 0) else None

    tot_emp = _opt_float(team_setup.get("total_employees"))
    req_emp = _opt_float(team_setup.get("required_employees"))
    staffing_coverage_pct = (tot_emp / req_emp * 100.0) if (tot_emp is not None and req_emp and req_emp > 0) else None

    current_demand_raw = _opt_float(payload.get("current_demand"))
    current_demand_monthly = (current_demand_raw * factor) if current_demand_raw is not None else None
    fill_rate_pct = (units / current_demand_monthly * 100.0) if (current_demand_monthly and current_demand_monthly > 0) else None

    leakage_pct: Optional[float] = None
    if gross_revenue > 0 and (returns_value is not None or discounts_value is not None):
        leakage_pct = ((returns_value or 0.0) + (discounts_value or 0.0)) / gross_revenue * 100.0

    cogs_pct = (cogs / net_revenue * 100.0) if net_revenue > 0 else None
    gross_margin_pct = (gross_profit / net_revenue * 100.0) if net_revenue > 0 else None
    operating_margin_pct = (operating_profit / net_revenue * 100.0) if net_revenue > 0 else None
    net_margin_pct = (net_profit / net_revenue * 100.0) if net_revenue > 0 else None
    fixed_cost_ratio_pct = (fixed_costs / net_revenue * 100.0) if net_revenue > 0 else None
    variable_cost_ratio_pct = (variable_costs / net_revenue * 100.0) if net_revenue > 0 else None
    contribution_margin_pct = (contribution_per_unit / current_price * 100.0) if current_price > 0 else None
    cost_plus_markup_pct = ((current_price - prod_cost) / prod_cost * 100.0) if prod_cost > 0 else None
    revenue_attainment_pct = (gross_revenue / planned_gross_revenue * 100.0) if (planned_gross_revenue and planned_gross_revenue > 0) else None

    m = 1_000_000.0
    return {
        "normalisation_factor": factor,
        "gross_revenue": round(gross_revenue, 2),
        "gross_revenue_m": gross_revenue / m,
        "planned_gross_revenue_m": (planned_gross_revenue / m) if planned_gross_revenue is not None else None,
        "units": units,
        "expected_units": expected_units,
        "current_demand_monthly": current_demand_monthly,
        "returns_value": returns_value,
        "returns_m": (returns_value / m) if returns_value is not None else None,
        "discounts_value": discounts_value,
        "discounts_m": (discounts_value / m) if discounts_value is not None else None,
        "discount_pct": discount_pct,
        "net_revenue": round(net_revenue, 2),
        "net_revenue_m": net_revenue / m,
        "cogs": round(cogs, 2),
        "cogs_m": cogs / m,
        "gross_profit": round(gross_profit, 2),
        "gross_profit_m": gross_profit / m,
        "fixed_costs": round(fixed_costs, 2),
        "fixed_costs_m": fixed_costs / m,
        "variable_costs": round(variable_costs, 2),
        "variable_costs_m": variable_costs / m,
        "marketing": round(marketing, 2) if mkt_raw is not None else None,
        "marketing_m": (marketing / m) if mkt_raw is not None else None,
        "opex": round(opex, 2),
        "opex_m": opex / m,
        "operating_profit": round(operating_profit, 2),
        "net_profit": round(net_profit, 2),
        "net_profit_m": net_profit / m,
        "net_profit_annual_m": (net_profit * 12.0) / m,
        "current_price": current_price,
        "production_cost_per_unit": prod_cost,
        "variable_cost_per_unit": variable_cost_per_unit,
        "contribution_per_unit": contribution_per_unit,
        "break_even_units": round(break_even_units, 2) if break_even_units is not None else None,
        "margin_of_safety_pct": round(margin_of_safety_pct, 2) if margin_of_safety_pct is not None else None,
        "competitor_avg_price": comp_price,
        "competitor_gap_pct": round(competitor_gap_pct, 2) if competitor_gap_pct is not None else None,
        "salary_share_pct": round(salary_share_pct, 2) if salary_share_pct is not None else None,
        "rent_share_pct": round(rent_share_pct, 2) if rent_share_pct is not None else None,
        "utilities_share_pct": round(utilities_share_pct, 2) if utilities_share_pct is not None else None,
        "delivery_share_pct": round(delivery_share_pct, 2) if delivery_share_pct is not None else None,
        "packaging_share_pct": round(packaging_share_pct, 2) if packaging_share_pct is not None else None,
        "maintenance_share_pct": round(maintenance_share_pct, 2) if maintenance_share_pct is not None else None,
        "raw_material_share_pct": round(raw_material_share_pct, 2) if raw_material_share_pct is not None else None,
        "marketing_share_pct": round(marketing_share_pct, 2) if marketing_share_pct is not None else None,
        "cac": round(cac, 2) if cac is not None else None,
        "retention_pct": round(retention_pct, 2) if retention_pct is not None else None,
        "complaint_pct": round(complaint_pct, 2) if complaint_pct is not None else None,
        "csat_pct": round(csat_pct, 2) if csat_pct is not None else None,
        "wastage_pct": round(wastage_pct, 2) if wastage_pct is not None else None,
        "volume_attainment_pct": round(volume_attainment_pct, 2) if volume_attainment_pct is not None else None,
        "revenue_attainment_pct": round(revenue_attainment_pct, 2) if revenue_attainment_pct is not None else None,
        "leakage_pct": round(leakage_pct, 2) if leakage_pct is not None else None,
        "cogs_pct": round(cogs_pct, 2) if cogs_pct is not None else None,
        "gross_margin_pct": round(gross_margin_pct, 2) if gross_margin_pct is not None else None,
        "operating_margin_pct": round(operating_margin_pct, 2) if operating_margin_pct is not None else None,
        "net_margin_pct": round(net_margin_pct, 2) if net_margin_pct is not None else None,
        "fixed_cost_ratio_pct": round(fixed_cost_ratio_pct, 2) if fixed_cost_ratio_pct is not None else None,
        "variable_cost_ratio_pct": round(variable_cost_ratio_pct, 2) if variable_cost_ratio_pct is not None else None,
        "contribution_margin_pct": round(contribution_margin_pct, 2) if contribution_margin_pct is not None else None,
        "cost_plus_markup_pct": round(cost_plus_markup_pct, 2) if cost_plus_markup_pct is not None else None,
        "roi_annualised_pct": round(roi_annualised_pct, 2) if roi_annualised_pct is not None else None,
        "total_investment_m": (initial_capital / m) if initial_capital is not None else None,
        "available_capital": available_capital,
        "available_capital_m": (available_capital / m) if available_capital is not None else None,
        "production_capacity": prod_cap,
        "capacity_utilisation_pct": round(capacity_utilisation_pct, 2) if capacity_utilisation_pct is not None else None,
        "staffing_coverage_pct": round(staffing_coverage_pct, 2) if staffing_coverage_pct is not None else None,
        "fill_rate_pct": round(fill_rate_pct, 2) if fill_rate_pct is not None else None,
        "supplier_cost_change_pct": _opt_float(payload.get("supplier_cost_change_pct")),
        "supplier_delay_days": _opt_float(payload.get("supplier_delay_days")),
    }
