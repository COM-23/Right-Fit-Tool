"""
Single Source of Truth for Right Fit evaluation snapshots.

Computes canonical campus-preserving deduped recommendations, tier counts,
fee-verification counts, readiness %, match badge, Loan Vidya benchmark,
and typed critical alerts ONCE — shared identically by AICounsellorService,
PDFService, reports API, and frontend app-dossier.js.

Additive and zero-migration: engine_version is stored inside the existing
CounsellorAssessment.roadmap_analysis JSON payload.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import re

from app.services.accommodation_service import AccommodationService
from app.services.currency_service import CurrencyService
from app.services.domain_taxonomy import DomainTaxonomy
from app.services.eligibility_engine import EligibilityEngine
from app.services.visa_floors import get_visa_floor_annual_local

ENGINE_VERSION = "2026.12.31.1"

_SCHENGEN_COUNTRIES = frozenset({
    "germany", "france", "italy", "spain", "netherlands", "sweden", "finland",
    "denmark", "norway", "austria", "belgium", "poland", "hungary", "czechia",
    "czech republic", "portugal", "greece", "switzerland", "luxembourg", "malta",
    "estonia", "latvia", "lithuania", "slovakia", "slovenia", "croatia", "iceland",
})


def detect_three_year_degree(qual_raw: str) -> Optional[str]:
    """Detects common Indian 3-year bachelor's degrees that need 4-year equivalency checks abroad."""
    q = (qual_raw or "").strip()
    if not q:
        return None
    ql = q.lower()
    if re.search(r"\b(b\.?\s*tech|btech|b\.?\s*e\.?|b\.?\s*arch|b\.?\s*pharm|mbbs|bds|b\.?\s*des|m\.?\s*sc|m\.?\s*tech|mba|m\.?\s*com|m\.?\s*a\.?|mca|phd|doctorate|honours|hons|4[\s-]*year)\b", ql):
        return None
    patterns = [
        (r"\bbca\b|bachelor of computer applications", "BCA"),
        (r"\bb\.?\s*sc\b|bachelor of science", "B.Sc"),
        (r"\bb\.?\s*com\b|bachelor of commerce", "B.Com"),
        (r"\bbba\b|bachelor of business administration", "BBA"),
        (r"\bbbm\b|bachelor of business management", "BBM"),
        (r"\bbms\b|bachelor of management studies", "BMS"),
        (r"\bb\.?\s*a\.?\b|bachelor of arts", "B.A."),
    ]
    for rx, label in patterns:
        if re.search(rx, ql):
            return label
    return None


def canonical_dedup_recs(recommendations: List[Any]) -> List[Any]:
    """Deduplicates recommendations per canonical university/campus (keeps distinct offshore Dubai & US systems)."""
    deduped: List[Any] = []
    seen_uni_keys = set()
    seen_course_keys = set()
    for rec in recommendations or []:
        c_obj = getattr(rec, "course", None)
        u_obj = getattr(c_obj, "university", None) if c_obj else None
        if c_obj is None or u_obj is None:
            continue
        if getattr(c_obj, "visa_eligible", 1) == 0:
            continue
        mode = str(getattr(c_obj, "delivery_mode", "ON_CAMPUS") or "ON_CAMPUS").upper()
        if mode not in {"ON_CAMPUS", ""}:
            continue
        u_key = DomainTaxonomy.canonicalize_university(getattr(u_obj, "name", "") or "")
        c_key = DomainTaxonomy.course_dedup_key(
            getattr(u_obj, "name", "") or "",
            getattr(c_obj, "course_name", "") or "",
        )
        if u_key in seen_uni_keys or c_key in seen_course_keys:
            continue
        seen_uni_keys.add(u_key)
        seen_course_keys.add(c_key)
        deduped.append(rec)
    return deduped


