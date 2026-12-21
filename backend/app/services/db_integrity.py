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
    Cleans known bad catalog rows, strips borrowed QS rankings from pathway /
    extension / offshore-branch records, backfills verified QS 2026 rankings
    for major parent universities missing qs_ranking, downgrades bulk-import
    VERIFIED_OFFICIAL rows to CATALOG_IMPORTED, and closes Country<->Currency
    mismatches, online subdomain URLs, and UK <£15k domestic-fee traps.
    """
    stats = {
        "closed_currency": 0,
        "closed_online": 0,
        "closed_uk_low": 0,
        "fees_updated": 0,
        "qs_nulled_pathway": 0,
        "qs_backfilled": 0,
        "confidence_honest": 0,
    }

    # 1. Fix Griffith College country/city/QS rank
    await db.execute(
        text(
            "UPDATE universities SET country = 'Ireland', city = 'Dublin', qs_ranking = NULL "
            "WHERE LOWER(name) LIKE '%griffith college%'"
        )
    )

    # 1b. Strip borrowed parent QS rankings from pathway / extension / provider / IBC / offshore branch rows
    qs_strip_res = await db.execute(
        text(
            "UPDATE universities SET qs_ranking = NULL "
            "WHERE qs_ranking IS NOT NULL AND ("
            "  LOWER(name) LIKE '%online%' "
            "  OR LOWER(name) LIKE '%distance%' "
            "  OR LOWER(name) LIKE '%macromedia%' "
            "  OR LOWER(name) LIKE '%ho chi minh city university of economics and finance%' "
            "  OR LOWER(name) LIKE '%extension%' "
            "  OR LOWER(name) LIKE '%shorelight%' "
            "  OR LOWER(name) LIKE '%kaplan%' "
            "  OR LOWER(name) LIKE '%(into)%' "
            "  OR LOWER(name) LIKE '%into %' "
            "  OR LOWER(name) LIKE '%navitas%' "
            "  OR LOWER(name) LIKE '%study group%' "
            "  OR LOWER(name) LIKE '%oncampus%' "
            "  OR LOWER(name) LIKE '%oxford international%' "
            "  OR LOWER(name) LIKE '%oieg%' "
            "  OR LOWER(name) LIKE '%international college%' "
            "  OR LOWER(name) LIKE '%international study centre%' "
            "  OR LOWER(name) LIKE '%international study center%' "
            "  OR LOWER(name) LIKE '%english language centre%' "
            "  OR LOWER(name) LIKE '%unsw college%' "
            "  OR LOWER(name) LIKE '%uts college%' "
            "  OR LOWER(name) LIKE '%monash college%' "
            "  OR LOWER(name) LIKE '%eynesbury college%' "
            "  OR LOWER(name) LIKE '%uwa college%' "
            "  OR LOWER(name) LIKE '%(ibc)%' "
            "  OR LOWER(name) LIKE '%bengaluru campus%' "
            "  OR LOWER(name) LIKE '%mumbai campus%' "
            "  OR LOWER(name) LIKE '%delhi campus%' "
            "  OR LOWER(name) LIKE '%gift city campus%' "
            "  OR LOWER(name) LIKE '%chennai campus%' "
            "  OR LOWER(name) LIKE '%okanagan campus%' "
            "  OR LOWER(name) LIKE '%ningbo%' "
            "  OR LOWER(name) LIKE '%leipzig%' "
            "  OR (LOWER(name) LIKE '%dubai%' AND (LOWER(name) LIKE '%birmingham%' OR LOWER(name) LIKE '%curtin%' OR LOWER(name) LIKE '%heriot%' OR LOWER(name) LIKE '%middlesex%' OR LOWER(name) LIKE '%murdoch%' OR LOWER(name) LIKE '%wollongong%' OR LOWER(name) LIKE '%de montfort%' OR LOWER(name) LIKE '%royal roads%' OR LOWER(name) LIKE '%aston%')) "
            "  OR (LOWER(name) LIKE '%singapore%' AND (LOWER(name) LIKE '%munich%' OR LOWER(name) LIKE '%james cook%' OR LOWER(name) LIKE '%curtin%' OR LOWER(name) LIKE '%newcastle%')) "
            "  OR (LOWER(name) LIKE '%malaysia%' AND (LOWER(name) LIKE '%southampton%' OR LOWER(name) LIKE '%nottingham%' OR LOWER(name) LIKE '%monash%' OR LOWER(name) LIKE '%heriot%' OR LOWER(name) LIKE '%swinburne%' OR LOWER(name) LIKE '%curtin%')) "
            "  OR (LOWER(name) LIKE '%ras al khaimah%' AND LOWER(name) LIKE '%royal roads%')"
            ")"
        )
    )
    stats["qs_nulled_pathway"] = qs_strip_res.rowcount or 0

    # 1c. Backfill verified QS World University Rankings 2026 for sovereign parent unis missing qs_ranking
    verified_qs_2026 = [
        ("university college london (ucl)", "United Kingdom", 9),
        ("university of melbourne", "Australia", 19),
        ("the university of sydney", "Australia", 25),
        ("king's college london", "United Kingdom", 31),
        ("australian national university", "Australia", 32),
        ("university of edinburgh", "United Kingdom", 34),
        ("university of manchester", "United Kingdom", 35),
        ("monash university", "Australia", 36),
        ("university of queensland", "Australia", 42),
        ("university of warwick", "United Kingdom", 74),
        ("warwick business school", "United Kingdom", 74),
        ("trinity college dublin - the university of dublin", "Ireland", 75),
        ("the university of western australia", "Australia", 77),
        ("university of st andrews", "United Kingdom", 113),
        ("queen's university belfast", "United Kingdom", 199),
        ("university of galway", "Ireland", 275),
    ]
    for u_name_low, u_country, qs_val in verified_qs_2026:
        res_qs = await db.execute(
            text(
                "UPDATE universities SET qs_ranking = :qs_val "
                "WHERE qs_ranking IS NULL AND LOWER(TRIM(name)) = :u_name_low AND country = :u_country"
            ),
            {"qs_val": qs_val, "u_name_low": u_name_low, "u_country": u_country},
        )
        stats["qs_backfilled"] += res_qs.rowcount or 0

    # 1d. Honest confidence_level: downgrade bulk Dec 11 import blanket VERIFIED_OFFICIAL rows
    res_conf = await db.execute(
        text(
            "UPDATE courses SET confidence_level = 'CATALOG_IMPORTED' "
            "WHERE confidence_level = 'VERIFIED_OFFICIAL' "
            "AND (last_verified_at IS NULL OR CAST(last_verified_at AS TEXT) LIKE '2026-12-11%')"
        )
    )
    stats["confidence_honest"] = res_conf.rowcount or 0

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

    # 4. Close online subdomain / online URL / online-university / non-degree courses & bogus country rows
    res_on = await db.execute(
        text(
            "UPDATE courses SET intake_status = 'CLOSED' "
            "WHERE (intake_status IS NULL OR intake_status != 'CLOSED') "
            "AND ("
            "  LOWER(source_url) LIKE '%://online.%' "
            "  OR LOWER(source_url) LIKE '%/online/%' "
            "  OR LOWER(source_url) LIKE '%/distance-learning/%' "
            "  OR LOWER(course_name) LIKE '%(online)%' "
            "  OR LOWER(course_name) LIKE '%global access%' "
            "  OR LOWER(course_name) LIKE '%summer school%' "
            "  OR LOWER(course_name) LIKE '%exchange program%' "
            "  OR university_id IN ("
            "    SELECT id FROM universities "
            "    WHERE LOWER(name) LIKE '%online%' "
            "       OR LOWER(name) LIKE '%distance%' "
            "       OR LOWER(country) LIKE '%search and selection%'"
            "  )"
            ")"
        )
    )
    stats["closed_online"] = res_on.rowcount or 0

    # 4b. Normalize stray degree_level enum strings
    await db.execute(text("UPDATE courses SET degree_level = 'PG' WHERE UPPER(degree_level) = 'POSTGRADUATE'"))
    await db.execute(text("UPDATE courses SET degree_level = 'UG' WHERE UPPER(degree_level) = 'UNDERGRADUATE'"))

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
