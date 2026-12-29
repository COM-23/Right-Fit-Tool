#!/usr/bin/env python3
"""
Exports the complete RightFit USA dataset (all 297 universities, all 28,555 courses,
tuition/application fees, deadlines, intakes, test cutoffs, active living benchmarks)
merged side-by-side with cleaned live scraped rows from data_usa/usa_manager_report.csv.
"""

from __future__ import annotations

import csv
import json
import sqlite3
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
DB_PATH = REPO_ROOT / "rightfit.db"
SETTINGS_PATH = REPO_ROOT / "backend" / "app" / "data" / "system_settings.json"
DATA_DIR = SCRIPT_DIR / "data_usa"
SCRAPED_CSV = DATA_DIR / "usa_manager_report.csv"


def _city_key(city: str) -> str:
    return (city or "").split(",")[0].strip().lower()


def _flag_scraped_row(r: Dict[str, str]) -> tuple[bool, str]:
    mode = (r.get("mode") or "").strip()
    uni = (r.get("university_name") or "").strip()
    city = (r.get("city") or "").strip()
    url = (r.get("source_url") or "").strip().lower()
    unit = (r.get("billing_unit") or "").strip()
    try:
        amt = float(r.get("amount") or 0)
    except ValueError:
        amt = 0.0

    # Hard drop non-housing leaks (meal plans, commuter-only pages; keep housing-dining pages)
    if mode == "accommodation" and any(k in url for k in ("meal-plan", "meal_plan", "commuter")):
        return False, "DROPPED_MEAL_PLAN_NOT_HOUSING"

    flags: List[str] = []
    if mode == "city-pbsa":
        if city.lower() == "boston" and amt > 2500:
            flags.append("CHECK_HIGH_PBSA_OUTLIER")
        if city.lower() in ("san francisco", "berkeley"):
            flags.append("SHARED_SF_BAY_METRO_POOL")
        elif city.lower() in ("newark", "brooklyn", "hoboken", "montclair"):
            flags.append("SHARED_NYC_METRO_POOL")
        elif city.lower() in ("fullerton", "irvine"):
            flags.append("SHARED_OC_METRO_POOL")
    elif mode == "accommodation":
        if unit == "per_week":
            flags.append("CHECK_BILLING_UNIT_WEEKLY_VS_MONTHLY")
    elif mode == "uni-tuition":
        if amt < 18000:
            flags.append("CHECK_SEMESTER_VS_ANNUAL_RATE")
        if "tuition2026" in url or "2026" in url:
            flags.append("CHECK_YEAR_2026_VS_2027")
        if "undergraduate" in url:
            flags.append("UG_SPECIFIC_PAGE")
        elif "graduate" in url:
            flags.append("PG_SPECIFIC_PAGE")
    return True, "; ".join(flags) if flags else "CLEAN"


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load active city benchmarks from system_settings.json
    settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    active_city_rent: Dict[str, float] = {}
    for k, v in (settings.get("city_living_benchmarks") or {}).items():
        if isinstance(v, dict) and str(v.get("country") or "").strip().lower() == "united states":
            ck = _city_key(str(v.get("city") or ""))
            if ck and v.get("monthly_rent_local") is not None:
                active_city_rent[ck] = float(v["monthly_rent_local"])

    # 2. Load & clean live scraped CSV
    cleaned_scraped: List[Dict[str, str]] = []
    dropped_scraped = 0
    live_pbsa: Dict[str, Dict[str, str]] = {}
    live_acc: Dict[str, Dict[str, str]] = {}
    live_tui: Dict[str, Dict[str, str]] = {}
    if SCRAPED_CSV.exists() and SCRAPED_CSV.stat().st_size > 0:
        with SCRAPED_CSV.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                keep, flag = _flag_scraped_row(row)
                if not keep:
                    dropped_scraped += 1
                    continue
                row["review_flag"] = flag
                cleaned_scraped.append(row)
                mode = (row.get("mode") or "").strip()
                if mode == "city-pbsa":
                    live_pbsa[_city_key(row.get("city") or "")] = row
                elif mode == "accommodation":
                    live_acc[(row.get("university_name") or "").strip().lower()] = row
                elif mode == "uni-tuition":
                    live_tui[(row.get("university_name") or "").strip().lower()] = row

    scraped_clean_path = DATA_DIR / "usa_scraped_cleaned.csv"
    if cleaned_scraped:
        fields = list(cleaned_scraped[0].keys())
        with scraped_clean_path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(cleaned_scraped)

    # 3. Read all USA universities & courses from rightfit.db
    con = sqlite3.connect(str(DB_PATH))
    con.row_factory = sqlite3.Row
    try:
        unis = [
            dict(r)
            for r in con.execute(
                """
                SELECT id, name, country, city, qs_ranking, official_website,
                       public_or_private, campus_setting,
                       annual_accommodation_local, accommodation_currency, accommodation_source_url
                FROM universities
                WHERE lower(trim(country)) = 'united states'
                ORDER BY qs_ranking IS NULL, qs_ranking ASC, name ASC
                """
            ).fetchall()
        ]
        courses = [
            dict(r)
            for r in con.execute(
                """
                SELECT c.program_id, u.id AS university_id, u.name AS university_name,
                       u.city, u.qs_ranking, u.official_website,
                       c.course_name, c.degree_level, c.specialisation, c.duration_months,
                       c.tuition_fee_currency, c.annual_tuition_fee, c.annual_tuition_fee_inr,
                       c.spring_tuition_fee, c.initial_deposit_required,
                       c.application_fee_amount, c.application_fee_currency, c.app_fee_waiver_available,
                       c.application_deadline_fall, c.application_deadline_spring,
                       c.intake_availability, c.intake_status,
                       c.min_ug_percentage, c.min_12th_pct,
                       c.min_ielts_overall, c.min_ielts_subscore,
                       c.min_toefl_overall, c.min_duolingo_overall, c.min_pte_overall,
                       c.gre_required, c.min_gre_quant, c.gmat_required,
                       c.max_backlogs_allowed, c.max_academic_gap_years,
                       c.work_experience_min_months,
                       c.confidence_level, c.source_url, c.last_verified_at
                FROM courses c
                JOIN universities u ON c.university_id = u.id
                WHERE lower(trim(u.country)) = 'united states'
                ORDER BY u.qs_ranking IS NULL, u.qs_ranking ASC, u.name ASC, c.degree_level ASC, c.course_name ASC
                """
            ).fetchall()
        ]
    finally:
        con.close()

    # 4. Write complete courses CSV (28,555 rows)
    course_fields = [
        "program_id", "university_name", "city", "qs_ranking",
        "course_name", "degree_level", "specialisation", "duration_months",
        "tuition_fee_currency", "annual_tuition_fee", "annual_tuition_fee_inr",
        "spring_tuition_fee", "initial_deposit_required",
        "application_fee_amount", "application_fee_currency", "app_fee_waiver_available",
        "application_deadline_fall", "application_deadline_spring",
        "intake_availability", "intake_status",
        "min_ug_percentage", "min_12th_pct",
        "min_ielts_overall", "min_ielts_subscore",
        "min_toefl_overall", "min_duolingo_overall", "min_pte_overall",
        "gre_required", "min_gre_quant", "gmat_required",
        "max_backlogs_allowed", "max_academic_gap_years", "work_experience_min_months",
        "confidence_level", "source_url", "official_website", "last_verified_at",
        "active_city_rent_usd_mo", "live_pbsa_rent_usd_mo",
        "live_uni_accommodation", "live_uni_accommodation_url",
        "live_uni_tuition_usd_yr", "live_uni_tuition_url",
        "review_flag",
    ]
    by_uni: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    courses_csv_path = DATA_DIR / "usa_complete_courses.csv"
    with courses_csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=course_fields)
        w.writeheader()
        for c in courses:
            by_uni[c["university_id"]].append(c)
            ck = _city_key(c.get("city") or "")
            uk = (c.get("university_name") or "").strip().lower()
            pbsa = live_pbsa.get(ck)
            acc = live_acc.get(uk)
            tui = live_tui.get(uk)
            flags: List[str] = []
            if str(c.get("confidence_level") or "").upper() != "OFFICIAL":
                flags.append("NEEDS_OFFICIAL_VERIFICATION")
            if not c.get("application_fee_amount") and not c.get("app_fee_waiver_available"):
                flags.append("MISSING_APP_FEE")
            if acc and acc.get("review_flag") != "CLEAN":
                flags.append(f"ACC:{acc['review_flag']}")
            if tui and tui.get("review_flag") != "CLEAN":
                flags.append(f"TUI:{tui['review_flag']}")
            if pbsa and pbsa.get("review_flag") != "CLEAN":
                flags.append(f"PBSA:{pbsa['review_flag']}")

            out = {k: c.get(k, "") for k in course_fields}
            out["active_city_rent_usd_mo"] = active_city_rent.get(ck, "")
            out["live_pbsa_rent_usd_mo"] = pbsa.get("amount", "") if pbsa else ""
            out["live_uni_accommodation"] = (
                f"{acc.get('currency', '')} {acc.get('amount', '')} {acc.get('billing_unit', '')}".strip()
                if acc else ""
            )
            out["live_uni_accommodation_url"] = acc.get("source_url", "") if acc else ""
            out["live_uni_tuition_usd_yr"] = tui.get("amount", "") if tui else ""
            out["live_uni_tuition_url"] = tui.get("source_url", "") if tui else ""
            out["review_flag"] = "; ".join(flags)
            w.writerow(out)

    # 5. Write manager-ready per-university summary CSV (297 rows)
    uni_fields = [
        "university_name", "city", "qs_ranking", "public_or_private", "official_website",
        "total_courses", "open_courses", "ug_courses", "pg_courses",
        "catalog_tuition_min_usd", "catalog_tuition_median_usd", "catalog_tuition_max_usd",
        "app_fee_courses_count", "app_fee_min_usd", "app_fee_max_usd", "app_fee_waiver_courses",
        "deposit_courses_count", "sample_deadlines", "sample_intakes",
        "active_city_rent_usd_mo", "live_pbsa_rent_usd_mo", "live_pbsa_sample_n",
        "live_uni_accommodation", "live_uni_accommodation_url",
        "live_uni_tuition_usd_yr", "live_uni_tuition_url",
        "verification_status", "review_flag",
    ]
    unis_csv_path = DATA_DIR / "usa_universities_summary.csv"
    with unis_csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=uni_fields)
        w.writeheader()
        for u in unis:
            cs = by_uni.get(u["id"], [])
            tuitions = [float(x["annual_tuition_fee"]) for x in cs if x.get("annual_tuition_fee")]
            app_fees = [float(x["application_fee_amount"]) for x in cs if x.get("application_fee_amount")]
            open_n = sum(1 for x in cs if str(x.get("intake_status") or "").upper() == "OPEN")
            ug_n = sum(1 for x in cs if str(x.get("degree_level") or "").upper() == "UG")
            pg_n = sum(1 for x in cs if str(x.get("degree_level") or "").upper() == "PG")
            waiver_n = sum(1 for x in cs if x.get("app_fee_waiver_available"))
            dep_n = sum(1 for x in cs if x.get("initial_deposit_required"))
            deadlines = sorted({str(x.get("application_deadline_fall") or "").strip() for x in cs if x.get("application_deadline_fall")})
            intakes = sorted({str(x.get("intake_availability") or "").strip() for x in cs if x.get("intake_availability")})

            ck = _city_key(u.get("city") or "")
            uk = (u.get("name") or "").strip().lower()
            pbsa = live_pbsa.get(ck)
            acc = live_acc.get(uk)
            tui = live_tui.get(uk)

            flags: List[str] = []
            web = str(u.get("official_website") or "").lower()
            if not web.startswith("http") or "learnoverseas" in web:
                flags.append("MISSING_OFFICIAL_WEBSITE")
            if acc and acc.get("review_flag") != "CLEAN":
                flags.append(f"ACC:{acc['review_flag']}")
            if tui and tui.get("review_flag") != "CLEAN":
                flags.append(f"TUI:{tui['review_flag']}")
            if pbsa and pbsa.get("review_flag") != "CLEAN":
                flags.append(f"PBSA:{pbsa['review_flag']}")
            if not acc and not pbsa and ck not in active_city_rent:
                flags.append("NO_LIVING_BENCHMARK")
            if not tui:
                flags.append("CATALOG_ONLY_NO_LIVE_TUITION_MATCH")

            w.writerow({
                "university_name": u.get("name") or "",
                "city": u.get("city") or "",
                "qs_ranking": u.get("qs_ranking") or "",
                "public_or_private": u.get("public_or_private") or "",
                "official_website": u.get("official_website") or "",
                "total_courses": len(cs),
                "open_courses": open_n,
                "ug_courses": ug_n,
                "pg_courses": pg_n,
                "catalog_tuition_min_usd": round(min(tuitions), 2) if tuitions else "",
                "catalog_tuition_median_usd": round(statistics.median(tuitions), 2) if tuitions else "",
                "catalog_tuition_max_usd": round(max(tuitions), 2) if tuitions else "",
                "app_fee_courses_count": len(app_fees),
                "app_fee_min_usd": round(min(app_fees), 2) if app_fees else "",
                "app_fee_max_usd": round(max(app_fees), 2) if app_fees else "",
                "app_fee_waiver_courses": waiver_n,
                "deposit_courses_count": dep_n,
                "sample_deadlines": " | ".join(deadlines[:2]),
                "sample_intakes": " | ".join(intakes[:2]),
                "active_city_rent_usd_mo": active_city_rent.get(ck, ""),
                "live_pbsa_rent_usd_mo": pbsa.get("amount", "") if pbsa else "",
                "live_pbsa_sample_n": pbsa.get("sample_size", "") if pbsa else "",
                "live_uni_accommodation": (
                    f"{acc.get('currency', '')} {acc.get('amount', '')} {acc.get('billing_unit', '')}".strip()
                    if acc else ""
                ),
                "live_uni_accommodation_url": acc.get("source_url", "") if acc else "",
                "live_uni_tuition_usd_yr": tui.get("amount", "") if tui else "",
                "live_uni_tuition_url": tui.get("source_url", "") if tui else "",
                "verification_status": "LIVE_PARTIAL" if (acc or tui) else "CATALOG_IMPORTED",
                "review_flag": "; ".join(flags),
            })

    print(f"OK: usa_universities_summary.csv -> {len(unis)} rows ({unis_csv_path})")
    print(f"OK: usa_complete_courses.csv -> {len(courses)} rows ({courses_csv_path})")
    print(f"OK: usa_scraped_cleaned.csv -> {len(cleaned_scraped)} rows (dropped={dropped_scraped}) ({scraped_clean_path})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