def _extract_profile_flags(student: Any, deduped_recs: List[Any]) -> Dict[str, Any]:
    acad = getattr(student, "academics", None)
    prefs = getattr(student, "preferences", None)
    exams = getattr(student, "examinations", None) or []

    qual_raw = (getattr(acad, "highest_qualification", None) or "").lower() if acad else ""
    is_school_level = bool(re.search(r"\b(?:10th|12th|pu|puc|sslc|ib\s+diploma|a-level)\b", qual_raw))
    ug_pct = (
        float(acad.twelfth_percentage)
        if (acad and is_school_level and getattr(acad, "twelfth_percentage", None) is not None)
        else (
            float(acad.tenth_percentage)
            if (acad and "10th" in qual_raw and getattr(acad, "tenth_percentage", None) is not None)
            else float(getattr(acad, "undergraduate_percentage", 0.0) or 0.0)
        )
    ) if acad else 0.0

    acad_status = EligibilityEngine.resolve_academic_status(acad) if acad else "COMPLETED"
    is_pursuing = acad_status == "PURSUING"
    comp_yr = getattr(acad, "completion_year", None) if acad else None
    work_mo = int(getattr(acad, "work_experience_months", 0) or 0) if acad else 0
    work_det_l = (getattr(acad, "work_experience_details", None) or "").lower() if acad else ""
    is_intern_only = bool(work_mo > 0 and "internship" in work_det_l and "professional" not in work_det_l and "full-time" not in work_det_l)
    act_bl = int(getattr(acad, "active_backlogs", 0) or 0) if acad else 0
    clr_bl = int(getattr(acad, "total_backlogs_history", 0) or 0) if acad else 0

    declared_gap = float(getattr(acad, "academic_gap_years", 0.0) or 0.0) if acad else 0.0
    gap_exp = (getattr(acad, "gap_explanation", None) or "").strip() if acad else ""
    cur_year = datetime.now().year
    inferred_gap = 0.0
    if (not is_pursuing) and comp_yr and 1990 <= int(comp_yr) < cur_year:
        net_unacc = (cur_year - int(comp_yr)) - (work_mo / 12.0)
        if net_unacc >= 2.0:
            inferred_gap = round(net_unacc, 1)
    eff_gap_yrs = declared_gap if is_pursuing else max(declared_gap, inferred_gap)

    active_exams = [e for e in exams if (getattr(e, "status", None) or "").upper() == "COMPLETED" and getattr(e, "overall_score", None) is not None]
    eng_exams = [
        (EligibilityEngine._canonical_exam_type(e.exam_type), e)
        for e in active_exams
        if EligibilityEngine._canonical_exam_type(e.exam_type) in {"IELTS", "TOEFL", "PTE", "DUOLINGO"}
    ]
    eng_exams.sort(key=lambda item: EligibilityEngine._english_to_ielts_equiv(item[0], item[1].overall_score), reverse=True)
    eng_type, eng_obj = eng_exams[0] if eng_exams else (None, None)
    ielts_equiv = float(EligibilityEngine._english_to_ielts_equiv(eng_type, eng_obj.overall_score)) if eng_obj else 0.0

    min_ielts_sub: Optional[float] = None
    weak_ielts_subs: List[str] = []
    if eng_obj and eng_type == "IELTS":
        pairs = [
            ("Listening", getattr(eng_obj, "score_sub_listening", None)),
            ("Reading", getattr(eng_obj, "score_sub_reading", None)),
            ("Writing", getattr(eng_obj, "score_sub_writing", None)),
            ("Speaking", getattr(eng_obj, "score_sub_speaking", None)),
        ]
        valid = [(lbl, float(v)) for lbl, v in pairs if v is not None]
        if valid:
            min_ielts_sub = min(v for _, v in valid)
            weak_ielts_subs = [f"{lbl} {v:g}" for lbl, v in valid if v < 6.0]

    pref_course = (getattr(prefs, "preferred_course", None) or "") if prefs else ""
    three_yr_label = None if is_school_level else detect_three_year_degree(qual_raw)
    countries = {
        (getattr(getattr(getattr(r, "course", None), "university", None), "country", None) or "").strip().lower()
        for r in deduped_recs
    }
    if not countries and prefs and getattr(prefs, "preferred_countries", None):
        countries = {str(c).strip().lower() for c in prefs.preferred_countries if c and str(c).upper() != "AUTO"}

    return {
        "ug_pct": round(ug_pct, 2),
        "is_school_level": is_school_level,
        "is_three_year_degree": bool(three_yr_label),
        "three_year_degree_label": three_yr_label,
        "acad_status": acad_status,
        "is_pursuing": is_pursuing,
        "completion_year": int(comp_yr) if comp_yr else None,
        "work_exp_months": work_mo,
        "is_intern_only": is_intern_only,
        "active_backlogs": act_bl,
        "cleared_backlogs": clr_bl,
        "eff_gap_yrs": eff_gap_yrs,
        "has_gap_explanation": bool(gap_exp),
        "has_critical_gap": bool(eff_gap_yrs >= 5.0 and work_mo < 12 and not gap_exp),
        "has_completed_eng": bool(eng_obj is not None),
        "eng_type": eng_type,
        "eng_score": float(eng_obj.overall_score) if eng_obj else None,
        "ielts_equiv": round(ielts_equiv, 2),
        "min_ielts_sub": min_ielts_sub,
        "weak_ielts_subs": weak_ielts_subs,
        "is_married": (getattr(student, "marital_status", None) or "").upper() == "MARRIED",
        "passport_status": (getattr(student, "passport_status", None) or "").upper(),
        "passport_validity": (getattr(student, "passport_validity", None) or "").upper(),
        "preferred_course": pref_course,
        "is_mba_target": bool(re.search(r"\bmba\b|master of business administration", pref_course, re.I)),
        "active_countries": sorted(countries),
    }


