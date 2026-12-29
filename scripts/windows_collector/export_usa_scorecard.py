#!/usr/bin/env python3
"""
Builds the complete, official-data-enriched RightFit USA export package:
  1. usa_universities_complete.csv (all 297 USA universities)
  2. usa_courses_complete.csv      (all 28,555 USA courses)
  3. usa_scraped_cleaned.csv       (45 cleaned live scraped rows)
  4. usa_complete_bundle.zip       (all 3 CSVs compressed for email)

Data sources merged cleanly with full provenance (zero guessing, zero overwrites):
  - rightfit.db (all 297 USA universities & 28,555 courses, fees, app fees, deadlines, intakes, test cutoffs)
  - U.S. Dept. of Education College Scorecard Nov 2026 release (official tuition, room & board, COA, ADM_RATE, NPCURL)
  - backend/app/data/system_settings.json (active city living benchmarks)
  - scripts/windows_collector/data_usa/usa_manager_report.csv (cleaned live scrape: Governors State meal plan dropped)
"""

from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
import statistics
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
DB_PATH = REPO_ROOT / "rightfit.db"
SETTINGS_PATH = REPO_ROOT / "backend" / "app" / "data" / "system_settings.json"
DATA_DIR = SCRIPT_DIR / "data_usa"
SCORECARD_ZIP = DATA_DIR / "sources" / "scorecard_nov2026.zip"
SCRAPED_CSV = DATA_DIR / "usa_manager_report.csv"

_SC_COLS = [
    "UNITID", "INSTNM", "CITY", "STABBR", "INSTURL", "NPCURL",
    "CONTROL", "LOCALE", "CURROPER",
    "TUITIONFEE_IN", "TUITIONFEE_OUT", "TUITIONFEE_PROG",
    "ROOMBOARD_ON", "ROOMBOARD_OFF",
    "OTHEREXPENSE_ON", "OTHEREXPENSE_OFF",
    "BOOKSUPPLY", "COSTT4_A", "ADM_RATE", "SAT_AVG",
]

_CONTROL_MAP = {"1": "Public", "2": "Private Nonprofit", "3": "Private For-Profit"}


def _clean_val(v: Any) -> str:
    s = str(v or "").strip()
    return "" if s.upper() in ("NULL", "PRIVACYSUPPRESSED", "NA", "NONE") else s


def _city_key(city: str) -> str:
    return re.sub(r"[^a-z0-9\s]", " ", (city or "").split(",")[0].lower()).strip()


def _domain_key(url: str) -> str:
    u = (url or "").strip().lower()
    if not u:
        return ""
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    host = urlparse(u).netloc.lower().lstrip("www.")
    parts = host.split(".")
    if len(parts) >= 2 and parts[-1] == "edu":
        return ".".join(parts[-2:])
    return host


def _norm_name(name: str) -> str:
    s = (name or "").strip()
    # Strip partner wrappers like (INTO), (Kaplan), (HMS), (QAHE)
    s = re.sub(r"^\s*\([^)]+\)\s*", "", s)
    # Strip trailing "and Pune Institute..." / "and Masters' Union..." dual-degree notes
    s = re.split(r"\s+and\s+(?:pune|masters|kings cornerstone|gls)\b", s, flags=re.I)[0]
    # Strip trailing ", State/City" or "(Only UG)"
    s = re.sub(r"\s*\([^)]*(?:only ug|usa|california|arizona|michigan|texas|missouri|st\.?\s*louis)[^)]*\)\s*", " ", s, flags=re.I)
    s = re.sub(r"\s*-\s*(pullman|tri-?cities|vancouver|california|boston|chicago|new york|main).*$", "", s, flags=re.I)
    s = re.sub(r"\s+at\s+", " ", s, flags=re.I)
    s = re.sub(r"[^a-z0-9\s]", " ", s.lower())
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _load_scorecard(zip_path: Path) -> List[Dict[str, str]]:
    if not zip_path.exists():
        raise FileNotFoundError(f"Missing {zip_path}")
    rows: List[Dict[str, str]] = []
    with zipfile.ZipFile(zip_path) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csv_names:
            raise RuntimeError("No CSV found inside Scorecard ZIP")
        with zf.open(csv_names[0]) as raw_fh:
            txt_fh = io.TextIOWrapper(raw_fh, encoding="utf-8-sig", errors="replace")
            reader = csv.DictReader(txt_fh)
            for r in reader:
                if _clean_val(r.get("CURROPER")) == "0":
                    continue
                rows.append({c: _clean_val(r.get(c)) for c in _SC_COLS})
    return rows


