# VentureMind AI — Assumptions & Design Notes

- GST classification of sectors is **not** applied automatically (per Section 7.1); GST rates depend on HSN/SAC and notifications, and legal/GST rows are advisory only.
- Sector sheets (`S30`, `S32`, `S33`, `S34`, `S38`) in `rulebook.xlsx` do not have a dedicated `Direction` column like `COMMON_RULE_MASTER`; the importer infers `direction` (`min` vs `max`) automatically from the ordering of the three thresholds (`thr_warning > thr_critical` → `min`, `thr_warning < thr_critical` → `max`) and the `Severity Logic` text.
- Only the 5 target sector sheets (`S30`, `S32`, `S33`, `S34`, `S38`) are imported by default; additional sector sheets can be imported via `python scripts/import_rulebook.py --sectors S01,S34,...`.
- Numeric business rule thresholds from the Excel rule book are illustrative defaults for early-stage Indian startups and are configurable in Settings → Rule Book; they are not statutory benchmarks.
- Legal and GST rules from `REGULATORY_COMPLIANCE` and `GST_RULE_MASTER` are displayed with verification status and official source URLs for awareness only and are not evaluated automatically in v1 (no GSTIN/PAN/licence fields).
- Tax, interest, depreciation, and loan repayments are excluded from monthly net profit and Monte Carlo cash flows in v1 (stated in the UI and prompt).
- Period normalisation uses `Daily = 30`, `Weekly = 4.33`, and `Monthly = 1`; percentage and per-unit fields are never scaled.
- Monte Carlo demand shocks use `TruncatedNormal(mean=1.0, sd=market_uncertainty, min=0.3, max=1.7)`; price and unit cost shocks use Lognormal distributions with `sigma_ln=0.08` and `0.10` respectively, plus `0.3%/month` cost inflation.
- Marketing elasticity in simulation defaults to `(marketing_budget / base_marketing)^0.15` (or `1.2` if base marketing was 0 and a budget > 0 is tested).
- Competitor price elasticity in simulation defaults to `(1 + price_gap)^(-1.2)` bounded to `[0.35, 2.0]` where `price_gap = (own_price - effective_competitor_price) / effective_competitor_price`.
- If `production_capacity` is not yet configured in Company Setup → Operations, simulation capacity defaults to `1.5 × expected_monthly_demand`.
- Category viability weights follow the rule book README (`Cash 0.20, Financial 0.18, Sector-specific 0.12, Risk 0.10, Pricing 0.08, Cost 0.08, Operations 0.07, Marketing 0.07, Workforce 0.05, Inventory 0.03, Growth 0.02`); categories with zero evaluated rules are skipped and remaining weights are re-normalised to sum to 1.0.
- The Simulation Centre map uses a built-in deterministic India city coordinate lookup (`CompanyMap.tsx`) rather than external map tile servers so it renders reliably offline or on restricted hackathon Wi-Fi without inventing fake competitor locations.
- `DATABASE_URL` in `.env.example` targets MySQL 8 (`mysql+pymysql://...`), and `db/schema.sql` provides the full MySQL 8 InnoDB `utf8mb4` schema; SQLAlchemy models remain compatible with SQLite as a zero-install local fallback during offline development/testing.