def compute_readiness_pct(flags: Dict[str, Any], s_count: int = 0, w_count: int = 0) -> int:
    ug = float(flags["ug_pct"] or 0.0)
    base = 86 if ug >= 85 else (80 if ug >= 75 else (73 if ug >= 65 else 64))
    if flags["has_critical_gap"]:
        base -= 18
    elif flags["eff_gap_yrs"] >= 2.0 and flags["work_exp_months"] < 12 and not flags["has_gap_explanation"]:
        base -= 8
    if flags["active_backlogs"] > 0:
        base -= 12
    elif flags["cleared_backlogs"] >= 5:
        base -= 6
    elif flags["cleared_backlogs"] >= 3:
        base -= 3
    if not flags["has_completed_eng"]:
        base -= 7
    if flags["passport_status"] == "NOT_AVAILABLE" or flags["passport_validity"] == "UNDER_6M":
        base -= 4
    if flags["is_mba_target"] and (flags["work_exp_months"] == 0 or flags["is_intern_only"]):
        base -= 4
    elif flags["is_mba_target"] and flags["work_exp_months"] < 12:
        base -= 2
    return int(min(96, max(25, base + (min(3, s_count) * 2) - (w_count * 3))))


def compute_match_badge(flags: Dict[str, Any], tier_counts: Dict[str, int], readiness_pct: int) -> Dict[str, str]:
    safe_c = tier_counts["safe"]
    mod_c = tier_counts["moderate"]
    min_sub = flags["min_ielts_sub"] if flags["min_ielts_sub"] is not None else flags["ielts_equiv"]
    if flags["has_critical_gap"]:
        return {"label": "High Visa Risk", "tone": "danger"}
    if flags["active_backlogs"] > 0:
        return {"label": "Conditional Only", "tone": "warning"}
    if not flags["has_completed_eng"] and safe_c == 0 and mod_c == 0:
        return {"label": "Action Required", "tone": "warning"}
    if safe_c > 0 and flags["ug_pct"] >= 65.0 and flags["ielts_equiv"] >= 6.5 and min_sub >= 6.0 and readiness_pct >= 75:
        return {"label": "Strong Matches", "tone": "success"}
    if safe_c > 0 and (flags["ug_pct"] < 60.0 or flags["ielts_equiv"] < 6.5 or min_sub < 6.0 or readiness_pct < 70):
        return {"label": "Accessible Matches", "tone": "warning"}
    if safe_c > 0 or mod_c > 0:
        return {"label": "Good Fit Pool", "tone": "success"}
    return {"label": "Stretch Options", "tone": "success"}


