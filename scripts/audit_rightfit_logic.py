#!/usr/bin/env python3
"""
Reusable production-grade Right Fit logic & data integrity auditor.

Runs strictly against a temporary copy of rightfit.db (never modifies live data).
Exits 0 only when ALL engine invariants pass; exits 1 if any regression is found.

Usage:
  cd backend && .venv/bin/python ../scripts/audit_rightfit_logic.py
"""

import asyncio
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import uuid
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
LIVE_DB = ROOT_DIR / "rightfit.db"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

RESEARCH_RX = re.compile(
    r"\b(m\.?\s*res|m\.?\s*phil|by\s+research|thesis[- ]based|\(\s*research\s*\))\b|[-–—]\s*research\b",
    re.I,
)
CLASS10_BAD_RX = re.compile(
    r"\b(higher\s+diploma|hdip|h\.?\s*dip|graduate\s+diploma|graduate\s+foundation|"
    r"pg\s*(?:dip|diploma|cert|certificate)|pgdip|pgcert|post[- ]?graduate|pre[- ]?masters?)\b",
    re.I,
)
NONDEG_RX = re.compile(
    r"\b(hdip|h\.?\s*dip|pg\s*dip|pgdip|pg\s*cert|pgcert|graduate\s+diploma|graduate\s+certificate|non-degree)\b",
    re.I,
)
NONFT_RX = re.compile(
    r"\b(part[- ]?time|distance\s+learning|online\s+only|100%\s+online|weekend\s+mba|evening\s+mba)\b",
    re.I,
)
EXEC_RX = re.compile(r"\b(executive\s+mba|emba|executive\s+master)\b", re.I)
LAW_BAD_RX = re.compile(
    r"\b(criminolog\w*|criminal\s+law|criminal\s+justice|bar\s+training|bar\s+practice|"
    r"bar\s+vocational|\bbvs\b|\bbtc\b|\blpc\b|solicitors?\s+practice|\bsqe\b)\b",
    re.I,
)

