"""
Profile-Agnostic Dynamic Rules, Concordance Tables & Date/Fee Helpers.

Hardened production integration (zero hardcoded student/school patches):
  - Versioned exam_percentile_tables with MAX(data_period) isolation
  - ETS TOEFL iBT 0-120 <-> 1.0-6.0 concordance (eff. Jan 21, 2026)
  - GMAT Classic (200-800 step 10) + Focus (205-805 ending in 5) validation
  - Metric-aware academic pathway evaluation (never fakes 70% when metric missing)
  - Safe ISO & text deadline parser + dynamic submission window calculation
  - Numeric fee-cycle freshness check (handles '2027', '2027-28', blank) + loan buffer
  - Plain currency formatting (no '$' math delimiters)
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from sqlalchemy import text

TOEFL_TOTAL_TO_BAND: Tuple[Tuple[int, int, float], ...] = (
    (114, 120, 6.0),
    (107, 113, 5.5),
    (95, 106, 5.0),
    (86, 94, 4.5),
    (72, 85, 4.0),
    (58, 71, 3.5),
    (44, 57, 3.0),
    (34, 43, 2.5),
    (24, 33, 2.0),
    (12, 23, 1.5),
    (0, 11, 1.0),
)

PERCENTILE_SEED_ROWS: Tuple[Tuple[str, int, int, str], ...] = (
    # ETS GRE Quant (Jul 2022 - Jun 2025 dataset)
    ("GRE_QUANT", 31, 153, "2022-07_2025-06"),
    ("GRE_QUANT", 50, 160, "2022-07_2025-06"),
    ("GRE_QUANT", 60, 163, "2022-07_2025-06"),
    ("GRE_QUANT", 75, 167, "2022-07_2025-06"),
    # GMAC GMAT Focus Edition (Jul 2021 - Jun 2026 concordance)
    ("GMAT_FOCUS", 42, 545, "2021-07_2026-06"),
    ("GMAT_FOCUS", 47, 555, "2021-07_2026-06"),
    ("GMAT_FOCUS", 69, 605, "2021-07_2026-06"),
    ("GMAT_FOCUS", 90, 655, "2021-07_2026-06"),
)

# Domains shared by unrelated institutions or multi-campus public systems (NEVER auto-merge)
SHARED_DOMAIN_BLOCKLIST = frozenset({
    "learnoverseas.com",
    "calstate.edu",
    "suny.edu",
    "cuny.edu",
    "ucop.edu",
    "utsystem.edu",
    "usg.edu",
    "example.com",
})

_YEAR_START_RX = re.compile(r"\b(20\d{2})\b")
_ISO_DATE_RX = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Single Source of Truth for Loan Vidya lending limits (INR)
LOAN_CAP_SECURED_YR1_INR = 4500000.0
LOAN_CAP_UNSECURED_YR1_INR = 3000000.0
LOAN_CAP_SECURED_MAX_INR = 15000000.0


def compute_loan_cap_inr(has_collateral: bool, loan_required: bool = True) -> float:
    """Returns Year-1 comfort loan capacity in INR from one shared policy source."""
    if not loan_required:
        return 0.0
    return LOAN_CAP_SECURED_YR1_INR if has_collateral else LOAN_CAP_UNSECURED_YR1_INR


def normalize_toefl(
    toefl_120: Optional[int],
    toefl_band: Optional[float],
) -> Tuple[Optional[int], Optional[float]]:
    """Populates 1.0-6.0 band from 0-120 via ETS concordance while preserving exact inputs."""
    if toefl_band is not None and toefl_120 is not None:
        return toefl_120, toefl_band
    if toefl_120 is not None:
        for lo, hi, band in TOEFL_TOTAL_TO_BAND:
            if lo <= toefl_120 <= hi:
                return toefl_120, band
    return toefl_120, toefl_band


def is_valid_gmat_score(score: Optional[float]) -> bool:
    """Validates both Classic GMAT (200-800, step 10) and Focus Edition (205-805, ending in 5)."""
    if score is None:
        return True
    v = float(score)
    if int(round(v)) != v:
        return False
    iv = int(v)
    return (205 <= iv <= 805 and iv % 10 == 5) or (200 <= iv <= 800 and iv % 10 == 0)


def init_percentile_tables_sync(sync_conn) -> None:
    """Idempotently creates and seeds the versioned exam_percentile_tables table."""
    sync_conn.execute(text("""
        CREATE TABLE IF NOT EXISTS exam_percentile_tables (
            exam TEXT NOT NULL,
            percentile INTEGER NOT NULL,
            min_score INTEGER NOT NULL,
            data_period TEXT NOT NULL,
            PRIMARY KEY (exam, percentile, data_period)
        )
    """))
    for exam, pct, min_sc, period in PERCENTILE_SEED_ROWS:
        sync_conn.execute(
            text("""
                INSERT INTO exam_percentile_tables (exam, percentile, min_score, data_period)
                VALUES (:exam, :pct, :min_sc, :period)
                ON CONFLICT(exam, percentile, data_period) DO UPDATE SET
                    min_score = excluded.min_score
            """),
            {"exam": exam, "pct": pct, "min_sc": min_sc, "period": period},
        )


def resolve_score_from_percentile_sync(sync_conn, exam: str, target_pct: int) -> Optional[int]:
    """
    Resolves minimum score for target_pct strictly from the LATEST data_period
    for that exam (prevents falling back to stale older percentile tables).
    """
    row = sync_conn.execute(
        text("""
            SELECT min_score FROM exam_percentile_tables
            WHERE exam = :exam
              AND data_period = (SELECT MAX(data_period) FROM exam_percentile_tables WHERE exam = :exam)
              AND percentile >= :pct
            ORDER BY percentile ASC
            LIMIT 1
        """),
        {"exam": exam, "pct": int(target_pct)},
    ).fetchone()
    return int(row[0]) if row else None


def check_test_relevance(
    domain_family: str,
    accepts_gmat: bool,
    gmat_score: Optional[float],
) -> List[str]:
    """Never substitutes GMAT for GRE on technical tracks unless the program opts in."""
    flags: List[str] = []
    if gmat_score is not None:
        if not is_valid_gmat_score(gmat_score):
            flags.append(f"INVALID_GMAT_SCALE:{gmat_score}")
        elif not accepts_gmat and domain_family in {"cs_ai", "data", "engineering"}:
            flags.append("GMAT_NOT_USED_FOR_THIS_TRACK")
    return flags


def eval_academic_metric(
    student: Dict[str, Any],
    pathway: Dict[str, Any],
) -> Tuple[str, Optional[float], str]:
    """
    Evaluates a program pathway using its declared metric type instead of a flat 70% string.
    Returns (status: 'DIRECT'|'BELOW'|'VERIFY', delta_or_none, message).
    """
    mtype = str(pathway.get("metric_type") or "OVERALL_PCT").upper()
    req = float(pathway["min_value"])
    min_exp = int(pathway.get("min_exp_mo", 0))

    field_map = {
        "OVERALL_PCT": "overall_pct",
        "LAST_2YR_PCT": "last_2yr_pct",
        "FINAL_30_CREDITS_GPA": "final_30_credits_gpa_4",
        "TECH_GPA_4": "tech_gpa_4",
        "AU_7PT_GPA": "au_gpa_7",
    }
    student_val = student.get(field_map.get(mtype, ""))
    if student_val is None:
        return "VERIFY", None, f"MANUAL_CHECK_NEEDED:{mtype}>={req} (student metric not provided)"

    val = float(student_val)
    exp = int(student.get("work_exp_months", 0) or 0)
    if val >= req and exp >= min_exp:
        return "DIRECT", round(val - req, 2), f"MET:{mtype}({val})>={req}"
    if val < req:
        return "BELOW", round(val - req, 2), f"BELOW:{mtype}({val})<{req} (deficit:{req - val:.2f})"
    return "BELOW", 0.0, f"EXP_BELOW:{exp}mo<{min_exp}mo"


def extract_safe_domain_key(url_or_domain: str, country: str = "") -> Optional[Tuple[str, str]]:
    """
    Secondary dedup helper ONLY. Returns None for blank, invalid, or shared/blocklisted
    domains (e.g. learnoverseas.com, calstate.edu) so unrelated schools never collide.
    """
    raw = (url_or_domain or "").strip()
    if not raw:
        return None
    if "://" not in raw:
        raw = "https://" + raw
    host = (urlparse(raw).hostname or "").lower().removeprefix("www.")
    if not host or "." not in host:
        return None
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in {"ac", "edu", "co", "gov", "org"}:
        root = ".".join(parts[-3:])
    else:
        root = ".".join(parts[-2:])
    if root in SHARED_DOMAIN_BLOCKLIST:
        return None
    return (root, (country or "").strip().upper())


def parse_safe_date(raw: Any) -> Optional[date]:
    """Safely parses ISO ('2027-01-15') or common text dates ('Jan 15, 2027'); returns None for Rolling/invalid."""
    if raw is None:
        return None
    if isinstance(raw, date) and not isinstance(raw, datetime):
        return raw
    if isinstance(raw, datetime):
        return raw.date()
    s = str(raw).strip()
    if not s or s.lower() in {"rolling", "open", "tbd", "none", "n/a"}:
        return None
    if _ISO_DATE_RX.match(s):
        try:
            return date.fromisoformat(s)
        except ValueError:
            return None
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def compute_submission_window(
    matched_rows: List[Dict[str, Any]],
    as_of: Optional[date] = None,
) -> Dict[str, Any]:
    """Computes dynamic application window from the student's earliest directly eligible upcoming deadline.

    Falls back to Conditional / Potentially Eligible rows only when no directly eligible deadlines exist,
    so an unattempted-GRE conditional school cannot mark the entire roadmap URGENT.
    """
    today = as_of or date.today()
    direct_upcoming: List[date] = []
    cond_upcoming: List[date] = []
    for r in (matched_rows or []):
        cat = str(r.get("category") or "").strip().upper()
        is_cond = cat in {"POTENTIALLY_ELIGIBLE", "BOOST"}
        for key in ("fee_lock_deadline", "priority_deadline", "final_deadline"):
            d = parse_safe_date(r.get(key))
            if d and d >= today:
                if is_cond:
                    cond_upcoming.append(d)
                else:
                    direct_upcoming.append(d)
    upcoming = direct_upcoming if direct_upcoming else cond_upcoming
    is_cond_only = bool(not direct_upcoming and cond_upcoming)
    if not upcoming:
        return {
            "start": today.isoformat(),
            "end": (today + timedelta(days=30)).isoformat(),
            "earliest_deadline": "",
            "urgency": "ROLLING",
            "is_conditional_only": False,
        }
    earliest = min(upcoming)
    days_left = (earliest - today).days
    target_end = max(today, earliest - timedelta(days=3))
    return {
        "start": today.isoformat(),
        "end": target_end.isoformat(),
        "earliest_deadline": earliest.isoformat(),
        "urgency": "URGENT" if days_left <= 21 else "NORMAL",
        "is_conditional_only": is_cond_only,
    }


def _extract_start_year(cycle: str) -> Optional[int]:
    m = _YEAR_START_RX.search(str(cycle or ""))
    return int(m.group(1)) if m else None


def classify_fee_freshness_and_loan(
    fee_academic_year: Optional[str],
    target_cycle: str,
    yr1_total_inr: float,
    full_total_inr: float,
    self_budget_inr: float,
    buffer_threshold_inr: float = 100_000.0,
) -> Dict[str, str]:
    """Numeric fee-cycle comparison ('2027' matches '2027-28'; blank -> FEE_CYCLE_UNKNOWN) + loan buffer."""
    fy_clean = str(fee_academic_year or "").strip()
    fy_yr = _extract_start_year(fy_clean)
    tgt_yr = _extract_start_year(target_cycle)
    if fy_yr is None:
        fee_flag = "FEE_CYCLE_UNKNOWN"
    elif tgt_yr is not None and fy_yr < tgt_yr:
        fee_flag = f"PROVISIONAL_{fy_clean}_FEE"
    else:
        fee_flag = "CURRENT_CYCLE_FEE"

    if self_budget_inr <= 0:
        return {"fee_flag": fee_flag, "loan_label": "BUDGET_NOT_SPECIFIED"}

    gap_yr1 = max(0.0, float(yr1_total_inr) - float(self_budget_inr))
    gap_full = max(0.0, float(full_total_inr) - float(self_budget_inr))

    if gap_yr1 == 0.0 and gap_full == 0.0:
        loan_label = "WITHIN_SELF_BUDGET"
    elif 0.0 < gap_yr1 < buffer_threshold_inr:
        loan_label = "SELF_BUDGET_BUFFER_YR1"
    elif gap_yr1 == 0.0 and 0.0 < gap_full < buffer_threshold_inr:
        loan_label = "SELF_BUDGET_BUFFER"
    elif gap_yr1 == 0.0 and gap_full > 0.0:
        loan_label = "WITHIN_YR1_SELF_BUDGET"
    else:
        loan_label = "LOAN_REQUIRED"
    return {"fee_flag": fee_flag, "loan_label": loan_label}


def format_money(currency: str, amount: float) -> str:
    """Plain UTF-8 currency format without '$' delimiters (prevents Markdown/LaTeX mangling)."""
    return f"{(currency or 'USD').strip().upper()} {round(float(amount or 0.0)):,}"