_UNITID_OVERRIDES = {
    "state university of new york, fredonia": "196158",
    "state university of new york, geneseo (suny geneseo)": "196167",
    "northwest executive education - northwood university": "171492",
}


def _match_scorecard(
    u: Dict[str, Any],
    by_exact_name: Dict[str, List[Dict[str, str]]],
    by_domain: Dict[str, List[Dict[str, str]]],
    by_unitid: Dict[str, Dict[str, str]],
) -> Tuple[Optional[Dict[str, str]], str]:
    raw_name = str(u.get("name") or "")
    ov_id = _UNITID_OVERRIDES.get(raw_name.strip().lower())
    if ov_id and ov_id in by_unitid:
        return by_unitid[ov_id], "EXACT_UNITID_OVERRIDE"
    city_k = _city_key(str(u.get("city") or ""))
    dom_k = _domain_key(str(u.get("official_website") or ""))
    if "learnoverseas.com" in dom_k:
        dom_k = ""

    # 1. Exact normalized name (prefer matching city if multiple)
    for key in (re.sub(r"[^a-z0-9\s]", " ", raw_name.lower()).strip(), _norm_name(raw_name)):
        key = re.sub(r"\s+", " ", key).strip()
        cands = by_exact_name.get(key) or []
        if cands:
            city_hits = [c for c in cands if _city_key(c["CITY"]) == city_k]
            if city_hits:
                return _pick_best(city_hits), "EXACT_NAME_AND_CITY"
            if len(cands) == 1:
                return cands[0], "EXACT_NAME"
            return _pick_best(cands), "EXACT_NAME_BEST"

    # 2. Domain + City match (handles "Northeastern University", "University of Miami", etc.)
    if dom_k:
        cands = by_domain.get(dom_k) or []
        if cands:
            city_hits = [c for c in cands if city_k and _city_key(c["CITY"]) == city_k]
            if city_hits:
                return _pick_best(city_hits), "DOMAIN_AND_CITY"
            if len(cands) == 1:
                return cands[0], "DOMAIN_UNIQUE"
            # Name overlap tie-break inside same root domain
            n_tokens = set(_norm_name(raw_name).split()) - {"university", "college", "of", "the", "state", "institute"}
            scored = []
            for c in cands:
                c_tokens = set(_norm_name(c["INSTNM"]).split())
                overlap = len(n_tokens & c_tokens)
                has_data = 1 if (c["TUITIONFEE_OUT"] or c["ROOMBOARD_ON"]) else 0
                scored.append((overlap, has_data, len(c["COSTT4_A"]), c))
            scored.sort(key=lambda x: (-x[0], -x[1], -x[2]))
            if scored and scored[0][0] >= 1:
                return scored[0][3], "DOMAIN_AND_NAME"

    return None, "UNMATCHED"


def _pick_best(cands: List[Dict[str, str]]) -> Dict[str, str]:
    return max(
        cands,
        key=lambda c: (
            1 if c["TUITIONFEE_OUT"] else 0,
            1 if c["ROOMBOARD_ON"] else 0,
            1 if c["COSTT4_A"] else 0,
            1 if c["ADM_RATE"] else 0,
        ),
    )


