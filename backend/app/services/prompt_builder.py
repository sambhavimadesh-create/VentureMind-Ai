"""AI guidance prompt template builder and web reference search links (Section 11)."""
from typing import Any, Optional
from urllib.parse import quote_plus


def format_inr(value: Any) -> str:
    if value is None:
        return "N/A"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    sign = "-" if num < 0 else ""
    num = abs(num)
    whole = int(round(num))
    s = str(whole)
    if len(s) <= 3:
        grouped = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        grouped = ",".join(reversed(groups)) + "," + last3
    return f"{sign}₹{grouped}"


def build_ai_prompt(
    company_name: str,
    industry: str,
    location: str,
    target_customers: str,
    entry_payload: Optional[dict[str, Any]],
    sim_results: Optional[dict[str, Any]],
    viability_score: Optional[float],
    top_alerts: list[dict[str, Any]],
) -> str:
    entry = entry_payload or {}
    sim = sim_results or {}
    insights = sim.get("insights", [])

    lines = [
        f"Startup: {company_name} ({industry or 'General'})",
        f"Location: {location or 'India'} | Target Customers: {target_customers or 'Early adopters'}",
        "",
        "Latest Operating Metrics:",
        f"- Selling Price: {format_inr(entry.get('current_price'))} | Unit Cost: {format_inr(entry.get('production_cost_per_unit'))}",
        f"- Units Sold: {entry.get('units_sold', 'N/A')} | Revenue: {format_inr(entry.get('sales_revenue'))}",
        f"- Fixed Costs: {format_inr(entry.get('fixed_costs'))} | Variable Costs: {format_inr(entry.get('variable_costs'))} | Marketing: {format_inr(entry.get('marketing_spend'))}",
        "",
        f"Monte Carlo Simulation ({sim.get('horizon_months', 36)} months, {sim.get('num_runs', 10000)} runs):",
        f"- Expected Cumulative Revenue: {format_inr(sim.get('expected_revenue'))}",
        f"- Modeled Success Probability: {sim.get('success_probability', 'N/A')}% | Probability of Loss: {sim.get('probability_of_loss', 'N/A')}%",
        f"- Maximum Potential Loss (P5 Drawdown): {format_inr(sim.get('max_potential_loss'))}",
        f"- Break-even: {sim.get('break_even_units_month', 'N/A')} units/mo | Payback Month: {sim.get('payback_month_median') or 'Not reached within horizon'}",
        f"- Viability Score: {viability_score if viability_score is not None else 'N/A'} / 100",
    ]

    if insights:
        lines.append("")
        lines.append("Key Simulation Risks:")
        for ins in insights[:3]:
            lines.append(f"- {ins.get('title')}: {ins.get('text')}")

    if top_alerts:
        lines.append("")
        lines.append("Top Business Rule Alerts:")
        for al in top_alerts[:5]:
            lines.append(f"- [{al.get('severity')}] {al.get('title')}: {al.get('corrective_action') or al.get('message')}")

    lines.extend([
        "",
        "Act as a startup advisor. Review this simulation, challenge the assumptions, and give me a prioritised 90-day action plan, pricing suggestions, cost-reduction ideas, and the top 5 risks with mitigations. Explain in simple language.",
    ])

    prompt = "\n".join(lines)
    if len(prompt) > 3450:
        prompt = prompt[:3440].rsplit("\n", 1)[0]
    return prompt


def build_web_references(
    company_name: str,
    industry: str,
    location: str,
    product_desc: str,
    competitors: list[str],
) -> list[dict[str, str]]:
    ind = industry or "startup"
    loc = location or "India"
    prod = product_desc or company_name or ind
    comp_str = " ".join(competitors[:3]) if competitors else f"{ind} competitors"

    queries = [
        ("Competitors", f"{prod} competitors {comp_str} {loc}"),
        ("Similar Business Models", f"successful {ind} startup business models case study {loc}"),
        ("Industry Reports", f"{ind} market size growth report India 2026"),
        ("Market Trends", f"{ind} consumer demand trends India 2026"),
        ("Startup Case Studies", f"{ind} startup unit economics profitability case study India"),
        ("Regulations & Licences (India)", f"{ind} business licences GST FSSAI compliance requirements India"),
    ]
    return [
        {"label": label, "url": f"https://www.google.com/search?q={quote_plus(q)}"}
        for label, q in queries
    ]