def compute_loan_benchmark(student: Any, deduped_recs: List[Any]) -> Optional[Dict[str, Any]]:
    fin = getattr(student, "financials", None)
    if not fin:
        return None
    loan_req = bool(getattr(fin, "loan_required", False))
    has_collat = bool(getattr(fin, "has_property_collateral", False))
    budget_inr = float(getattr(fin, "total_family_budget_inr", 0.0) or 0.0)
    from app.services.dynamic_rules import compute_loan_cap_inr
    effective_cap_inr = budget_inr + (compute_loan_cap_inr(has_collat, True) if loan_req else budget_inr * 0.10)

    loan_plan = getattr(fin, "loan_plan_details", None)
    lp = loan_plan if isinstance(loan_plan, dict) else {}
    l_amt = float(lp.get("loan_amount_inr") or getattr(fin, "loan_amount_needed_inr", 0.0) or 0.0)
    l_uni = lp.get("university_name")

    if l_amt <= 0 and loan_req and deduped_recs:
        direct_recs = [
            r for r in deduped_recs
            if (getattr(r, "category", "") or "").upper() in {"SAFE", "MODERATE", "AMBITIOUS", "REACH", "COMPETITIVE"}
        ]
        bench_pool = direct_recs if direct_recs else deduped_recs
        feasible_max_gap = 0.0
        feasible_max_uni = None
        all_max_gap = 0.0
        all_max_uni = bench_pool[0].course.university.name
        for rec in bench_pool:
            top_c = rec.course
            top_u = top_c.university
            top_tuition = (
                CurrencyService.convert(float(top_c.annual_tuition_fee), top_c.tuition_fee_currency, "INR")
                if (getattr(top_c, "annual_tuition_fee", None) and float(top_c.annual_tuition_fee) > 0 and getattr(top_c, "tuition_fee_currency", None))
                else float(getattr(top_c, "annual_tuition_fee_inr", 0.0) or 0.0)
            )
            top_acc = AccommodationService.get_live_accommodation_benchmark(
                country=top_u.country or "United Kingdom",
                city=getattr(top_u, "city", None) or "Central",
                university_name=top_u.name or "",
            )
            raw_top_liv = float(top_acc.get("total_living_annual_inr") or 1200000.0)
            top_floor_loc = get_visa_floor_annual_local(top_u.country or "", getattr(top_u, "city", "") or "")
            top_floor_inr = (
                CurrencyService.convert(top_floor_loc, getattr(top_c, "tuition_fee_currency", None) or "USD", "INR")
                if top_floor_loc > 0
                else 0.0
            )
            yr1_tot = top_tuition + max(raw_top_liv, top_floor_inr)
            dur_y = max(1.0, float(getattr(top_c, "duration_months", None) or 12) / 12.0)
            gap = max(0.0, (yr1_tot * dur_y) - budget_inr)
            if gap > all_max_gap:
                all_max_gap = gap
                all_max_uni = top_u.name or all_max_uni
            if not (budget_inr > 0 and yr1_tot > effective_cap_inr) and gap > feasible_max_gap:
                feasible_max_gap = gap
                feasible_max_uni = top_u.name or all_max_uni
        if feasible_max_uni is not None:
            l_amt = feasible_max_gap if feasible_max_gap >= 300000.0 else 0.0
            l_uni = feasible_max_uni
        else:
            l_amt = all_max_gap if all_max_gap >= 300000.0 else 0.0
            l_uni = all_max_uni

    if not (l_amt >= 300000.0 or (loan_plan and l_amt > 0)):
        return None

    l_type_raw = str(lp.get("loan_type") or ("SECURED" if has_collat else "UNSECURED")).upper()
    l_rate = float(lp.get("interest_rate") or (9.0 if l_type_raw in {"SECURED", "FD"} else 11.5))
    l_tenure = int(lp.get("tenure_years") or (15 if l_type_raw in {"SECURED", "FD"} else 12))
    l_emi = lp.get("estimated_emi_inr")
    l_total = lp.get("total_repayment_inr")
    if not l_emi and l_amt > 0:
        r_m = (l_rate / 12.0) / 100.0
        n_m = l_tenure * 12
        l_emi = (l_amt * r_m * ((1 + r_m) ** n_m)) / (((1 + r_m) ** n_m) - 1) if r_m > 0 else (l_amt / n_m)
        l_total = l_emi * n_m

    return {
        "university_name": l_uni or (deduped_recs[0].course.university.name if deduped_recs else "Selected Program"),
        "loan_amount_inr": round(l_amt, 2),
        "loan_type": l_type_raw,
        "interest_rate": l_rate,
        "tenure_years": l_tenure,
        "estimated_emi_inr": round(float(l_emi or 0.0), 2),
        "total_repayment_inr": round(float(l_total or 0.0), 2),
    }


