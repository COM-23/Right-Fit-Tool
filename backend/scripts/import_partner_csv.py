#!/usr/bin/env python3
"""
Strict Admissions Partner CSV validator and importer for rightfit.db.
Rejects aggregator URLs, invalid Australian DET entries, and out-of-range tuition fees
into quarantine_logs before upserting passing rows as VERIFIED_OFFICIAL.
"""
import argparse
import asyncio
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Tuple

from sqlalchemy import func, select

from app.core.database import AsyncSessionLocal
from app.models.university import Course, QuarantineLog, University
from app.services.currency_service import CurrencyService

BLOCKED_AGGREGATORS = ("shiksha", "idp.com", "edvoy", "yocket", "leverageedu", "collegedunia", "learnoverseas.com")


def validate_partner_row(row: Dict[str, str], row_num: int) -> Tuple[bool, str, str]:
    uni = (row.get("university_name") or "").strip()
    course = (row.get("course_name") or "").strip()
    country = (row.get("country") or "").strip()
    url = (row.get("official_program_url") or "").strip()

    if not uni or not course or not country:
        return False, "ERR_MISSING_REQUIRED", "university_name, country, and course_name are mandatory"
    if not url.startswith("http"):
        return False, "ERR_INVALID_URL", f"Invalid official_program_url: {url}"
    url_l = url.lower()
    for agg in BLOCKED_AGGREGATORS:
        if agg in url_l:
            return False, "ERR_AGGREGATOR_URL", f"Aggregator URL rejected ({agg}): {url}"

    try:
        tuition = float(row.get("annual_tuition_fee") or 0)
    except ValueError:
        return False, "ERR_INVALID_TUITION", "Non-numeric annual_tuition_fee"
    if tuition <= 0 or tuition > 250000:
        return False, "ERR_TUITION_OUT_OF_RANGE", f"annual_tuition_fee {tuition} out of valid bounds (1..250000)"

    accepts_det = str(row.get("accepts_det") or "").strip().lower() in {"true", "1", "yes"}
    det_score = (row.get("min_duolingo_overall") or "").strip()
    if country.lower() == "australia" and (accepts_det or det_score):
        return False, "ERR_AUS_DET_INVALID", "Australian universities cannot have DET enabled/scored without explicit override"

    return True, "", ""