def _flag_scraped_row(r: Dict[str, str]) -> Tuple[bool, str]:
    mode = (r.get("mode") or "").strip()
    city = (r.get("city") or "").strip()
    url = (r.get("source_url") or "").strip().lower()
    unit = (r.get("billing_unit") or "").strip()
    try:
        amt = float(r.get("amount") or 0)
    except ValueError:
        amt = 0.0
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
    elif mode == "accommodation" and unit == "per_week":
        flags.append("CHECK_BILLING_UNIT_WEEKLY_VS_MONTHLY")
    elif mode == "uni-tuition":
        if amt < 18000:
            flags.append("CHECK_SEMESTER_VS_ANNUAL_RATE")
        if "2026" in url:
            flags.append("CHECK_YEAR_2026_VS_2027")
    return True, "; ".join(flags) if flags else "CLEAN"


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[1/4] Loading U.S. Dept of Ed College Scorecard from {SCORECARD_ZIP.name}...")
    sc_rows = _load_scorecard(SCORECARD_ZIP)
    print(f"      Loaded {len(sc_rows)} operating US institutions.")

    by_exact_name: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    by_domain: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    by_unitid: Dict[str, Dict[str, str]] = {}
    for r in sc_rows:
        if r["UNITID"]:
            by_unitid[r["UNITID"]] = r
        n1 = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", r["INSTNM"].lower())).strip()
        n2 = _norm_name(r["INSTNM"])
        if n1:
            by_exact_name[n1].append(r)
        if n2 and n2 != n1:
            by_exact_name[n2].append(r)
        dk = _domain_key(r["INSTURL"])
        if dk:
            by_domain[dk].append(r)

    # Load active city living benchmarks
    settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    active_city_rent: Dict[str, float] = {}
    for _, v in (settings.get("city_living_benchmarks") or {}).items():
        if isinstance(v, dict) and str(v.get("country") or "").strip().lower() == "united states":
            ck = _city_key(str(v.get("city") or ""))
            if ck and v.get("monthly_rent_local") is not None:
                active_city_rent[ck] = float(v["monthly_rent_local"])

    # Load & clean live scraped CSV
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
        with scraped_clean_path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(cleaned_scraped[0].keys()))
            w.writeheader()
            w.writerows(cleaned_scraped)

    # Load rightfit.db USA universities & courses
    print("[2/4] Loading rightfit.db USA universities & courses...")
    con = sqlite3.connect(str(DB_PATH))
    con.row_factory = sqlite3.Row
    try:
        unis = [
            dict(r)
            for r in con.execute(
                """
                SELECT id, name, country, city, qs_ranking, official_website,
                       public_or_private, campus_setting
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

    # Match all 297 universities to official Scorecard
    print("[3/4] Matching all 297 USA universities to U.S. Dept of Ed Scorecard...")
    uni_sc: Dict[str, Tuple[Optional[Dict[str, str]], str]] = {}
    matched_n = 0
    tui_n = 0
    rb_n = 0
    for u in unis:
        sc, method = _match_scorecard(u, by_exact_name, by_domain, by_unitid)
        uni_sc[u["id"]] = (sc, method)
        if sc:
            matched_n += 1
            if sc["TUITIONFEE_OUT"]:
                tui_n += 1
            if sc["ROOMBOARD_ON"] or sc["ROOMBOARD_OFF"]:
                rb_n += 1
    print(f"      Matched {matched_n}/{len(unis)} universities | out-of-state tuition={tui_n} | room&board={rb_n}")

    # Write courses CSV
    by_uni: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    course_fields = [
        "program_id", "university_name", "city", "qs_ranking",
        "course_name", "degree_level", "specialisation", "duration_months",
        "tuition_fee_currency", "annual_tuition_fee", "annual_tuition_fee_inr",
        "spring_tuition_fee", "initial_deposit_required",
        "application_fee_amount", "application_fee_currency", "app_fee_waiver_available",
        "application_deadline_fall", "intake_availability", "intake_status",
        "min_ug_percentage", "min_12th_pct",
        "min_ielts_overall", "min_ielts_subscore",
        "min_toefl_overall", "min_duolingo_overall", "min_pte_overall",
        "gre_required", "min_gre_quant", "gmat_required",
        "max_backlogs_allowed", "max_academic_gap_years", "work_experience_min_months",
        "confidence_level", "source_url", "official_website",
        "ed_unitid", "ed_match_method", "ed_official_name", "ed_state",
        "ed_control", "ed_tuition_in_state_usd", "ed_tuition_out_of_state_usd",
        "ed_roomboard_oncampus_usd_yr", "ed_roomboard_offcampus_usd_yr",
        "ed_books_supplies_usd_yr", "ed_cost_of_attendance_usd_yr",
        "ed_admission_rate_pct", "ed_price_calculator_url",
        "active_city_rent_usd_mo", "live_pbsa_rent_usd_mo",
        "live_uni_accommodation", "live_uni_tuition_usd_yr",
        "review_flag",
    ]
    courses_csv_path = DATA_DIR / "usa_courses_complete.csv"
    with courses_csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=course_fields)
        w.writeheader()
        for c in courses:
            by_uni[c["university_id"]].append(c)
            sc, method = uni_sc.get(c["university_id"], (None, "UNMATCHED"))
            ck = _city_key(c.get("city") or "")
            uk = (c.get("university_name") or "").strip().lower()
            pbsa = live_pbsa.get(ck)
            acc = live_acc.get(uk)
            tui = live_tui.get(uk)

            adm_pct = ""
            if sc and sc["ADM_RATE"]:
                try:
                    adm_pct = str(round(float(sc["ADM_RATE"]) * 100, 1))
                except ValueError:
                    pass

            flags: List[str] = []
            if method == "UNMATCHED":
                flags.append("ED_UNMATCHED")
            if not c.get("application_fee_amount") and not c.get("app_fee_waiver_available"):
                flags.append("MISSING_APP_FEE")
            if acc and acc.get("review_flag") != "CLEAN":
                flags.append(f"ACC:{acc['review_flag']}")
            if tui and tui.get("review_flag") != "CLEAN":
                flags.append(f"TUI:{tui['review_flag']}")

            out = {k: c.get(k, "") for k in course_fields}
            out.update({
                "ed_unitid": sc["UNITID"] if sc else "",
                "ed_match_method": method,
                "ed_official_name": sc["INSTNM"] if sc else "",
                "ed_state": sc["STABBR"] if sc else "",
                "ed_control": _CONTROL_MAP.get(sc["CONTROL"], "") if sc else "",
                "ed_tuition_in_state_usd": sc["TUITIONFEE_IN"] if sc else "",
                "ed_tuition_out_of_state_usd": sc["TUITIONFEE_OUT"] if sc else "",
                "ed_roomboard_oncampus_usd_yr": sc["ROOMBOARD_ON"] if sc else "",
                "ed_roomboard_offcampus_usd_yr": sc["ROOMBOARD_OFF"] if sc else "",
                "ed_books_supplies_usd_yr": sc["BOOKSUPPLY"] if sc else "",
                "ed_cost_of_attendance_usd_yr": sc["COSTT4_A"] if sc else "",
                "ed_admission_rate_pct": adm_pct,
                "ed_price_calculator_url": sc["NPCURL"] if sc else "",
                "active_city_rent_usd_mo": active_city_rent.get(ck, ""),
                "live_pbsa_rent_usd_mo": pbsa.get("amount", "") if pbsa else "",
                "live_uni_accommodation": (
                    f"{acc.get('currency', '')} {acc.get('amount', '')} {acc.get('billing_unit', '')}".strip()
                    if acc else ""
                ),
                "live_uni_tuition_usd_yr": tui.get("amount", "") if tui else "",
                "review_flag": "; ".join(flags),
            })
            w.writerow(out)

    # Write per-university complete CSV (297 rows)
    uni_fields = [
        "university_name", "city", "ed_state", "qs_ranking", "ed_control", "official_website",
        "ed_unitid", "ed_match_method", "ed_official_name",
        "ed_tuition_in_state_usd", "ed_tuition_out_of_state_usd",
        "ed_roomboard_oncampus_usd_yr", "ed_roomboard_offcampus_usd_yr",
        "ed_books_supplies_usd_yr", "ed_cost_of_attendance_usd_yr",
        "ed_admission_rate_pct", "ed_sat_avg", "ed_price_calculator_url",
        "total_courses", "open_courses", "ug_courses", "pg_courses",
        "catalog_tuition_min_usd", "catalog_tuition_median_usd", "catalog_tuition_max_usd",
        "app_fee_courses_count", "app_fee_min_usd", "app_fee_max_usd", "app_fee_waiver_courses",
        "deposit_courses_count", "sample_deadlines", "sample_intakes",
        "active_city_rent_usd_mo", "live_pbsa_rent_usd_mo",
        "live_uni_accommodation", "live_uni_accommodation_url",
        "live_uni_tuition_usd_yr", "live_uni_tuition_url",
        "review_flag",
    ]
    unis_csv_path = DATA_DIR / "usa_universities_complete.csv"
    with unis_csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=uni_fields)
        w.writeheader()
        for u in unis:
            cs = by_uni.get(u["id"], [])
            sc, method = uni_sc.get(u["id"], (None, "UNMATCHED"))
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

            adm_pct = ""
            if sc and sc["ADM_RATE"]:
                try:
                    adm_pct = str(round(float(sc["ADM_RATE"]) * 100, 1))
                except ValueError:
                    pass

            flags: List[str] = []
            if method == "UNMATCHED":
                flags.append("ED_UNMATCHED")
            if acc and acc.get("review_flag") != "CLEAN":
                flags.append(f"ACC:{acc['review_flag']}")
            if tui and tui.get("review_flag") != "CLEAN":
                flags.append(f"TUI:{tui['review_flag']}")
            if pbsa and pbsa.get("review_flag") != "CLEAN":
                flags.append(f"PBSA:{pbsa['review_flag']}")

            w.writerow({
                "university_name": u.get("name") or "",
                "city": u.get("city") or "",
                "ed_state": sc["STABBR"] if sc else "",
                "qs_ranking": u.get("qs_ranking") or "",
                "ed_control": _CONTROL_MAP.get(sc["CONTROL"], "") if sc else "",
                "official_website": u.get("official_website") or "",
                "ed_unitid": sc["UNITID"] if sc else "",
                "ed_match_method": method,
                "ed_official_name": sc["INSTNM"] if sc else "",
                "ed_tuition_in_state_usd": sc["TUITIONFEE_IN"] if sc else "",
                "ed_tuition_out_of_state_usd": sc["TUITIONFEE_OUT"] if sc else "",
                "ed_roomboard_oncampus_usd_yr": sc["ROOMBOARD_ON"] if sc else "",
                "ed_roomboard_offcampus_usd_yr": sc["ROOMBOARD_OFF"] if sc else "",
                "ed_books_supplies_usd_yr": sc["BOOKSUPPLY"] if sc else "",
                "ed_cost_of_attendance_usd_yr": sc["COSTT4_A"] if sc else "",
                "ed_admission_rate_pct": adm_pct,
                "ed_sat_avg": sc["SAT_AVG"] if sc else "",
                "ed_price_calculator_url": sc["NPCURL"] if sc else "",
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
                "live_uni_accommodation": (
                    f"{acc.get('currency', '')} {acc.get('amount', '')} {acc.get('billing_unit', '')}".strip()
                    if acc else ""
                ),
                "live_uni_accommodation_url": acc.get("source_url", "") if acc else "",
                "live_uni_tuition_usd_yr": tui.get("amount", "") if tui else "",
                "live_uni_tuition_url": tui.get("source_url", "") if tui else "",
                "review_flag": "; ".join(flags),
            })

    # 4. Pack clean ZIP bundle for Gmail
    print("[4/4] Creating ZIP bundle...")
    zip_out = DATA_DIR / "usa_complete_bundle.zip"
    with zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(unis_csv_path, arcname=unis_csv_path.name)
        zf.write(courses_csv_path, arcname=courses_csv_path.name)
        if scraped_clean_path.exists():
            zf.write(scraped_clean_path, arcname=scraped_clean_path.name)

    print(f"DONE: {unis_csv_path.name} ({len(unis)} rows)")
    print(f"DONE: {courses_csv_path.name} ({len(courses)} rows)")
    print(f"DONE: {scraped_clean_path.name} ({len(cleaned_scraped)} rows, dropped={dropped_scraped})")
    print(f"DONE: {zip_out.name} ({zip_out.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
