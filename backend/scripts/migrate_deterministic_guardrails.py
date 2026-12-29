#!/usr/bin/env python3
"""
Idempotent SQLite Schema Migration + Guardrail Backfill for Right Fit AI.

Safely adds all deterministic guardrail columns to `courses` and
`student_academics`, creates/seeds `country_visa_floors`, and backfills
verified institutional/program rules for known failure modes (without
dropping or deleting any existing rows).
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import List

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.services.visa_floors import COUNTRY_VISA_FLOORS  # noqa: E402

DEFAULT_DB = REPO_ROOT / "rightfit.db"

COURSE_NEW_COLS = [
    ("verification_status", "TEXT NOT NULL DEFAULT 'NEEDS_MANUAL_REVIEW'"),
    ("is_conversion", "INTEGER NOT NULL DEFAULT 0"),
    ("awarding_body_type", "TEXT DEFAULT 'DEGREE_GRANTING'"),
    ("subfield_tags", "TEXT"),
    ("admission_pathways_json", "TEXT"),
    ("max_cleared_backlogs", "INTEGER"),
    ("core_cs_backlog_cap", "INTEGER"),
    ("min_last_2yr_pct", "REAL"),
    ("min_ug_gpa_4", "REAL"),
    ("gre_policy", "TEXT DEFAULT 'UNKNOWN'"),
    ("gre_quant_min", "INTEGER"),
    ("gre_verbal_min", "INTEGER"),
    ("gre_awa_min", "REAL"),
    ("fee_academic_year", "TEXT"),
    ("fee_basis", "TEXT"),
    ("priority_deadline", "DATE"),
    ("final_deadline", "DATE"),
    ("selectivity_band", "TEXT"),
]

ACAD_NEW_COLS = [
    ("core_cs_backlogs", "INTEGER DEFAULT 0"),
    ("last_2yr_pct", "REAL"),
]

SUBFIELD_PATTERNS = [
    ("ai_ml", re.compile(r"\b(artificial\s+intelligence|machine\s+intelligence|machine\s+learning|deep\s+learning|computer\s+vision|generative\s+ai|natural\s+language\s+processing|\bnlp\b|\bai\b)\b", re.I)),
    ("data_science", re.compile(r"\b(data\s+science|data\s+analytics|big\s+data)\b", re.I)),
    ("cybersecurity", re.compile(r"\b(cyber\s?security|information\s+security|digital\s+forensics|infosec|ethical\s+hacking)\b", re.I)),
    ("devops", re.compile(r"\b(devops|site\s+reliability|platform\s+engineering)\b", re.I)),
    ("edge_computing", re.compile(r"\b(edge\s+computing|fog\s+computing)\b", re.I)),
    ("hpc", re.compile(r"\b(high[\s-]performance\s+computing|\bhpc\b|supercomputing)\b", re.I)),
    ("software_eng", re.compile(r"\b(software\s+engineering|software\s+development)\b", re.I)),
    ("core_cs", re.compile(r"\b(computer\s+science|computing\s+science|msc\s+(?:in\s+)?computing|advanced\s+computing|computer\s+engineering)\b", re.I)),
    ("policy", re.compile(r"\b(policy|societies|society|ethics|governance|digital\s+humanities)\b", re.I)),
    ("business_analytics", re.compile(r"\b(business\s+analytics|financial\s+analytics|marketing\s+analytics)\b", re.I)),
]


def infer_subfield_tags(course_name: str, spec: str = "") -> List[str]:
    blob = f"{course_name or ''} {spec or ''}"
    tags = [tag for tag, rx in SUBFIELD_PATTERNS if rx.search(blob)]
    # Pure policy/societies MA is NOT ai_ml unless explicitly MSC/CS
    if "policy" in tags and re.match(r"^\s*m\.?a\.?\b", course_name or "", re.I):
        tags = [t for t in tags if t != "ai_ml"]
    return tags


def infer_selectivity_band(qs_ranking) -> str:
    if qs_ranking is not None:
        if qs_ranking <= 150:
            return "HIGH"
        if qs_ranking <= 500:
            return "MID"
    return "ACCESSIBLE"


def migrate_db(db_path: Path) -> None:
    con = sqlite3.connect(str(db_path))
    cur = con.cursor()

    # 1. Add missing columns safely
    existing_courses = {r[1] for r in cur.execute("PRAGMA table_info(courses)").fetchall()}
    for col, ctype in COURSE_NEW_COLS:
        if col not in existing_courses:
            cur.execute(f"ALTER TABLE courses ADD COLUMN {col} {ctype}")

    existing_acad = {r[1] for r in cur.execute("PRAGMA table_info(student_academics)").fetchall()}
    for col, ctype in ACAD_NEW_COLS:
        if col not in existing_acad:
            cur.execute(f"ALTER TABLE student_academics ADD COLUMN {col} {ctype}")

    # 2. Create & seed country_visa_floors
    cur.execute("""
        CREATE TABLE IF NOT EXISTS country_visa_floors (
            country VARCHAR(100) PRIMARY KEY,
            currency VARCHAR(10) NOT NULL,
            annual_living_floor_outer FLOAT NOT NULL,
            annual_living_floor_metro FLOAT NOT NULL,
            monthly_living_outer FLOAT NOT NULL,
            monthly_living_metro FLOAT NOT NULL,
            upfront_tuition_min_local FLOAT DEFAULT 0.0,
            travel_buffer_local FLOAT DEFAULT 0.0,
            visa_fee_local FLOAT DEFAULT 0.0,
            effective_date VARCHAR(20) NOT NULL,
            mandate_summary TEXT NOT NULL,
            psw_summary TEXT,
            milestones_json TEXT
        )
    """)
    for spec in COUNTRY_VISA_FLOORS.values():
        cur.execute("""
            INSERT INTO country_visa_floors (
                country, currency, annual_living_floor_outer, annual_living_floor_metro,
                monthly_living_outer, monthly_living_metro, upfront_tuition_min_local,
                travel_buffer_local, visa_fee_local, effective_date, mandate_summary,
                psw_summary, milestones_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(country) DO UPDATE SET
                currency=excluded.currency,
                annual_living_floor_outer=excluded.annual_living_floor_outer,
                annual_living_floor_metro=excluded.annual_living_floor_metro,
                monthly_living_outer=excluded.monthly_living_outer,
                monthly_living_metro=excluded.monthly_living_metro,
                upfront_tuition_min_local=excluded.upfront_tuition_min_local,
                travel_buffer_local=excluded.travel_buffer_local,
                visa_fee_local=excluded.visa_fee_local,
                effective_date=excluded.effective_date,
                mandate_summary=excluded.mandate_summary,
                psw_summary=excluded.psw_summary,
                milestones_json=excluded.milestones_json
        """, (
            spec["country"], spec["currency"], spec["annual_living_floor_outer"],
            spec["annual_living_floor_metro"], spec["monthly_living_outer"],
            spec["monthly_living_metro"], spec["upfront_tuition_min_local"],
            spec["travel_buffer_local"], spec["visa_fee_local"], spec["effective_date"],
            spec["mandate_summary"], spec["psw_summary"], json.dumps(spec["milestones"]),
        ))

    # 3. Bulk deterministic backfill across all courses (non-destructive)
    rows = cur.execute("""
        SELECT c.id, u.name, u.country, u.qs_ranking, c.course_name, c.specialisation,
               c.gre_required, c.min_gre_quant, c.confidence_level, c.fee_basis, c.fee_academic_year
        FROM courses c JOIN universities u ON c.university_id = u.id
    """).fetchall()

    updates = []
    for cid, uname, country, qs, cname, spec, gre_req, min_gq, conf, f_basis, f_yr in rows:
        ul = (uname or "").lower()
        cl = (cname or "").lower().strip()
        tags = infer_subfield_tags(cname or "", spec or "")
        sel = infer_selectivity_band(qs)

        # Conversion MSc CS flags (Bath, Exeter, Newcastle, Birmingham, plus explicit keywords)
        is_conv = 1 if (
            any(k in f"{cl} {(spec or '').lower()}" for k in ("conversion", "non-computing", "non computing", "non-cs"))
            or (
                country == "United Kingdom"
                and (
                    ("university of birmingham" in ul and cl in {"computer science", "msc computer science", "computer science msc"})
                    or ("university of bath" in ul and cl in {"computer science msc", "msc computer science", "computer science"})
                    or ("university of exeter" in ul and cl in {"computer science (1 year)", "computer science msc", "msc computer science"})
                    or ("newcastle university" in ul and cl in {"computer science", "msc computer science", "computer science msc"})
                )
            )
        ) else 0

        award_type = "PARTNER_FRANCHISE" if any(
            k in ul for k in ("bsbi", "berlin school of business", "macromedia", "university of europe for applied sciences")
        ) else "DEGREE_GRANTING"

        if gre_req:
            gre_pol = "REQUIRED"
        elif country == "United States":
            gre_pol = "OPTIONAL"
        else:
            gre_pol = "UNKNOWN"

        ver_status = (
            "VERIFIED_2027" if conf == "VERIFIED_OFFICIAL"
            else ("VERIFIED_2026_REF" if conf in {"VERIFIED_PARTNER", "CATALOG_IMPORTED", "ESTIMATED_PARTNER_FEE"} else "NEEDS_MANUAL_REVIEW")
        )

        updates.append((
            ver_status, is_conv, award_type, json.dumps(tags),
            gre_pol, min_gq, sel, f_basis or "ANNUAL", f_yr or "2026-27", cid
        ))

    cur.executemany("""
        UPDATE courses SET
            verification_status = ?,
            is_conversion = ?,
            awarding_body_type = ?,
            subfield_tags = ?,
            gre_policy = ?,
            gre_quant_min = COALESCE(gre_quant_min, ?),
            selectivity_band = ?,
            fee_basis = COALESCE(fee_basis, ?),
            fee_academic_year = COALESCE(fee_academic_year, ?)
        WHERE id = ?
    """, updates)

    # 4. Targeted verified institutional rules from Jonathan Sam regression spec
    # University of Windsor — MAC (core CS backlog cap: reject >= 2)
    cur.execute("""
        UPDATE courses SET
            max_cleared_backlogs = 1,
            core_cs_backlog_cap = 2,
            min_last_2yr_pct = 70.0
        WHERE university_id IN (SELECT id FROM universities WHERE lower(name) LIKE '%university of windsor%')
          AND lower(course_name) LIKE '%applied computing%'
    """)

    # University of Memphis — MS CS (GRE required, Q153)
    cur.execute("""
        UPDATE courses SET
            gre_policy = 'REQUIRED',
            gre_quant_min = 153,
            min_gre_quant = 153
        WHERE university_id IN (SELECT id FROM universities WHERE lower(name) LIKE '%university of memphis%')
          AND lower(course_name) LIKE '%m.s. in computer science%'
    """)

    # Missouri S&T — MS CS (GRE required, Q155)
    cur.execute("""
        UPDATE courses SET
            gre_policy = 'REQUIRED',
            gre_quant_min = 155,
            min_gre_quant = 155
        WHERE university_id IN (SELECT id FROM universities WHERE lower(name) LIKE '%missouri university of science%')
          AND lower(course_name) LIKE '%m.s. in computer science%'
    """)

    # TU Dublin — MSc Computer Science (Advanced Software Development): OR-ed pathways!
    tu_pathways = json.dumps([
        {"min_ug_pct": 65.0, "ug_honours": "2.1", "requires_cs_major": True, "min_exp_mo": 0},
        {"min_ug_pct": 55.0, "ug_honours": "2.2", "requires_cs_major": True, "min_exp_mo": 24},
    ])
    cur.execute("""
        UPDATE courses SET
            admission_pathways_json = ?,
            work_experience_min_months = 0,
            fee_basis = 'TOTAL_PROGRAM'
        WHERE university_id IN (SELECT id FROM universities WHERE lower(name) LIKE '%technological university dublin%' OR lower(name) = 'tu dublin')
          AND lower(course_name) LIKE '%advanced software development%'
    """, (tu_pathways,))

    # WPI — MCS (GRE optional)
    cur.execute("""
        UPDATE courses SET gre_policy = 'OPTIONAL', gre_required = 0, gre_quant_min = NULL
        WHERE university_id IN (SELECT id FROM universities WHERE lower(name) LIKE '%worcester polytechnic%')
          AND lower(course_name) LIKE '%computer science%'
    """)

    # SUNY Buffalo — MS CSE (GRE optional, priority deadline Dec 15, 2026)
    cur.execute("""
        UPDATE courses SET
            gre_policy = 'OPTIONAL',
            gre_required = 0,
            gre_quant_min = NULL,
            priority_deadline = '2026-12-15',
            final_deadline = '2027-02-01'
        WHERE university_id IN (SELECT id FROM universities WHERE lower(name) LIKE '%suny%buffalo%' OR lower(name) LIKE '%new york at buffalo%')
          AND lower(course_name) LIKE '%computer science%'
    """)

    # University of Ottawa — MCS Applied AI (70% last-2yr cutoff, ensure annual fee basis)
    cur.execute("""
        UPDATE courses SET
            min_last_2yr_pct = 70.0,
            min_ug_percentage = 70.0,
            fee_basis = 'ANNUAL'
        WHERE university_id IN (SELECT id FROM universities WHERE lower(name) = 'university of ottawa')
          AND lower(course_name) LIKE '%applied%'
    """)

    # Fix Jonathan Sam's stored GRE subscore cleanly if NULL on overall_score == 300
    cur.execute("""
        UPDATE student_examinations
        SET score_sub_quant = 153, score_sub_verbal = 147
        WHERE student_id = 'a1777192-ced3-413b-97ac-763a7b324205'
          AND upper(exam_type) = 'GRE'
          AND overall_score = 300.0
          AND score_sub_quant IS NULL
    """)

    con.commit()
    stats = {
        "total_courses": len(updates),
        "conversions_flagged": cur.execute("SELECT COUNT(*) FROM courses WHERE is_conversion = 1").fetchone()[0],
        "franchise_flagged": cur.execute("SELECT COUNT(*) FROM courses WHERE awarding_body_type = 'PARTNER_FRANCHISE'").fetchone()[0],
        "visa_floors_seeded": cur.execute("SELECT COUNT(*) FROM country_visa_floors").fetchone()[0],
        "pathways_set": cur.execute("SELECT COUNT(*) FROM courses WHERE admission_pathways_json IS NOT NULL").fetchone()[0],
        "windsor_caps": cur.execute("SELECT COUNT(*) FROM courses WHERE core_cs_backlog_cap IS NOT NULL").fetchone()[0],
        "priority_deadlines": cur.execute("SELECT COUNT(*) FROM courses WHERE priority_deadline IS NOT NULL").fetchone()[0],
    }
    con.close()
    print("[MIGRATION OK]", stats)


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB
    migrate_db(target)