def build_structured_alerts(flags: Dict[str, Any]) -> List[Dict[str, str]]:
    alerts: List[Dict[str, str]] = []
    if flags["weak_ielts_subs"]:
        alerts.append({
            "code": "IELTS_SUBSCORE_LOW",
            "section": "weaknesses",
            "severity": "HIGH",
            "text": f"English sub-score constraint: IELTS {', '.join(flags['weak_ielts_subs'])} falls below the 6.0-each-band threshold required by many competitive universities.",
        })
    if not flags["is_school_level"] and 0.0 < flags["ug_pct"] < 60.0:
        alerts.append({
            "code": "UG_BELOW_60",
            "section": "weaknesses",
            "severity": "HIGH",
            "text": f"Academic score ({flags['ug_pct']:.1f}%) sits below typical 60-65% direct-entry cutoffs at top-ranked universities; target accessible Tier-2/3 or pathway options.",
        })
    if flags["passport_validity"] == "VALID_1_2Y":
        ctrs = set(flags["active_countries"])
        if ctrs & {"united states", "canada", "australia", "germany", "ireland"}:
            alerts.append({
                "code": "PASSPORT_VALID_1_2Y",
                "section": "risks",
                "severity": "MEDIUM",
                "text": "Passport Validity Note: 1–2 years remaining covers 1-year programs but may truncate multi-year visas (US/Canada/Australia/Ireland/Germany) — plan early renewal.",
            })
    if flags.get("is_three_year_degree") and flags.get("three_year_degree_label"):
        ctrs = set(flags["active_countries"])
        target_labels = []
        if "canada" in ctrs:
            target_labels.append("Canada")
        if "united states" in ctrs:
            target_labels.append("USA")
        if "australia" in ctrs:
            target_labels.append("Australia")
        if "germany" in ctrs:
            target_labels.append("Germany")
        if target_labels:
            deg_lbl = flags["three_year_degree_label"]
            alerts.append({
                "code": "THREE_YEAR_DEGREE_CHECK",
                "section": "risks",
                "severity": "MEDIUM",
                "text": f"3-Year Degree Check ({deg_lbl}): Verify 4-year bachelor's equivalency acceptance (e.g., NAAC A+/WES evaluation or PGD bridge) for shortlisted {'/'.join(target_labels)} Master's programs before applying.",
            })
    if flags["is_married"]:
        ctrs = set(flags["active_countries"])
        dep_notes = []
        if "united kingdom" in ctrs:
            dep_notes.append("UK taught Master's/MBA programs ban spouse dependants (since Jan 2024)")
        if "australia" in ctrs:
            dep_notes.append("Australia enforces strict dependent-visa rules for coursework Master's")
        tail = "; ".join(dep_notes) if dep_notes else "verify spouse/dependent visa eligibility by destination before paying deposits"
        alerts.append({
            "code": "MARRIED_DEPENDENT_RISK",
            "section": "risks",
            "severity": "HIGH",
            "text": f"Married / Dependent Visa Alert: {tail} — confirm single-applicant vs eligible research/destination pathway before applying.",
        })
    return alerts


def build_evaluation_snapshot(
    student: Any,
    recommendations: List[Any],
    assessment: Any = None,
) -> Tuple[List[Any], Dict[str, Any]]:
    deduped = canonical_dedup_recs(recommendations)
    flags = _extract_profile_flags(student, deduped)

    safe_cnt = sum(1 for r in deduped if (getattr(r, "category", "") or "").upper() == "SAFE")
    mod_cnt = sum(1 for r in deduped if (getattr(r, "category", "") or "").upper() == "MODERATE")
    amb_cnt = sum(1 for r in deduped if (getattr(r, "category", "") or "").upper() in {"AMBITIOUS", "REACH", "COMPETITIVE"})
    cond_cnt = sum(1 for r in deduped if (getattr(r, "category", "") or "").upper() in {"POTENTIALLY_ELIGIBLE", "BOOST"})
    tier_counts = {
        "safe": safe_cnt,
        "moderate": mod_cnt,
        "ambitious": amb_cnt,
        "conditional": cond_cnt,
        "total": len(deduped),
    }

    ver_27 = sum(1 for r in deduped if str(getattr(getattr(r, "course", None), "fee_academic_year", "") or "").strip() == "2027-28")
    fee_verification = {
        "verified_2027": ver_27,
        "prior_ref": len(deduped) - ver_27,
        "total": len(deduped),
    }

    s_count = len(getattr(assessment, "strengths_analysis", None) or []) if assessment else 0
    w_count = len(getattr(assessment, "weaknesses_analysis", None) or []) if assessment else 0
    readiness_pct = compute_readiness_pct(flags, s_count=s_count, w_count=w_count)
    match_badge = compute_match_badge(flags, tier_counts, readiness_pct)
    loan_benchmark = compute_loan_benchmark(student, deduped)
    structured_alerts = build_structured_alerts(flags)

    saved_ver = None
    if assessment is not None:
        rm_a = getattr(assessment, "roadmap_analysis", None)
        if isinstance(rm_a, dict):
            saved_ver = rm_a.get("engine_version")
    is_stale = bool(assessment is not None and saved_ver != ENGINE_VERSION)

    snapshot = {
        "engine_version": ENGINE_VERSION,
        "saved_engine_version": saved_ver,
        "is_assessment_stale": is_stale,
        "tier_counts": tier_counts,
        "fee_verification": fee_verification,
        "readiness_pct": readiness_pct,
        "match_badge": match_badge,
        "loan_benchmark": loan_benchmark,
        "profile_flags": flags,
        "structured_alerts": structured_alerts,
    }
    return deduped, snapshot