# (tag, qual, stream, pct, t10, t12, status, comp_yr, act_bl, clr_bl, gap, exp, exam_t, exam_s, gmat, target, season, track, career, collat)
PROFILES = [
    ("CLASS_10",         "10th Standard",                       "General",              None, 72.0, None, "COMPLETED", 2026, 0, 0, 0.0, 0,  "IELTS", 6.0,  None, "International Foundation",                        "FALL",   "CLASS_10",      "Business",               True),
    ("UG_COMMERCE",      "12th Standard",                       "Commerce",             None, 80.0, 82.0, "COMPLETED", 2026, 0, 0, 0.0, 0,  "IELTS", 6.5,  None, "BCom Accounting",                                 "FALL",   "UNDERGRADUATE", "Accounting",             True),
    ("UG_PCB_NURSING",   "12th Standard",                       "PCB",                  None, 78.0, 78.0, "COMPLETED", 2026, 0, 0, 0.0, 0,  "IELTS", 7.0,  None, "Bachelor of Nursing",                             "FALL",   "UNDERGRADUATE", "Nursing",                True),
    ("AI_CS_PURSUING",   "Bachelor of Technology (B.Tech)",     "Computer Science",     85.0, 82.0, 84.0, "PURSUING",  2027, 0, 0, 0.0, 0,  "IELTS", 7.5,  None, "MSc Artificial Intelligence",                     "FALL",   "POSTGRADUATE",  "Artificial Intelligence",True),
    ("CE_CS_PURSUING",   "Bachelor of Technology (B.Tech)",     "Computer Science",     86.0, 84.0, 85.0, "PURSUING",  2027, 0, 0, 0.0, 3,  "IELTS", 8.0,  None, "Master of Science (Computer Engineering)",        "FALL",   "POSTGRADUATE",  "Computer Engineering",   True),
    ("BCOM_TO_CE_BLOCK", "Bachelor of Commerce (B.Com)",        "Accounting",           82.0, 80.0, 82.0, "PURSUING",  2027, 0, 0, 0.0, 0,  "IELTS", 8.0,  700,  "Master of Science (Computer Engineering)",        "FALL",   "POSTGRADUATE",  "Computer Engineering",   True),
    ("MBA_24MO",         "Bachelor of Commerce (B.Com)",        "Accounting",           80.0, 80.0, 80.0, "COMPLETED", 2024, 0, 0, 0.0, 24, "IELTS", 8.0,  700,  "Master of Business Administration (MBA)",         "FALL",   "MBA",           "General Management",     True),
    ("MBA_0MO_NO_COL",   "Bachelor of Business Administration", "Finance",              80.0, 80.0, 80.0, "COMPLETED", 2026, 0, 0, 0.0, 0,  "IELTS", 7.0,  None, "Master of Business Administration (MBA)",         "FALL",   "MBA",           "Management",             False),
    ("INTL_BIZ_12MO",    "Bachelor of Business Administration", "Finance",              82.0, 80.0, 82.0, "COMPLETED", 2025, 0, 0, 0.0, 12, "IELTS", 7.0,  620,  "MSc International Business",                      "FALL",   "POSTGRADUATE",  "International Business", True),
    ("BIZ_LAW_PURSUING", "Bachelor of Business Administration", "BBA LLB",              89.0, 85.0, 87.0, "PURSUING",  2027, 0, 3, 0.0, 0,  "IELTS", 7.0,  700,  "Master of Laws LLM Law and Business: Management", "FALL",   "POSTGRADUATE",  "Corporate Law",          True),
    ("MECH_12MO",        "Bachelor of Engineering (B.E.)",      "Mechanical Engineering", 78.0, 76.0, 78.0, "COMPLETED", 2025, 0, 0, 0.0, 12, "IELTS", 6.5,  None, "MSc Mechanical Engineering",                      "FALL",   "POSTGRADUATE",  "Mechanical Engineering", True),
    ("ECE_6MO",          "Bachelor of Engineering (B.E.)",      "Electrical Engineering", 80.0, 78.0, 80.0, "COMPLETED", 2025, 0, 0, 0.0, 6,  "IELTS", 7.0,  None, "MSc Electrical Engineering",                      "FALL",   "POSTGRADUATE",  "Electrical Engineering", True),
    ("CIVIL_6MO",        "Bachelor of Technology (B.Tech)",     "Civil Engineering",    77.0, 76.0, 78.0, "COMPLETED", 2025, 0, 0, 0.0, 6,  "IELTS", 6.5,  None, "MSc Civil Engineering",                           "FALL",   "POSTGRADUATE",  "Civil Engineering",      True),
    ("BIOTECH_0MO",      "Bachelor of Science (B.Sc)",          "Biology",              75.0, 74.0, 75.0, "COMPLETED", 2025, 0, 0, 0.0, 0,  "IELTS", 6.5,  None, "MSc Biotechnology",                               "FALL",   "POSTGRADUATE",  "Biotechnology",          True),
    ("DESIGN_UX",        "Bachelor of Design (B.Des)",          "Design",               80.0, 78.0, 80.0, "COMPLETED", 2025, 0, 0, 0.0, 6,  "IELTS", 7.0,  None, "MSc UX Design",                                   "FALL",   "POSTGRADUATE",  "UX Design",              True),
    ("HOSP_TOUR",        "Bachelor of Science (B.Sc)",          "Hospitality",          75.0, 72.0, 75.0, "COMPLETED", 2025, 0, 0, 0.0, 12, "IELTS", 6.5,  None, "MSc Hospitality and Tourism Management",          "FALL",   "POSTGRADUATE",  "Hospitality",            True),
    ("ACTIVE_BL_2",      "Bachelor of Technology (B.Tech)",     "Computer Science",     72.0, 75.0, 75.0, "PURSUING",  2027, 2, 3, 0.0, 0,  "IELTS", 7.0,  None, "MSc Data Science",                                "FALL",   "POSTGRADUATE",  "Data Science",           False),
    ("GAP_3YR",          "Bachelor of Commerce (B.Com)",        "Commerce",             68.0, 72.0, 72.0, "COMPLETED", 2023, 0, 0, 3.0, 0,  "IELTS", 6.5,  None, "MSc Finance",                                     "FALL",   "POSTGRADUATE",  "Finance",                False),
    ("NO_IELTS",         "Bachelor of Technology (B.Tech)",     "Computer Science",     80.0, 82.0, 82.0, "COMPLETED", 2025, 0, 0, 0.0, 12, None,    None, None, "MSc Cyber Security",                              "FALL",   "POSTGRADUATE",  "Cybersecurity",          False),
    ("SPRING_CONFLICT",  "Bachelor of Technology (B.Tech)",     "Computer Science",     82.0, 80.0, 82.0, "PURSUING",  2027, 0, 0, 0.0, 0,  "IELTS", 7.5,  None, "MSc Data Science",                                "SPRING", "POSTGRADUATE",  "Data Science",           True),
    ("DHEEMANTH_LIKE",   "Bachelor of Commerce (B.Com)",        "Accounting",           59.0, 70.0, 72.0, "COMPLETED", 2024, 0, 0, 1.0, 12, "IELTS", 6.0,  None, "Master of Business Administration (MBA)",         "FALL",   "MBA",           "General Management",     True),
]