async def import_partner_csv(csv_path: Path) -> Dict[str, Any]:
    imported = 0
    quarantined = 0
    now = datetime.now(timezone.utc)

    with csv_path.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    async with AsyncSessionLocal() as db:
        for idx, row in enumerate(rows, start=2):
            ok, err_code, err_reason = validate_partner_row(row, idx)
            uni_name = (row.get("university_name") or "").strip()
            course_name = (row.get("course_name") or "").strip()
            prog_id = hashlib.sha256(f"{uni_name.lower()}|{course_name.lower()}".encode()).hexdigest()[:24]

            if not ok:
                db.add(
                    QuarantineLog(
                        source_file=csv_path.name,
                        row_number=idx,
                        program_id=prog_id,
                        error_code=err_code,
                        error_reason=err_reason,
                        raw_payload=json.dumps(row),
                    )
                )
                quarantined += 1
                continue

            uni = (
                await db.execute(select(University).where(func.lower(University.name) == uni_name.lower()))
            ).scalars().first()
            if not uni:
                uni = University(
                    name=uni_name,
                    country=row["country"].strip(),
                    city=(row.get("city") or "Main Campus").strip(),
                    qs_ranking=int(row["qs_ranking"]) if (row.get("qs_ranking") or "").strip().isdigit() else None,
                    official_website=row["official_program_url"].strip(),
                    public_or_private="PUBLIC",
                )
                db.add(uni)
                await db.flush()
            elif (row.get("qs_ranking") or "").strip().isdigit():
                uni.qs_ranking = int(row["qs_ranking"])

            curr = (row.get("tuition_fee_currency") or "AUD").strip().upper()[:10]
            tuition = float(row["annual_tuition_fee"])
            tuition_inr = CurrencyService.convert(tuition, curr, "INR")
            app_fee = float(row["application_fee_amount"]) if (row.get("application_fee_amount") or "").strip() else 0.0
            app_curr = (row.get("application_fee_currency") or curr).strip().upper()[:10]
            accepts_det = str(row.get("accepts_det") or "").strip().lower() in {"true", "1", "yes"}
            det_min = int(float(row["min_duolingo_overall"])) if (row.get("min_duolingo_overall") or "").strip() and accepts_det else None
            max_bl = int(float(row["max_backlogs_allowed"])) if (row.get("max_backlogs_allowed") or "").strip() else None
            work_exp = int(float(row["work_experience_min_months"])) if (row.get("work_experience_min_months") or "").strip() else 0
            any_bg = str(row.get("accepts_any_background") or "true").strip().lower() in {"true", "1", "yes"}
            gmat_req = str(row.get("gmat_required") or "false").strip().lower() in {"true", "1", "yes"}

            existing = (
                await db.execute(
                    select(Course).where(
                        Course.university_id == uni.id,
                        func.lower(Course.course_name) == course_name.lower(),
                    )
                )
            ).scalars().first()

            if existing:
                existing.degree_level = (row.get("degree_level") or "POSTGRADUATE").strip().upper()
                existing.specialisation = (row.get("specialisation") or existing.specialisation or "Business & Management").strip()
                existing.duration_months = int(float(row.get("duration_months") or 24))
                existing.tuition_fee_currency = curr
                existing.annual_tuition_fee = tuition
                existing.annual_tuition_fee_inr = tuition_inr
                existing.tuition_tbd = False
                existing.application_fee_amount = app_fee
                existing.application_fee_currency = app_curr
                existing.min_ug_percentage = float(row.get("min_ug_percentage") or 60.0)
                existing.min_ielts_overall = float(row.get("min_ielts_overall") or 6.5)
                existing.min_ielts_subscore = float(row.get("min_ielts_subscore") or 6.0)
                existing.min_pte_overall = float(row.get("min_pte_overall") or 59.5)
                existing.min_toefl_overall = float(row.get("min_toefl_overall") or 79.0)
                existing.accepts_det = accepts_det
                existing.min_duolingo_overall = det_min
                existing.max_backlogs_allowed = max_bl
                existing.work_experience_min_months = work_exp
                existing.accepts_any_background = any_bg
                existing.gmat_required = gmat_req
                existing.application_deadline_fall = (row.get("application_deadline_fall") or "").strip() or None
                existing.source_url = row["official_program_url"].strip()
                existing.confidence_level = "VERIFIED_OFFICIAL"
                existing.last_verified_at = now
                existing.updated_at = now
            else:
                db.add(
                    Course(
                        university_id=uni.id,
                        program_id=prog_id,
                        course_name=course_name,
                        degree_level=(row.get("degree_level") or "POSTGRADUATE").strip().upper(),
                        specialisation=(row.get("specialisation") or "Business & Management").strip(),
                        duration_months=int(float(row.get("duration_months") or 24)),
                        tuition_fee_currency=curr,
                        annual_tuition_fee=tuition,
                        annual_tuition_fee_inr=tuition_inr,
                        tuition_tbd=False,
                        application_fee_amount=app_fee,
                        application_fee_currency=app_curr,
                        min_ug_percentage=float(row.get("min_ug_percentage") or 60.0),
                        min_ielts_overall=float(row.get("min_ielts_overall") or 6.5),
                        min_ielts_subscore=float(row.get("min_ielts_subscore") or 6.0),
                        min_pte_overall=float(row.get("min_pte_overall") or 59.5),
                        min_toefl_overall=float(row.get("min_toefl_overall") or 79.0),
                        accepts_det=accepts_det,
                        min_duolingo_overall=det_min,
                        max_backlogs_allowed=max_bl if max_bl is not None else 5,
                        work_experience_min_months=work_exp,
                        accepts_any_background=any_bg,
                        gmat_required=gmat_req,
                        application_deadline_fall=(row.get("application_deadline_fall") or "").strip() or None,
                        source_url=row["official_program_url"].strip(),
                        confidence_level="VERIFIED_OFFICIAL",
                        last_verified_at=now,
                    )
                )
            imported += 1

        await db.commit()
    return {"imported": imported, "quarantined": quarantined}


if __name__ == "__main__":
    from scripts.normalize_catalog import normalize_catalog
    parser = argparse.ArgumentParser(description="Validate and import official partner CSV into rightfit.db")
    parser.add_argument("--csv", default="backend/data_pipeline/admissions_partner_template.csv")
    args = parser.parse_args()
    res = asyncio.run(import_partner_csv(Path(args.csv)))
    norm = normalize_catalog()
    print(json.dumps({**res, "normalized": norm}, indent=2))
