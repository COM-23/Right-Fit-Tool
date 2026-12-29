#!/usr/bin/env python3
"""
Idempotent migration fixing every verified fee, rule, deadline, basis, and
delivery-mode mismatch identified in Jonathan Sam Run 3 audit (2026-12-28).

Does NOT touch Jonathan Sam's exam rows (GMAT 545.0 / TOEFL 110 / no GRE row).
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_DB = Path(__file__).resolve().parents[2] / "rightfit.db"

NEW_COURSE_COLS = [
    ("fee_lock_deadline", "DATE"),
    ("delivery_mode", "TEXT DEFAULT 'ON_CAMPUS'"),
    ("visa_eligible", "INTEGER DEFAULT 1"),
    ("required_prereqs_json", "TEXT"),
    ("gre_admitted_q_avg", "INTEGER"),
    ("gre_advisory_note", "TEXT"),
]

# Each rule matches (uni_like, course_like) and applies exact field updates
PATCHES: List[Dict[str, Any]] = [
    # UK
    {
        "uni": "%loughborough university, london%",
        "course": "%computer science%",
        "set": {
            "annual_tuition_fee": 27000.0,
            "fee_academic_year": "2027-28",
            "fee_basis": "ANNUAL",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "loughborough university",
        "course": "%advanced computer science%",
        "exact_uni": True,
        "set": {
            "annual_tuition_fee": 31750.0,
            "fee_academic_year": "2027-28",
            "fee_basis": "ANNUAL",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%university of york%",
        "course": "%advanced computer science%",
        "set": {
            "annual_tuition_fee": 33900.0,
            "fee_academic_year": "2027-28",
            "fee_basis": "ANNUAL",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%university of strathclyde%",
        "course": "%advanced computer science%",
        "set": {
            "annual_tuition_fee": 33800.0,
            "fee_academic_year": "2027-28",
            "fee_basis": "ANNUAL",
            "verification_status": "VERIFIED_2027",
        },
    },
    # Ireland
    {
        "uni": "%technological university dublin%",
        "course": "%human centered%",
        "set": {
            "annual_tuition_fee": 15950.0,
            "fee_academic_year": "2027-28",
            "fee_basis": "TOTAL_PROGRAM",
            "delivery_mode": "HYBRID",
            "visa_eligible": 0,
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%trinity college dublin%",
        "course": "%high performance computing%",
        "set": {
            "annual_tuition_fee": 24530.0,
            "fee_academic_year": "2027-28",
            "fee_basis": "ANNUAL",
            "subfield_tags": json.dumps(["hpc", "systems"]),
            "verification_status": "VERIFIED_2027",
        },
    },
    # US
    {
        "uni": "%colorado state university%",
        "course": "%computer science%",
        "set": {
            "gre_policy": "INTL_REQUIRED",
            "gre_quant_min": 162,  # ~75th percentile Quant guideline
            "gre_advisory_note": "Intl applicants without US transcript must submit GRE (~75th pct Quant); Fall 2027 closes Jan 15, 2027",
            "final_deadline": "2027-01-15",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%worcester polytechnic%",
        "course": "%applied logic%",
        "set": {
            "gre_policy": "OPTIONAL",
            "gre_admitted_q_avg": 162,
            "min_ug_percentage": 65.0,
            "min_ug_gpa_4": 3.0,
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%drexel university%",
        "course": "%computer science%",
        "set": {
            "gre_policy": "OPTIONAL",
            "gre_advisory_note": "3.0 GPA guideline (GRE recommended if <3.0); shifting to semester calendar Aug 2027",
            "min_ug_gpa_4": 3.0,
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%illinois institute of technology%",
        "course": "%computer science%",
        "set": {
            "gre_policy": "OPTIONAL",
            "priority_deadline": "2027-01-31",
            "final_deadline": "2027-06-15",
            "gre_advisory_note": "Priority #1: Jan 31, 2027 | Priority #2: Apr 15, 2027 | Regular outside US: Jun 15, 2027",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%university of tennessee, knoxville%",
        "course": "%computer science%",
        "set": {
            "annual_tuition_fee": 32462.0,
            "fee_academic_year": "2026-27",
            "fee_basis": "ANNUAL",
            "gre_policy": "OPTIONAL",
            "final_deadline": "2027-04-15",
            "verification_status": "VERIFIED_2026_REF",
        },
    },
    {
        "uni": "%seattle university%",
        "course": "%computer science%",
        "set": {
            "min_ug_gpa_4": 3.0,
            "min_last_2yr_pct": 65.0,
            "required_prereqs_json": json.dumps(["java", "cpp"]),
            "gre_advisory_note": "Requires 3.0 GPA in last 60 sem/90 qtr credits + Java & C++ coursework",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%university of memphis%",
        "course": "%computer science%",
        "set": {
            "gre_policy": "REQUIRED",
            "gre_quant_min": 153,
            "verification_status": "VERIFIED_2027",
        },
    },
    # Canada
    {
        "uni": "%university of ottawa%",
        "course": "%applied ai%",
        "set": {
            "min_ug_percentage": 70.0,
            "min_last_2yr_pct": 70.0,
            "final_deadline": "2027-02-01",
            "gre_advisory_note": "Verify net CAD tuition directly on uottawa.ca (range ~CAD 17,329-21,329/yr)",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%seneca polytechnic%",
        "course": "%artificial intelligence%",
        "set": {
            "annual_tuition_fee": 30000.0,  # 40,000 total / (16/12) yr
            "duration_months": 16,
            "fee_basis": "ANNUAL",
            "fee_academic_year": "2027-28",
            "gre_advisory_note": "4 semesters x CAD 10,000 = CAD 40,000 total (16 mo)",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%niagara falls%",
        "course": "%applied ai%",
        "set": {
            "duration_months": 18,
            "annual_tuition_fee": 30000.0,  # 45,000 gross over 18 mo
            "fee_basis": "ANNUAL",
            "min_ug_gpa_4": 3.0,
            "gre_advisory_note": "18-month program; ~CAD 45,000 gross (verify net after 2027 awards); 3.0/4.33 CGPA",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%british columbia institute of technology%",
        "course": "%applied computing%",
        "set": {
            "duration_months": 24,
            "priority_deadline": "2027-01-31",
            "gre_advisory_note": "2-year competitive cohort; Round 1 closes Jan 31, 2027",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%ontario tech university%",
        "course": "%software%",
        "set": {
            "duration_months": 16,
            "min_last_2yr_pct": 70.0,
            "gre_advisory_note": "Requires B (3.0/4.3) overall and in last 2 yrs; 16-mo Software Eng focus",
            "verification_status": "VERIFIED_2027",
        },
    },
    # Australia
    {
        "uni": "%australian national university%",
        "course": "%master of computing%",
        "set": {
            "annual_tuition_fee": 57640.0,
            "fee_academic_year": "2027-28",
            "fee_basis": "ANNUAL",
            "gre_advisory_note": "Uses 5.0/7.0 GPA equivalence; indicative 2027 AUD 57,640/yr",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%university of queensland%",
        "course": "%master of computer science%",
        "set": {
            "annual_tuition_fee": 60952.0,
            "duration_months": 18,
            "fee_academic_year": "2027-28",
            "fee_basis": "ANNUAL",
            "final_deadline": "2027-05-31",
            "gre_advisory_note": "1-1.5 yr duration; uses 5.0/7.0 GPA; S2 closes May 31, 2027",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%university of notre dame%",
        "course": "%computer science%",
        "set": {
            "annual_tuition_fee": 35000.0,
            "fee_academic_year": "2027-28",
            "fee_basis": "ANNUAL",
            "gre_advisory_note": "2027 international indicative AUD 35,000/yr (verify on offer letter)",
            "verification_status": "VERIFIED_2027",
        },
    },
    # Germany
    {
        "uni": "%srh university%leipzig%",
        "course": "%big data%",
        "set": {
            "annual_tuition_fee": 13900.0,  # EUR 6,950/sem x 2
            "fee_basis": "ANNUAL",
            "fee_academic_year": "2027-28",
            "fee_lock_deadline": "2027-01-10",
            "gre_advisory_note": "DAAD EUR 6,950/sem non-EU; new SRH fees apply Jan 11, 2027 (lock 2026 rate by Jan 10)",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%srh university%dresden%",
        "course": "%big data%",
        "set": {
            "annual_tuition_fee": 13900.0,  # EUR 6,950/sem x 2
            "fee_basis": "ANNUAL",
            "fee_academic_year": "2027-28",
            "fee_lock_deadline": "2027-01-10",
            "gre_advisory_note": "DAAD EUR 6,950/sem non-EU; new SRH fees apply Jan 11, 2027 (lock 2026 rate by Jan 10)",
            "verification_status": "VERIFIED_2027",
        },
    },
    {
        "uni": "%steinbeis%",
        "course": "%data analytics%",
        "set": {
            "annual_tuition_fee": 14400.0,
            "duration_months": 12,
            "fee_basis": "TOTAL_PROGRAM",
            "fee_academic_year": "2027-28",
            "gre_advisory_note": "Official EUR 14,400 total (+EUR 500 fees) for 2 sem / 60 ECTS (M.A. track)",
            "verification_status": "VERIFIED_2027",
        },
    },
]


def main(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    existing_cols = {r[1] for r in conn.execute("PRAGMA table_info(courses)").fetchall()}
    for col, ctype in NEW_COURSE_COLS:
        if col not in existing_cols:
            conn.execute(f"ALTER TABLE courses ADD COLUMN {col} {ctype}")

    # Create export_audit_log & institution_aliases if missing
    conn.execute("""
        CREATE TABLE IF NOT EXISTS export_audit_log (
            export_id TEXT PRIMARY KEY,
            student_ref TEXT NOT NULL,
            as_of_date TEXT NOT NULL,
            unique_institutions INTEGER NOT NULL,
            total_programs INTEGER NOT NULL,
            passed_gate INTEGER NOT NULL,
            violations_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS institution_aliases (
            normalized_alias TEXT PRIMARY KEY,
            canonical_key TEXT NOT NULL
        )
    """)
    aliases = [
        ("media design university of applied sciences", "mediadesign hochschule"),
        ("mdh university of applied sciences", "mediadesign hochschule"),
        ("mediadesign hochschule", "mediadesign hochschule"),
        ("srh university berlin campus", "srh university"),
        ("srh university dresden campus", "srh university"),
        ("srh university leipzig campus", "srh university"),
        ("srh university heidelberg campus", "srh university"),
        ("srh university berlin", "srh university"),
        ("atlantic technological university galway mayo", "atlantic technological university"),
        ("atlantic technological university letterkenny", "atlantic technological university"),
        ("atlantic technological university sligo", "atlantic technological university"),
        ("loughborough university london", "loughborough university"),
        ("university of huddersfield london", "university of huddersfield"),
        ("lakehead university barrie stem hub", "lakehead university"),
        ("lakehead university thunder bay campus", "lakehead university"),
        ("university of wollongong dubai", "university of wollongong"),
        ("curtin university dubai", "curtin university"),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO institution_aliases (normalized_alias, canonical_key) VALUES (?, ?)",
        aliases,
    )

    total_updated = 0
    for rule in PATCHES:
        u_pat = rule["uni"]
        c_pat = rule["course"]
        exact_uni = rule.get("exact_uni", False)
        if exact_uni:
            rows = conn.execute(
                """
                SELECT c.id, u.name, c.course_name FROM courses c
                JOIN universities u ON c.university_id = u.id
                WHERE LOWER(u.name) = ? AND LOWER(c.course_name) LIKE ?
                """,
                (u_pat, c_pat),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT c.id, u.name, c.course_name FROM courses c
                JOIN universities u ON c.university_id = u.id
                WHERE LOWER(u.name) LIKE ? AND LOWER(c.course_name) LIKE ?
                """,
                (u_pat, c_pat),
            ).fetchall()
        set_cols = rule["set"]
        assignments = ", ".join(f"{k} = ?" for k in set_cols.keys())
        params = list(set_cols.values())
        for r in rows:
            conn.execute(f"UPDATE courses SET {assignments} WHERE id = ?", params + [r["id"]])
            total_updated += 1
            print(f"UPDATED [{r['name']}] {r['course_name'][:48]} -> {set_cols}")

    conn.commit()
    conn.close()
    print(f"\nDONE: updated {total_updated} course rows in {db_path}")


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB
    main(p)
