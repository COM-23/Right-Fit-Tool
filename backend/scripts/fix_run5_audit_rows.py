#!/usr/bin/env python3
"""
Idempotent migration fixing all Run 5 audit items in rightfit.db (2026-12-28):
  - 10 stale 2026-27 UK/Ireland fees upgraded to 2027-28 published figures
  - Colorado State hardcoded Q162 cleared -> "75th percentile Quant" advisory
  - UMBC Human-Centered Computing fee/deadline/HCI note & MID selectivity
  - SETU Enterprise Software tagged devops/enterprise (so Applied AI wins for AI/ML)
  - Acadia & Guelph PG durations fixed (16 mo) so multi-year totals display
  - Authentic per-program grading/interview/IELTS rules for Dalhousie, UNF, BCIT,
    Ontario Tech, ANU, UQ, WPI, UNB, Galway, UCC, Drexel, Cincinnati, CMU, VCU
  - Does NOT alter Jonathan Sam's exam rows (IELTS 8.0 / GMAT 555.0 / no GRE).
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_DB = Path(__file__).resolve().parents[2] / "rightfit.db"

PG_ONLY_FILTER = (
    "AND (LOWER(c.course_name) LIKE '%msc%' OR LOWER(c.course_name) LIKE '%m.s.%' "
    "OR LOWER(c.course_name) LIKE '%ms %' OR LOWER(c.course_name) LIKE '%master%' "
    "OR LOWER(c.course_name) LIKE '%meng%' OR LOWER(c.course_name) LIKE '%m.eng%' "
    "OR LOWER(c.course_name) LIKE '%advanced computer science%') "
    "AND LOWER(c.course_name) NOT LIKE '%pre-master%' "
    "AND LOWER(c.course_name) NOT LIKE '%bachelor%' "
    "AND LOWER(c.course_name) NOT LIKE '%bsc%' "
    "AND LOWER(c.course_name) NOT LIKE '%mphil%' "
    "AND LOWER(c.course_name) NOT LIKE '%msci%' "
    "AND LOWER(c.course_name) NOT LIKE '%research%'"
)

PATCHES: List[Dict[str, Any]] = [
    # 1. Stale 2026-27 UK & Ireland fees -> 2027-28
    {"uni": "%dublin city university%", "course": "%computing%", "set": {"annual_tuition_fee": 25000.0, "fee_academic_year": "2027-28", "gre_advisory_note": "EUR 25,000 non-EU (2027-28, before EUR 4,400 intl scholarship)", "verification_status": "VERIFIED_2027"}},
    {"uni": "%university of sheffield%", "course": "%advanced computer science%", "set": {"annual_tuition_fee": 34550.0, "fee_academic_year": "2027-28", "verification_status": "VERIFIED_2027"}},
    {"uni": "%university college cork%", "course": "%computing science%", "set": {"annual_tuition_fee": 29614.0, "fee_academic_year": "2027-28", "gre_advisory_note": "2H1 (~65% / First Division); confirm college division rule", "verification_status": "VERIFIED_2027"}},
    {"uni": "%university college dublin%", "course": "%computer science (negotiated learning)%", "set": {"annual_tuition_fee": 33055.0, "fee_academic_year": "2027-28", "verification_status": "VERIFIED_2027"}},
    {"uni": "%university of galway%", "course": "%computer science%", "set": {"annual_tuition_fee": 29450.0, "fee_academic_year": "2027-28", "gre_advisory_note": "EUR 29,300 + EUR 150 levy (2027-28 ref); 70-75% India guide", "verification_status": "VERIFIED_2027"}},
    {"uni": "%cardiff university%", "course": "%advanced computer science%", "set": {"annual_tuition_fee": 33950.0, "fee_academic_year": "2027-28", "verification_status": "VERIFIED_2027"}},
    {"uni": "%university of sussex%", "course": "%advanced computer science%", "set": {"annual_tuition_fee": 25700.0, "fee_academic_year": "2027-28", "gre_advisory_note": "Verify ~GBP 25,700 2027-28 fee on sussex.ac.uk", "verification_status": "VERIFIED_2026_REF"}},
    {"uni": "%university of leeds%", "course": "%advanced computer science%", "set": {"annual_tuition_fee": 34600.0, "fee_academic_year": "2027-28", "verification_status": "VERIFIED_2027"}},
    {"uni": "%university of glasgow%", "course": "%computing science%", "set": {"annual_tuition_fee": 34815.0, "fee_academic_year": "2027-28", "verification_status": "VERIFIED_2027"}},
    {"uni": "%university of birmingham%", "course": "%advanced computer science%", "set": {"annual_tuition_fee": 34740.0, "fee_academic_year": "2027-28", "gre_advisory_note": "Verify GBP 34,740-36,000 2027-28 on birmingham.ac.uk", "verification_status": "VERIFIED_2026_REF"}},
    # 2. Colorado State: drop hardcoded 162 -> "75th percentile Quant"
    {"uni": "%colorado state university%", "course": "%computer science%", "set": {"gre_policy": "INTL_REQUIRED", "gre_quant_min": None, "gre_advisory_note": "Intl w/o US transcript: GRE required (75th pct Quant); Fall 2027 closes Jan 15, 2027", "final_deadline": "2027-01-15"}},
    # 3. UMBC Human-Centered Computing: HCI focus, MID selectivity, real tuition & Apr 1 deadline
    {"uni": "%baltimore county%", "course": "%human-centered computing%", "set": {"annual_tuition_fee": 23925.0, "duration_months": 24, "fee_academic_year": "2026-27", "selectivity_band": "MID", "final_deadline": "2027-04-01", "subfield_tags": json.dumps(["hci"]), "gre_advisory_note": "HCI/usability focus (not core AI/ML); GPA >3.0-3.2; intl Fall deadline Apr 1, 2027"}},
    # 4. SETU Waterford Enterprise Software -> devops/enterprise so Applied AI wins for AI/ML
    {"uni": "%south east technological university%", "course": "%enterprise software systems%", "set": {"subfield_tags": json.dumps(["enterprise", "devops"]), "final_deadline": "2027-06-01"}},
    {"uni": "%south east technological university%", "course": "%applied artificial intelligence%", "set": {"subfield_tags": json.dumps(["ai_ml", "core_cs"]), "final_deadline": "2027-06-01"}},
    # 5. Missing full-program durations (Acadia & Guelph) + real per-program rules
    {"uni": "%acadia university%", "course": "%computer science%", "set": {"duration_months": 16, "gre_advisory_note": "16-24 mo course-based MSc CS; verify 3.0 GPA & total fee on offer letter"}},
    {"uni": "%university of guelph%", "course": "%computer%", "set": {"duration_months": 16, "gre_advisory_note": "Evaluates last 2 yrs / final 30 credits (B / 70%+); 16-mo typical"}},
    {"uni": "%dalhousie university%", "course": "%computer%", "set": {"duration_months": 16, "gre_advisory_note": "3.0/4.0 technical GPA + mandatory interview; 16-mo+ MACS"}},
    {"uni": "%university of new brunswick%", "course": "%computer%", "set": {"gre_advisory_note": "Requires IELTS 7.0 overall AND 7.0 Writing (check subscore)"}},
    {"uni": "%niagara falls%", "course": "%applied ai%", "set": {"duration_months": 18, "gre_advisory_note": "18-mo; 3.0/4.33 CGPA; ~CAD 45,000 gross (verify net after awards)"}},
    {"uni": "%british columbia institute of technology%", "course": "%applied computing%", "set": {"duration_months": 24, "priority_deadline": "2027-01-31", "gre_advisory_note": "Last 2 yrs / final 30 credits; Round 1 closes Jan 31, 2027"}},
    {"uni": "%ontario tech university%", "course": "%software%", "set": {"duration_months": 16, "gre_advisory_note": "B (3.0/4.3) overall & last 2 yrs; 16-mo Software Eng focus"}},
    {"uni": "%australian national university%", "course": "%master of computing%", "set": {"gre_advisory_note": "5.0/7.0 GPA scale; indicative 2027 AUD 57,640/yr"}},
    {"uni": "%university of queensland%", "course": "%master of computer science%", "set": {"duration_months": 18, "final_deadline": "2027-05-31", "gre_advisory_note": "5.0/7.0 GPA scale; 1-1.5 yr; S2 closes May 31, 2027"}},
    {"uni": "%worcester polytechnic%", "course": "%artificial intelligence%", "set": {"gre_policy": "OPTIONAL", "gre_advisory_note": "GRE not required; 3.0 GPA guideline"}},
    {"uni": "%drexel university%", "course": "%computer science%", "set": {"gre_advisory_note": "3.0 GPA guideline (GRE recommended if <3.0); semester calendar Aug 2027"}},
    {"uni": "%university of cincinnati%", "course": "%computer science%", "set": {"gre_advisory_note": "Check 3.0 GPA & departmental GRE waiver rules"}},
    {"uni": "%central michigan%", "course": "%computer science%", "set": {"gre_advisory_note": "Check 3.0 GPA & GRE-waiver policy"}},
    {"uni": "%virginia commonwealth%", "course": "%computer science%", "set": {"gre_advisory_note": "Check 3.0 GPA & GRE-waiver policy"}},
]


def main(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    updated = 0
    for rule in PATCHES:
        rows = conn.execute(
            f"""
            SELECT c.id, u.name, c.course_name FROM courses c
            JOIN universities u ON c.university_id = u.id
            WHERE LOWER(u.name) LIKE ? AND LOWER(c.course_name) LIKE ?
            {PG_ONLY_FILTER}
            """,
            (rule["uni"], rule["course"]),
        ).fetchall()
        cols = list(rule["set"].keys())
        vals = list(rule["set"].values())
        assigns = ", ".join(f"{k} = ?" for k in cols)
        for r in rows:
            conn.execute(f"UPDATE courses SET {assigns} WHERE id = ?", vals + [r["id"]])
            updated += 1
            print(f"UPDATED [{r['name'][:36]}] {r['course_name'][:42]} -> {rule['set']}")

    # Sync institution_aliases for Griffith & SETU
    conn.executemany(
        "INSERT OR REPLACE INTO institution_aliases (normalized_alias, canonical_key) VALUES (?, ?)",
        [
            ("griffith college dublin", "griffith college"),
            ("griffith college", "griffith college"),
            ("south east technological university setu carlow", "south east technological university"),
            ("south east technological university setu waterford", "south east technological university"),
            ("south east technological university setu", "south east technological university"),
        ],
    )
    conn.commit()
    conn.close()
    print(f"\nDONE: updated {updated} PG course rows in {db_path}")


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB
    main(p)