def audit_catalog(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    print("=== PART A: CATALOG DATA HEALTH (read-only snapshot) ===")
    total_unis = conn.execute("SELECT COUNT(*) FROM universities").fetchone()[0]
    total_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    zero_non_de = conn.execute(
        "SELECT COUNT(*) FROM courses c JOIN universities u ON u.id=c.university_id "
        "WHERE lower(u.country) != 'germany' AND (c.annual_tuition_fee IS NULL OR c.annual_tuition_fee <= 0 OR c.tuition_tbd = 1)"
    ).fetchone()[0]
    null_fee_yr = conn.execute("SELECT COUNT(*) FROM courses WHERE fee_academic_year IS NULL OR trim(fee_academic_year) = ''").fetchone()[0]
    v2027 = conn.execute("SELECT COUNT(*) FROM courses WHERE verification_status = 'VERIFIED_2027'").fetchone()[0]
    research_pg = conn.execute(
        "SELECT COUNT(*) FROM courses WHERE degree_level IN ('PG','POSTGRADUATE') AND ("
        "lower(course_name) LIKE '%- research%' OR lower(course_name) LIKE '%by research%' OR lower(course_name) LIKE '%mres%')"
    ).fetchone()[0]
    print(f"  Universities: {total_unis:,} | Courses: {total_courses:,}")
    print(f"  VERIFIED_2027 rows: {v2027:,} | Missing fee_academic_year: {null_fee_yr:,}")
    print(f"  Non-German zero/TBD fee rows (filtered at runtime): {zero_non_de:,}")
    print(f"  PG research-labeled rows (filtered on taught targets): {research_pg:,}")
    conn.close()


async def run_engine_matrix(tmp_db_path: Path) -> int:
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{tmp_db_path}"
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload
    from app.core.database import AsyncSessionLocal, engine
    from app.models.student import Student, StudentAcademics, StudentExamination, StudentPreferences, StudentFinancials
    from app.models.recommendation import Recommendation
    from app.models.roadmap import Roadmap
    from app.models.university import Course
    from app.services.recommendation_service import RecommendationService
    from app.services.ai_counsellor_service import AICounsellorService
    from app.services.roadmap_engine import RoadmapEngine
    from app.services.domain_taxonomy import DomainTaxonomy

    print(f"\n=== PART B: {len(PROFILES)}-PROFILE ENGINE INVARIANT MATRIX ===")
    total_failures = 0

    for row in PROFILES:
        (tag, qual, stream, pct, t10, t12, status, comp_yr, act_bl, clr_bl,
         gap, exp_mo, exam_t, exam_s, gmat, target, season, track, career, collat) = row
        sid = str(uuid.uuid4())
        async with AsyncSessionLocal() as db:
            db.add(Student(
                id=sid, crm_lead_id=f"INV-{tag}", first_name="Inv", last_name=tag,
                email=f"{tag.lower()}@inv.local", passport_status="VALID",
                passport_validity="VALID_1_2Y" if tag == "DHEEMANTH_LIKE" else "VALID_5_10Y",
                marital_status="MARRIED" if tag == "DHEEMANTH_LIKE" else "SINGLE",
            ))
            db.add(StudentAcademics(
                student_id=sid, highest_qualification=qual, stream_specialisation=stream,
                tenth_percentage=t10, twelfth_percentage=t12, completion_year=comp_yr,
                academic_status=status, undergraduate_percentage=pct, active_backlogs=act_bl,
                total_backlogs_history=clr_bl, academic_gap_years=gap, work_experience_months=exp_mo,
            ))
            if exam_t and exam_s is not None:
                if tag == "DHEEMANTH_LIKE":
                    db.add(StudentExamination(
                        student_id=sid, exam_type=exam_t, status="COMPLETED", overall_score=exam_s,
                        score_sub_listening=6.0, score_sub_reading=6.0, score_sub_writing=5.5, score_sub_speaking=6.0,
                    ))
                else:
                    db.add(StudentExamination(student_id=sid, exam_type=exam_t, status="COMPLETED", overall_score=exam_s))
            if gmat:
                db.add(StudentExamination(student_id=sid, exam_type="GMAT", status="COMPLETED", overall_score=float(gmat)))
            db.add(StudentPreferences(
                student_id=sid, preferred_course=target, preferred_specialisation=career,
                target_intake_season=season, target_intake_year=2027, preferred_countries=["AUTO"],
                career_objectives=career, post_study_work_priority="HIGH",
            ))
            db.add(StudentFinancials(
                student_id=sid,
                total_family_budget_inr=2500000.0 if tag == "DHEEMANTH_LIKE" else 3500000.0,
                annual_budget_inr=1750000.0 if tag == "DHEEMANTH_LIKE" else 2500000.0,
                loan_required=True, has_property_collateral=collat,
            ))
            await db.commit()

        async with AsyncSessionLocal() as db:
            await RecommendationService.generate_recommendations_for_student(sid, db)
            await db.commit()
        async with AsyncSessionLocal() as db:
            ass = await AICounsellorService.generate_counsellor_assessment(sid, db)
            await db.commit()
        async with AsyncSessionLocal() as db:
            await RoadmapEngine.generate_student_roadmap(sid, db, allow_provisional=True)
            await db.commit()
        async with AsyncSessionLocal() as db:
            recs = (await db.execute(
                select(Recommendation)
                .options(selectinload(Recommendation.course).selectinload(Course.university))
                .where(Recommendation.student_id == sid)
            )).scalars().all()
            rm = (await db.execute(
                select(Roadmap).options(selectinload(Roadmap.tasks)).where(Roadmap.student_id == sid)
            )).scalars().first()

        fails = []
        seen_keys = set()
        by_cat = {}
        for r in recs:
            by_cat[r.category] = by_cat.get(r.category, 0) + 1
            c = r.course
            u = c.university
            cn = c.course_name or ""
            cl = cn.lower()
            lv = (c.degree_level or "").upper()
            ctry = (u.country or "").lower()
            fee = float(c.annual_tuition_fee or 0)
            fee_inr = float(c.annual_tuition_fee_inr or 0)

            if ctry != "germany" and (fee <= 0 or fee_inr <= 0 or bool(getattr(c, "tuition_tbd", False))):
                fails.append(f"ZERO_FEE: {u.name} | {cn}")
            if track in ("POSTGRADUATE", "MBA") and RESEARCH_RX.search(cn):
                fails.append(f"RESEARCH: {u.name} | {cn}")
            if track == "CLASS_10" and (lv in ("PG", "POSTGRADUATE", "PHD") or CLASS10_BAD_RX.search(cn)):
                fails.append(f"CLASS10_PG: {u.name} | {cn} ({lv})")
            if track == "UNDERGRADUATE" and lv in ("PG", "POSTGRADUATE", "PHD"):
                fails.append(f"UG_PG: {u.name} | {cn} ({lv})")
            if track in ("POSTGRADUATE", "MBA") and NONDEG_RX.search(cn):
                fails.append(f"NON_DEGREE: {u.name} | {cn}")
            if track in ("POSTGRADUATE", "MBA") and NONFT_RX.search(cn):
                fails.append(f"NON_FT: {u.name} | {cn}")
            if exp_mo < 36 and EXEC_RX.search(cn):
                fails.append(f"EXEC_LOW_EXP: {u.name} | {cn}")
            if tag == "BCOM_TO_CE_BLOCK":
                fails.append(f"BCOM_TO_CE: {u.name} | {cn}")
            if tag == "BIZ_LAW_PURSUING" and LAW_BAD_RX.search(cn):
                fails.append(f"LAW_VOCATIONAL_OR_CRIM: {u.name} | {cn}")
            if tag == "UG_PCB_NURSING" and "mechanical engineering" in cl:
                fails.append(f"NURSING_MECH: {u.name} | {cn}")
            if tag == "CE_CS_PURSUING" and any(x in cl for x in ("geoinform", "cartography", "decision analytics", "computational math", "game", "visual and interactive", "leadership")):
                fails.append(f"CE_DRIFT: {u.name} | {cn}")
            if tag == "AI_CS_PURSUING" and any(x in cl for x in ("for science", "align", "conversion", "geoinform", "digital chemistry", "fashion")):
                fails.append(f"AI_DRIFT: {u.name} | {cn}")
            if tag == "INTL_BIZ_12MO" and any(x in cl for x in ("construction", "marine", "hospitality", "sports", "intellectual property", "design innovation", "cross-cultural", "zoo", "animal")):
                fails.append(f"IB_DRIFT: {u.name} | {cn}")
            dk = DomainTaxonomy.course_dedup_key(u.name, cn)
            if dk in seen_keys:
                fails.append(f"DUP: {u.name} | {cn}")
            seen_keys.add(dk)

        # Tier safety invariants
        if tag in ("ACTIVE_BL_2", "GAP_3YR", "NO_IELTS", "SPRING_CONFLICT") and by_cat.get("SAFE", 0) > 0:
            fails.append(f"UNSAFE_SAFE_TIER: got SAFE={by_cat.get('SAFE')} for {tag}")

        # SWOT invariants
        sw = " ".join(ass.swot.strengths + ass.swot.weaknesses + ass.swot.opportunities + ass.swot.risks).lower()
        if status == "PURSUING" and "conditional offer" not in sw:
            fails.append("SWOT_MISSING_PURSUING_CONDITIONAL")
        if status == "COMPLETED" and any(x in sw for x in ("still studying", "currently pursuing")):
            fails.append("SWOT_FALSE_PURSUING")
        if tag == "MBA_0MO_NO_COL" and "24+" not in sw:
            fails.append("SWOT_MISSING_MBA_EXP_WARNING")
        if tag == "BCOM_TO_CE_BLOCK" and "background mismatch" not in sw:
            fails.append("SWOT_MISSING_BG_MISMATCH")
        if tag == "BIZ_LAW_PURSUING" and "mba/management" in sw:
            fails.append("SWOT_GMAT_MBA_ON_LAW")
        if tag == "MBA_24MO" and "gmat 700" not in sw:
            fails.append("SWOT_MISSING_GMAT_700")
        if tag == "SPRING_CONFLICT" and "timing" not in sw:
            fails.append("SWOT_MISSING_SPRING_TIMING")
        if tag == "NO_IELTS" and "english" not in sw:
            fails.append("SWOT_MISSING_ENGLISH_WARNING")
        if tag == "DHEEMANTH_LIKE":
            if "unrestricted eligibility" in sw or "uk tier 1" in sw:
                fails.append("SWOT_FALSE_TIER1_CLAIM")
            if "writing 5.5" not in sw:
                fails.append("SWOT_MISSING_WRITING_55")
            if "dependent" not in sw and "married" not in sw:
                fails.append("SWOT_MISSING_MARRIED_DEPENDENT_ALERT")
            if "59.0%" not in sw:
                fails.append("SWOT_MISSING_59_CUTOFF_NOTE")
            mv_txt = str((ass.university_matches_analysis or {}).get("verdict") or "").lower()
            if "meets direct entry across" in mv_txt:
                fails.append("MATCHES_VERDICT_OVERCLAIMS_59")
        if any("/ academic" in o.lower() for o in ass.swot.opportunities):
            if not any(any(k in str(m).lower() for k in ("gpa", "percentage", "grade", "backlog")) for r in recs if r.category == "POTENTIALLY_ELIGIBLE" for m in (r.missing_requirements or [])):
                fails.append("SWOT_FALSE_ACADEMIC_GAP_LABEL")

        # Roadmap chronology invariant: Visa Decision start <= Accommodation start <= Flight start <= Departure start
        if rm and rm.tasks:
            t_map = {t.stage_name.split(".", 1)[0].strip(): t for t in rm.tasks if "." in t.stage_name}
            if "16" in t_map and "17" in t_map and "18" in t_map and "20" in t_map:
                if not (t_map["16"].start_date <= t_map["17"].start_date <= t_map["18"].start_date <= t_map["20"].start_date):
                    fails.append(f"ROADMAP_ORDER: 16={t_map['16'].start_date} 17={t_map['17'].start_date} 18={t_map['18'].start_date} 20={t_map['20'].start_date}")

        state = "PASS" if not fails else "FAIL"
        total_failures += len(fails)
        print(f"  [{state}] {tag:17s} | n={len(recs):2d} {by_cat}")
        for f in fails[:5]:
            print(f"         -> {f}")

    await engine.dispose()
    print(f"\n=== RESULT: {'ALL ' + str(len(PROFILES)) + ' PROFILES PASSED' if total_failures == 0 else f'FAILED ({total_failures} violations)'} ===")
    return 0 if total_failures == 0 else 1


def main() -> int:
    if not LIVE_DB.exists():
        print(f"ERROR: {LIVE_DB} not found", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as td:
        tmp_db = Path(td) / "audit_copy.db"
        shutil.copy2(LIVE_DB, tmp_db)
        audit_catalog(tmp_db)
        return asyncio.run(run_engine_matrix(tmp_db))


if __name__ == "__main__":
    raise SystemExit(main())
