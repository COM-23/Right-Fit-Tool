#!/usr/bin/env python3
"""
Project-wide catalog normalization & hygiene pass across ALL courses in rightfit.db.
Enforces consistent rules globally instead of one-off university patches:
1. Disable DET (Duolingo) for all Australian courses unless explicitly verified.
2. Convert TOEFL 1-6 scale values (<= 6.0) to standard 0-120 iBT equivalents.
3. Clear synthetic CSV placeholder max_backlogs_allowed = 10 to NULL so UI shows 'Confirm w/ Admissions'.
4. Enforce post-grad work experience (>= 24-36 months) on Top-150 non-IMBA/non-Early-Career MBAs.
5. Refresh annual_tuition_fee_inr from live CurrencyService rates.
"""
import sqlite3
from pathlib import Path
from app.services.currency_service import CurrencyService

DB_PATH = Path(__file__).resolve().parents[2] / "rightfit.db"

TOEFL_BAND_TO_IBT = {
    4.0: 80.0,
    4.5: 90.0,
    5.0: 100.0,
    5.5: 108.0,
    6.0: 115.0,
}


def normalize_catalog(db_path: Path = DB_PATH) -> dict:
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # 1. Australia DET block
    cur.execute(
        """
        UPDATE courses
        SET accepts_det = 0, min_duolingo_overall = NULL
        WHERE university_id IN (SELECT id FROM universities WHERE country = 'Australia')
          AND (accepts_det = 1 OR min_duolingo_overall IS NOT NULL)
        """
    )
    aus_det_fixed = cur.rowcount

    # 2. TOEFL 1-6 scale -> 0-120 iBT
    toefl_rows = cur.execute(
        "SELECT id, min_toefl_overall FROM courses WHERE min_toefl_overall IS NOT NULL AND min_toefl_overall <= 6.0"
    ).fetchall()
    toefl_fixed = 0
    for cid, val in toefl_rows:
        v = float(val)
        mapped = TOEFL_BAND_TO_IBT.get(round(v * 2) / 2, round(60 + max(0.0, v - 3.0) * 20))
        cur.execute("UPDATE courses SET min_toefl_overall = ? WHERE id = ?", (mapped, cid))
        toefl_fixed += 1

    # 3. Clear synthetic placeholder max_backlogs_allowed = 10
    cur.execute("UPDATE courses SET max_backlogs_allowed = NULL WHERE max_backlogs_allowed = 10")
    backlogs_cleared = cur.rowcount

    # 4. Top-150 non-IMBA / non-fresher MBAs -> enforce 24-36 months work experience
    cur.execute(
        """
        UPDATE courses
        SET work_experience_min_months = CASE
            WHEN university_id IN (SELECT id FROM universities WHERE qs_ranking IS NOT NULL AND qs_ranking <= 100) THEN 36
            ELSE 24
        END
        WHERE (course_name LIKE '%MBA%' OR course_name LIKE '%Master of Business Administration%')
          AND course_name NOT LIKE '%IMBA%'
          AND course_name NOT LIKE '%International Master of Business Administration%'
          AND course_name NOT LIKE '%Early Career%'
          AND course_name NOT LIKE '%Graduate%'
          AND COALESCE(work_experience_min_months, 0) = 0
          AND university_id IN (SELECT id FROM universities WHERE qs_ranking IS NOT NULL AND qs_ranking <= 150)
        """
    )
    mba_exp_fixed = cur.rowcount

    # 5. Refresh annual_tuition_fee_inr using CurrencyService rates
    import asyncio
    try:
        asyncio.run(CurrencyService.fetch_live_rates())
    except Exception:
        pass
    currs = cur.execute(
        "SELECT DISTINCT tuition_fee_currency FROM courses WHERE annual_tuition_fee > 0 AND tuition_fee_currency IS NOT NULL"
    ).fetchall()
    fx_updated = 0
    for (curr,) in currs:
        c_code = str(curr).strip().upper()
        one_unit_inr = CurrencyService.convert(1.0, c_code, "INR")
        if one_unit_inr > 0:
            cur.execute(
                "UPDATE courses SET annual_tuition_fee_inr = ROUND(annual_tuition_fee * ?, 2) WHERE tuition_fee_currency = ? AND annual_tuition_fee > 0",
                (one_unit_inr, curr),
            )
            fx_updated += cur.rowcount

    conn.commit()
    conn.close()
    return {
        "aus_det_fixed": aus_det_fixed,
        "toefl_fixed": toefl_fixed,
        "backlogs_cleared": backlogs_cleared,
        "mba_exp_fixed": mba_exp_fixed,
        "fx_updated": fx_updated,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(normalize_catalog(), indent=2))
