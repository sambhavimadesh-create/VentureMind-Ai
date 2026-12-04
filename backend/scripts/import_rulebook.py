"""Import Startup Validation Business Engine Rule Book (Excel) into the database.

Usage:
    python scripts/import_rulebook.py
    python scripts/import_rulebook.py --sectors S30,S32,S33,S34,S38 --excel ../data/rulebook.xlsx
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Optional

import openpyxl

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import CONFIG_DIR, DATA_DIR  # noqa: E402
from app.database import SessionLocal, init_db  # noqa: E402
from app.models import (  # noqa: E402
    Formula,
    MCVariable,
    NotificationTemplate,
    Rule,
    RuleAssumption,
    Sector,
)

THRESHOLD_RE = re.compile(
    r"^\s*(-?\d+(?:\.\d+)?)\s*/\s*(-?\d+(?:\.\d+)?)\s*/\s*(-?\d+(?:\.\d+)?)\s*(?:\((.+)\))?\s*$"
)


def parse_thresholds(text: Any) -> tuple[Optional[float], Optional[float], Optional[float], Optional[str], str]:
    if text is None:
        return None, None, None, None, "manual"
    raw = str(text).strip()
    if not raw or raw.lower().startswith(("n/a", "per ")):
        return None, None, None, raw or None, "advisory"
    match = THRESHOLD_RE.match(raw)
    if not match:
        return None, None, None, raw, "manual"
    w, h, c = float(match.group(1)), float(match.group(2)), float(match.group(3))
    unit = (match.group(4) or "").strip() or None
    return w, h, c, unit, "parsed"


def infer_direction(thr_w: Optional[float], thr_h: Optional[float], thr_c: Optional[float], severity_logic: str = "") -> Optional[str]:
    if thr_w is not None and thr_c is not None:
        if thr_w > thr_c:
            return "min"
        if thr_w < thr_c:
            return "max"
    if "<" in severity_logic:
        return "min"
    if ">" in severity_logic:
        return "max"
    return None


def parse_inputs_list(raw_inputs: Any) -> list[str]:
    if not raw_inputs:
        return []
    text = str(raw_inputs).strip()
    if text.lower().startswith("see formula"):
        return []
    return [tok.strip() for tok in text.split(",") if tok.strip()]


def infer_authority_type(authority_text: str) -> str:
    low = authority_text.lower()
    if "internal" in low or "assumption" in low or "benchmark" in low:
        return "internal"
    return "government"


def find_field_link(required_inputs: list[str], field_mapping: dict[str, str], rule_id: str, implemented: dict[str, Any]) -> Optional[str]:
    if rule_id in implemented and implemented[rule_id].get("field_link"):
        return implemented[rule_id]["field_link"]
    for inp in required_inputs:
        if inp in field_mapping:
            return field_mapping[inp]
    return None


def upsert_rule(db, data: dict[str, Any]) -> None:
    existing = db.get(Rule, data["rule_id"])
    if existing:
        for k, v in data.items():
            # Preserve user-edited thresholds/active state if already customised?
            # On re-import, reset mandatory rule structure while keeping custom edits safe if needed;
            # SRS says upsert by Rule ID and re-runnable without duplicates.
            setattr(existing, k, v)
    else:
        db.add(Rule(**data))


def import_rulebook(excel_path: Path, sector_codes: list[str]) -> dict[str, Any]:
    init_db()
    wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=True)

    with open(CONFIG_DIR / "field_mapping.json", "r", encoding="utf-8") as f:
        mapping_cfg = json.load(f)
    with open(CONFIG_DIR / "implemented_rules.json", "r", encoding="utf-8") as f:
        impl_cfg = json.load(f)["implemented_rules"]

    input_to_metric = mapping_cfg.get("excel_input_to_metric", {})
    input_to_link = mapping_cfg.get("excel_input_to_field_link", {})

    db = SessionLocal()
    manual_rows: list[str] = []
    counts_by_type = Counter()
    counts_by_category = Counter()
    counts_by_authority = Counter()

    try:
        # 1. SECTOR_REGISTER
        sector_meta: dict[str, dict[str, Any]] = {}
        ws_sr = wb["SECTOR_REGISTER"]
        for i, row in enumerate(ws_sr.iter_rows(values_only=True)):
            if i == 0 or not row[0]:
                continue
            sid = str(row[0]).strip()
            sector_meta[sid] = {
                "sector_id": sid,
                "gst_group_id": str(row[1]).strip() if row[1] else None,
                "name": str(row[2]).strip() if row[2] else sid,
                "examples": str(row[3]).strip() if row[3] else None,
                "business_model": str(row[4]).strip() if row[4] else None,
                "considerations": str(row[5]).strip() if row[5] else None,
                "model_type": str(row[6]).strip() if row[6] else None,
                "worksheet_name": str(row[11]).strip() if row[11] else None,
            }

        for sid in sector_codes:
            meta = sector_meta.get(sid)
            if not meta:
                continue
            profile_data: dict[str, str] = {}
            ws_name = meta.get("worksheet_name")
            if ws_name and ws_name in wb.sheetnames:
                ws_sec = wb[ws_name]
                for i, r in enumerate(ws_sec.iter_rows(values_only=True)):
                    if i == 0 or not r[0]:
                        continue
                    sec_label = str(r[0]).strip()
                    if sec_label.startswith("A."):
                        key = str(r[2] or r[1] or f"row_{i}").strip()
                        val = str(r[5] or "").strip()
                        profile_data[key] = val
                    elif sec_label.startswith("C.") and r[1]:
                        rid = str(r[1]).strip()
                        w, h, c, unit, pstat = parse_thresholds(r[9])
                        sev_logic = str(r[12] or "")
                        direction = infer_direction(w, h, c, sev_logic)
                        req_inputs = parse_inputs_list(r[6])
                        auth_text = str(r[4] or "Internal / Industry Benchmark Assumption").strip()
                        auth_type = infer_authority_type(auth_text)
                        rule_data = {
                            "rule_id": rid,
                            "name": str(r[2] or rid).strip(),
                            "type": "sector",
                            "category": str(r[3] or "Sector-Specific").strip(),
                            "authority_text": auth_text,
                            "authority_type": auth_type,
                            "sector_id": sid,
                            "applies_to": meta.get("model_type") or "ALL",
                            "required_inputs": req_inputs,
                            "formula_id": str(r[7]).strip() if r[7] else None,
                            "formula_text": str(r[8]).strip() if r[8] else None,
                            "direction": direction,
                            "thr_warning": w,
                            "thr_high": h,
                            "thr_critical": c,
                            "unit": unit,
                            "message_template": str(r[16]).strip() if r[16] else None,
                            "corrective_action": str(r[17]).strip() if r[17] else None,
                            "financial_impact": str(r[14]).strip() if r[14] else None,
                            "operational_impact": str(r[15]).strip() if r[15] else None,
                            "field_link_key": find_field_link(req_inputs, input_to_link, rid, impl_cfg),
                            "priority_boost": 0,
                            "is_mandatory": True,
                            "is_active": True,
                            "verification_status": str(r[21]).strip() if len(r) > 21 and r[21] else None,
                            "source_url": None,
                            "effective_date": str(r[19]).split(" ")[0] if len(r) > 19 and r[19] else None,
                            "version": str(r[20]).strip() if len(r) > 20 and r[20] else "1.0.0",
                            "parse_status": pstat,
                            "created_by": "rulebook",
                        }
                        upsert_rule(db, rule_data)
                        if pstat == "manual":
                            manual_rows.append(rid)
                        counts_by_type["sector"] += 1
                        counts_by_category[rule_data["category"]] += 1
                        counts_by_authority[auth_type] += 1

            sec_obj = db.get(Sector, sid)
            if sec_obj:
                for k, v in meta.items():
                    setattr(sec_obj, k, v)
                sec_obj.profile_data = profile_data
            else:
                db.add(Sector(**meta, profile_data=profile_data))

        # 2. COMMON_RULE_MASTER
        ws_cmn = wb["COMMON_RULE_MASTER"]
        for i, r in enumerate(ws_cmn.iter_rows(values_only=True)):
            if i == 0 or not r[0]:
                continue
            try:
                rid = str(r[0]).strip()
                w, h, c, unit, pstat = parse_thresholds(r[10])
                direction = str(r[9]).strip().lower() if r[9] else infer_direction(w, h, c, str(r[13] or ""))
                req_inputs = parse_inputs_list(r[6])
                auth_text = str(r[4] or "Internal Business Assumption").strip()
                auth_type = infer_authority_type(auth_text)
                rule_data = {
                    "rule_id": rid,
                    "name": str(r[1] or rid).strip(),
                    "type": "common",
                    "category": str(r[3] or "General").strip(),
                    "authority_text": auth_text,
                    "authority_type": auth_type,
                    "sector_id": None,
                    "applies_to": str(r[22]).strip() if len(r) > 22 and r[22] else "ALL",
                    "required_inputs": req_inputs,
                    "formula_id": str(r[7]).strip() if r[7] else None,
                    "formula_text": str(r[8]).strip() if r[8] else None,
                    "direction": direction,
                    "thr_warning": w,
                    "thr_high": h,
                    "thr_critical": c,
                    "unit": unit,
                    "message_template": str(r[17]).strip() if r[17] else None,
                    "corrective_action": str(r[18]).strip() if r[18] else None,
                    "financial_impact": str(r[15]).strip() if r[15] else None,
                    "operational_impact": str(r[16]).strip() if r[16] else None,
                    "field_link_key": find_field_link(req_inputs, input_to_link, rid, impl_cfg),
                    "priority_boost": 0,
                    "is_mandatory": True,
                    "is_active": True,
                    "verification_status": "Internal assumption (configurable)",
                    "source_url": None,
                    "effective_date": str(r[20]).split(" ")[0] if len(r) > 20 and r[20] else None,
                    "version": str(r[21]).strip() if len(r) > 21 and r[21] else "1.0.0",
                    "parse_status": pstat,
                    "created_by": "rulebook",
                }
                upsert_rule(db, rule_data)
                if pstat == "manual":
                    manual_rows.append(rid)
                counts_by_type["common"] += 1
                counts_by_category[rule_data["category"]] += 1
                counts_by_authority[auth_type] += 1
            except Exception as exc:
                manual_rows.append(f"{r[0]} (error: {exc})")

        # 3. REGULATORY_COMPLIANCE (advisory legal rules)
        ws_reg = wb["REGULATORY_COMPLIANCE"]
        for i, r in enumerate(ws_reg.iter_rows(values_only=True)):
            if i == 0 or not r[0]:
                continue
            rid = str(r[0]).strip()
            req_inputs = parse_inputs_list(r[6])
            rule_data = {
                "rule_id": rid,
                "name": str(r[1] or rid).strip(),
                "type": "legal",
                "category": str(r[18] or "Regulatory Compliance").strip(),
                "authority_text": str(r[2] or "Government / Statutory").strip(),
                "authority_type": "government",
                "sector_id": None,
                "applies_to": str(r[17] or "ALL").strip(),
                "required_inputs": req_inputs,
                "formula_id": None,
                "formula_text": str(r[4]).strip() if r[4] else None,
                "direction": None,
                "thr_warning": None,
                "thr_high": None,
                "thr_critical": None,
                "unit": "advisory",
                "message_template": str(r[11]).strip() if r[11] else None,
                "corrective_action": str(r[12]).strip() if r[12] else None,
                "financial_impact": str(r[9]).strip() if r[9] else None,
                "operational_impact": str(r[5]).strip() if r[5] else None,
                "field_link_key": None,
                "priority_boost": 0,
                "is_mandatory": True,
                "is_active": True,
                "verification_status": str(r[16]).strip() if r[16] else "Requires Verification",
                "source_url": str(r[13]).strip() if r[13] else None,
                "effective_date": str(r[14]).split(" ")[0] if r[14] else None,
                "version": str(r[20]).strip() if len(r) > 20 and r[20] else "1.0.0",
                "parse_status": "advisory",
                "created_by": "rulebook",
            }
            upsert_rule(db, rule_data)
            counts_by_type["legal"] += 1
            counts_by_category[rule_data["category"]] += 1
            counts_by_authority["government"] += 1

        # 4. GST_RULE_MASTER (advisory legal rules)
        ws_gst = wb["GST_RULE_MASTER"]
        for i, r in enumerate(ws_gst.iter_rows(values_only=True)):
            if i == 0 or not r[0]:
                continue
            rid = str(r[0]).strip()
            req_inputs = parse_inputs_list(r[6])
            rule_data = {
                "rule_id": rid,
                "name": str(r[1] or rid).strip(),
                "type": "legal",
                "category": str(r[18] or "GST").strip(),
                "authority_text": str(r[3] or "CBIC / GST Council").strip(),
                "authority_type": "government",
                "sector_id": None,
                "applies_to": str(r[15] or "ALL").strip(),
                "required_inputs": req_inputs,
                "formula_id": None,
                "formula_text": str(r[4]).strip() if r[4] else None,
                "direction": None,
                "thr_warning": None,
                "thr_high": None,
                "thr_critical": None,
                "unit": "advisory",
                "message_template": str(r[10]).strip() if r[10] else None,
                "corrective_action": str(r[11]).strip() if r[11] else None,
                "financial_impact": str(r[17]).strip() if len(r) > 17 and r[17] else None,
                "operational_impact": str(r[5]).strip() if r[5] else None,
                "field_link_key": None,
                "priority_boost": 0,
                "is_mandatory": True,
                "is_active": True,
                "verification_status": str(r[14]).strip() if r[14] else "Requires Verification",
                "source_url": str(r[12]).strip() if r[12] else None,
                "effective_date": str(r[13]).split(" ")[0] if r[13] else None,
                "version": str(r[19]).strip() if len(r) > 19 and r[19] else "1.0.0",
                "parse_status": "advisory",
                "created_by": "rulebook",
            }
            upsert_rule(db, rule_data)
            counts_by_type["legal"] += 1
            counts_by_category[rule_data["category"]] += 1
            counts_by_authority["government"] += 1

        # 5. FORMULA_LIBRARY
        ws_frm = wb["FORMULA_LIBRARY"]
        for i, r in enumerate(ws_frm.iter_rows(values_only=True)):
            if i == 0 or not r[0]:
                continue
            fid = str(r[0]).strip()
            existing_f = db.get(Formula, fid)
            fdata = {
                "formula_id": fid,
                "name": str(r[1] or fid).strip(),
                "expression": str(r[2] or "").strip(),
                "variables_def": str(r[3]).strip() if r[3] else None,
                "applicable_sector": str(r[4]).strip() if r[4] else None,
                "unit": str(r[5]).strip() if r[5] else None,
                "notes": str(r[7]).strip() if len(r) > 7 and r[7] else None,
            }
            if existing_f:
                for k, v in fdata.items():
                    setattr(existing_f, k, v)
            else:
                db.add(Formula(**fdata))

        # 6. MONTE_CARLO_VARIABLES
        ws_mc = wb["MONTE_CARLO_VARIABLES"]
        for i, r in enumerate(ws_mc.iter_rows(values_only=True)):
            if i == 0 or not r[0]:
                continue
            vid = str(r[0]).strip()
            existing_mc = db.get(MCVariable, vid)
            mcdata = {
                "variable_id": vid,
                "name": str(r[1] or vid).strip(),
                "description": str(r[2]).strip() if r[2] else None,
                "applicable_sector": str(r[3]).strip() if r[3] else None,
                "variable_type": str(r[4]).strip() if r[4] else None,
                "input_source": str(r[5]).strip() if r[5] else None,
                "unit": str(r[6]).strip() if r[6] else None,
                "fixed_or_uncertain": str(r[7]).strip() if r[7] else None,
                "distribution": str(r[8]).strip() if r[8] else None,
                "parameters": str(r[9]).strip() if r[9] else None,
                "min_value": str(r[10]).strip() if r[10] is not None else None,
                "max_value": str(r[11]).strip() if r[11] is not None else None,
                "correlation": str(r[12]).strip() if r[12] else None,
                "related_rule_ids": str(r[13]).strip() if r[13] else None,
                "notes": str(r[14]).strip() if len(r) > 14 and r[14] else None,
            }
            if existing_mc:
                for k, v in mcdata.items():
                    setattr(existing_mc, k, v)
            else:
                db.add(MCVariable(**mcdata))

        # 7. NOTIFICATION_MATRIX (dedup by rule_id + severity)
        ws_nm = wb["NOTIFICATION_MATRIX"]
        seen_notif: set[tuple[str, str]] = set()
        for i, r in enumerate(ws_nm.iter_rows(values_only=True)):
            if i == 0 or not r[0] or not r[4]:
                continue
            rid = str(r[0]).strip()
            sev = str(r[4]).strip().upper()
            if (rid, sev) in seen_notif:
                continue
            seen_notif.add((rid, sev))
            existing_n = (
                db.query(NotificationTemplate)
                .filter(NotificationTemplate.rule_id == rid, NotificationTemplate.severity == sev)
                .first()
            )
            ndata = {
                "rule_id": rid,
                "severity": sev,
                "title": str(r[5] or f"{sev}: {rid}").strip()[:255],
                "message": str(r[6] or "").strip(),
                "financial_impact": str(r[7]).strip() if r[7] else None,
                "operational_impact": str(r[8]).strip() if r[8] else None,
                "corrective_action": str(r[9]).strip() if r[9] else None,
                "display_conditions": str(r[10]).strip() if r[10] else None,
            }
            if existing_n:
                for k, v in ndata.items():
                    setattr(existing_n, k, v)
            else:
                db.add(NotificationTemplate(**ndata))

        # 8. RULE_ASSUMPTIONS_AND_BENCHMARKS
        ws_ra = wb["RULE_ASSUMPTIONS_AND_BENCHMARKS"]
        for i, r in enumerate(ws_ra.iter_rows(values_only=True)):
            if i == 0 or not r[0] or not r[1]:
                continue
            aid = str(r[0]).strip()
            rid = str(r[1]).strip()
            val_text = str(r[3]).strip() if r[3] is not None else ""
            w, h, c, _, _ = parse_thresholds(f"{val_text} ({r[4] or ''})" if val_text else None)
            existing_a = db.get(RuleAssumption, aid)
            adata = {
                "assumption_id": aid,
                "rule_id": rid,
                "assumption_name": str(r[2]).strip() if r[2] else None,
                "default_value_text": val_text or None,
                "default_thr_warning": w,
                "default_thr_high": h,
                "default_thr_critical": c,
                "unit": str(r[4]).strip() if r[4] else None,
                "reason": str(r[5]).strip() if r[5] else None,
                "source": str(r[6]).strip() if r[6] else None,
                "configurable": str(r[7] or "").strip().lower() == "yes",
            }
            if existing_a:
                for k, v in adata.items():
                    setattr(existing_a, k, v)
            else:
                db.add(RuleAssumption(**adata))

        db.commit()

        # Coverage report
        all_rules = db.query(Rule).all()
        evaluable_now = 0
        insufficient_unmapped = 0
        pending_formula = 0
        advisory_legal = 0
        for rule in all_rules:
            if rule.type == "legal":
                advisory_legal += 1
            elif rule.rule_id in impl_cfg:
                evaluable_now += 1
            else:
                reqs = rule.required_inputs or []
                if reqs and all(inp in input_to_metric for inp in reqs):
                    pending_formula += 1
                else:
                    insufficient_unmapped += 1

        summary = {
            "total_rules": len(all_rules),
            "by_type": dict(counts_by_type),
            "by_category": dict(counts_by_category),
            "by_authority": dict(counts_by_authority),
            "manual_parse_rows": manual_rows,
            "coverage": {
                "implemented_evaluable": evaluable_now,
                "advisory_legal": advisory_legal,
                "insufficient_unmapped_inputs": insufficient_unmapped,
                "formula_pending": pending_formula,
            },
        }
        return summary
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Import VentureMind Rule Book Excel into DB.")
    parser.add_argument("--excel", default=str(DATA_DIR / "rulebook.xlsx"), help="Path to rulebook.xlsx")
    parser.add_argument("--sectors", default="S30,S32,S33,S34,S38", help="Comma-separated sector IDs to import")
    args = parser.parse_args()

    sector_codes = [s.strip().upper() for s in args.sectors.split(",") if s.strip()]
    summary = import_rulebook(Path(args.excel), sector_codes)

    print("\n=== VentureMind Rulebook Import Summary ===")
    print(f"Total rules in DB: {summary['total_rules']}")
    print("Rules by type:", json.dumps(summary["by_type"], indent=2))
    print("Rules by authority:", json.dumps(summary["by_authority"], indent=2))
    print("Rules by category:", json.dumps(summary["by_category"], indent=2))
    print("Manual/unparseable rows:", summary["manual_parse_rows"] or "None")
    print("Coverage report:", json.dumps(summary["coverage"], indent=2))


if __name__ == "__main__":
    main()
