"""Idempotent database integrity cleanup run on app startup (local & Render)."""

from typing import Dict
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.currency_service import CurrencyService


COUNTRY_CURRENCY_MAP: Dict[str, str] = {
    "United Kingdom": "GBP",
    "Ireland": "EUR",
    "Australia": "AUD",
    "Canada": "CAD",
    "United States": "USD",
    "Germany": "EUR",
    "United Arab Emirates": "AED",
}


async def run_startup_catalog_integrity_cleanup(db: AsyncSession) -> Dict[str, int]:
    """
    Cleans known bad catalog rows and closes Country<->Currency mismatches,
    online subdomain URLs, and UK <£15k domestic-fee traps on both local and Render DBs.
    """
    stats = {"closed_currency": 0, "closed_online": 0, "closed_uk_low": 0, "fees_updated": 0}

    # 1. Fix Griffith College country/city/QS rank
    await db.execute(
        text(
            "UPDATE universities SET country = 'Ireland', city = 'Dublin', qs_ranking = NULL "
            "WHERE LOWER(name) LIKE '%griffith college%'"
        )
    )

    # 2. Apply verified 2027/28 tuition updates
    fee_updates = [
        ("%queen mary university of london%", 31450.0, 33150.0, "GBP"),
        ("%university of bath%", 34550.0, 35250.0, "GBP"),
        ("%university of exeter%", 29800.0, 30100.0, "GBP"),
        ("%newcastle university%", 31700.0, 32800.0, "GBP"),
        ("%university of limerick%", 20800.0, 21500.0, "EUR"),
        ("%university of limerick%", 20400.0, 21500.0, "EUR"),
        ("%university of bradford%", 15700.0, 16092.0, "GBP"),
    ]
    for u_pat, old_fee, new_fee, curr in fee_updates:
        new_inr = CurrencyService.convert(new_fee, curr, "INR")
        res = await db.execute(
            text(
                "UPDATE courses SET annual_tuition_fee = :new_fee, annual_tuition_fee_inr = :new_inr "
                "WHERE annual_tuition_fee = :old_fee AND tuition_fee_currency = :curr "
                "AND (confidence_level IS NULL OR confidence_level != 'VERIFIED_PARTNER') "
                "AND university_id IN (SELECT id FROM universities WHERE LOWER(name) LIKE :u_pat)"
            ),
            {"new_fee": new_fee, "new_inr": new_inr, "old_fee": old_fee, "curr": curr, "u_pat": u_pat},
        )
        stats["fees_updated"] += res.rowcount or 0

    # 3. Close Country <-> Currency mismatched courses
    for country, expected_curr in COUNTRY_CURRENCY_MAP.items():
        res = await db.execute(
            text(
                "UPDATE courses SET intake_status = 'CLOSED' "
                "WHERE (intake_status IS NULL OR intake_status != 'CLOSED') "
                "AND tuition_fee_currency != :expected_curr "
                "AND university_id IN (SELECT id FROM universities WHERE country = :country)"
            ),
            {"country": country, "expected_curr": expected_curr},
        )
        stats["closed_currency"] += res.rowcount or 0

    # 4. Close online subdomain / online URL courses
    res_on = await db.execute(
        text(
            "UPDATE courses SET intake_status = 'CLOSED' "
            "WHERE (intake_status IS NULL OR intake_status != 'CLOSED') "
            "AND (LOWER(source_url) LIKE '%://online.%' OR LOWER(source_url) LIKE '%/online/%' OR LOWER(source_url) LIKE '%/distance-learning/%')"
        )
    )
    stats["closed_online"] = res_on.rowcount or 0

    # 5. Close UK < £15,000 domestic/part-time/per-module traps (unless pgcert/certificate/diploma)
    res_uk = await db.execute(
        text(
            "UPDATE courses SET intake_status = 'CLOSED' "
            "WHERE (intake_status IS NULL OR intake_status != 'CLOSED') "
            "AND tuition_fee_currency = 'GBP' AND annual_tuition_fee > 0 AND annual_tuition_fee < 15000 "
            "AND LOWER(course_name) NOT LIKE '%pgcert%' "
            "AND LOWER(course_name) NOT LIKE '%certificate%' "
            "AND LOWER(course_name) NOT LIKE '%diploma%' "
            "AND university_id IN (SELECT id FROM universities WHERE country = 'United Kingdom')"
        )
    )
    stats["closed_uk_low"] = res_uk.rowcount or 0

    await db.commit()
    return stats
