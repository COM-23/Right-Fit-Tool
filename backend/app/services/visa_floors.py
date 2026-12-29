"""
Versioned Country Visa Financial Floors & Milestone Templates (As of Dec 2026).

Single source of truth shared by EligibilityEngine, AccommodationService,
SQLite startup seeding (country_visa_floors table), and roadmap generation.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List

COUNTRY_VISA_FLOORS: Dict[str, Dict[str, Any]] = {
    "United Kingdom": {
        "country": "United Kingdom",
        "currency": "GBP",
        "annual_living_floor_outer": 10827.0,   # £1,203/mo x 9 mo (eff. Nov 30, 2026)
        "annual_living_floor_metro": 14130.0,   # £1,570/mo x 9 mo London (eff. Nov 30, 2026)
        "monthly_living_outer": 1203.0,
        "monthly_living_metro": 1570.0,
        "upfront_tuition_min_local": 0.0,
        "travel_buffer_local": 0.0,
        "visa_fee_local": 524.0,
        "effective_date": "2026-11-30",
        "mandate_summary": (
            "UKVI Mandate (eff. Nov 30, 2026): £1,570/mo London (£14,130 for 9 mo) · "
            "£1,203/mo outside London (£10,827 for 9 mo). 28 consecutive days seasoning ending <=31 days pre-application."
        ),
        "psw_summary": "Graduate visa drops to 18 mo for applications from Jan 1, 2027 (PhD stays 3 yr).",
        "milestones": [
            "Secure CAS from university after clearing deposit & academic conditions",
            "Complete 28-day consecutive bank-statement seasoning ending <=31 days before visa filing",
            "Complete UKVI-approved TB test and pay Immigration Health Surcharge (IHS)",
            "Note: Graduate visa duration is 18 months for applications from Jan 1, 2027 (PhD remains 3 years)",
        ],
    },
    "Australia": {
        "country": "Australia",
        "currency": "AUD",
        "annual_living_floor_outer": 29710.0,
        "annual_living_floor_metro": 29710.0,
        "monthly_living_outer": 2475.83,
        "monthly_living_metro": 2475.83,
        "upfront_tuition_min_local": 0.0,
        "travel_buffer_local": 2000.0,          # From India
        "visa_fee_local": 2500.0,               # Subclass 500 eff. Jul 1, 2026
        "effective_date": "2026-07-01",
        "mandate_summary": (
            "DHA Subclass 500: AUD 29,710/yr living + 12 mo tuition + AUD 2,000 travel (from India). "
            "Visa charge AUD 2,500 (eff. Jul 1, 2026)."
        ),
        "psw_summary": "2 to 4-Year Temporary Graduate Visa (Subclass 485).",
        "milestones": [
            "Align application & CoE timeline to Semester 2 (July/Aug) or Semester 1 (Feb)",
            "Prepare AUD 29,710/yr living + 12 mo tuition + AUD 2,000 India travel proof",
            "Budget AUD 2,500 Subclass 500 visa application charge (eff. Jul 1, 2026)",
            "Complete OSHC health cover and Genuine Student (GS) statement before filing",
        ],
    },
    "Canada": {
        "country": "Canada",
        "currency": "CAD",
        "annual_living_floor_outer": 23448.0,   # Excl. tuition & transport, excl. Quebec (eff. Sep 1, 2026)
        "annual_living_floor_metro": 23448.0,
        "monthly_living_outer": 1954.0,
        "monthly_living_metro": 1954.0,
        "upfront_tuition_min_local": 0.0,
        "travel_buffer_local": 2000.0,
        "visa_fee_local": 150.0,
        "effective_date": "2026-09-01",
        "mandate_summary": (
            "IRCC Proof of Funds (eff. Sep 1, 2026): CAD 23,448/yr (excl. tuition & transport, excl. Quebec). "
            "Master's/doctoral students at public DLIs are exempt from PAL/TAL in 2026 and 2027."
        ),
        "psw_summary": "Up to 3-Year Post-Graduation Work Permit (PGWP).",
        "milestones": [
            "Confirm public DLI status — Master's/doctoral students at public DLIs are exempt from PAL/TAL in 2026–2027",
            "Arrange CAD 23,448/yr GIC/funds (eff. Sep 1, 2026) plus first-year tuition receipt",
            "Complete upfront medical exam (IME) and biometrics appointment",
            "File IRCC study permit with SOP tying course to career outcome",
        ],
    },
    "Germany": {
        "country": "Germany",
        "currency": "EUR",
        "annual_living_floor_outer": 11904.0,   # €992/mo Sperrkonto continuing into 2027
        "annual_living_floor_metro": 11904.0,
        "monthly_living_outer": 992.0,
        "monthly_living_metro": 992.0,
        "upfront_tuition_min_local": 0.0,
        "travel_buffer_local": 0.0,
        "visa_fee_local": 75.0,
        "effective_date": "2026-01-01",
        "mandate_summary": (
            "German Sperrkonto (continuing into 2027): €992/mo = €11,904/yr blocked account "
            "(+ provider setup fee ~€50–€159) + APS certificate required."
        ),
        "psw_summary": "18-Month Jobseeker Residence Permit (§20 AufenthG).",
        "milestones": [
            "Obtain APS certificate early (mandatory for Indian applicants; allow 6–10 weeks)",
            "Open Sperrkonto blocked account (€11,904/yr = €992/mo; budget ~€50–€159 setup fee)",
            "Secure health insurance confirmation and Uni-Assist / university admission letter",
            "Book VFS Germany national D-visa appointment",
        ],
    },
    "Ireland": {
        "country": "Ireland",
        "currency": "EUR",
        "annual_living_floor_outer": 10000.0,   # Courses > 8 mo
        "annual_living_floor_metro": 10000.0,
        "monthly_living_outer": 833.33,
        "monthly_living_metro": 833.33,
        "upfront_tuition_min_local": 6000.0,    # >=€6,000 paid upfront prior to visa
        "travel_buffer_local": 0.0,
        "visa_fee_local": 60.0,
        "effective_date": "2026-01-01",
        "mandate_summary": (
            "Irish Immigration Mandate: €10,000/yr living funds (courses >8 mo) + >=€6,000 tuition paid upfront; "
            "6-month bank history required. Verify current TrustEd Ireland / ILEP listing."
        ),
        "psw_summary": "Stamp 1G up to 24 mo (12+12) for Level 9+ graduates.",
        "milestones": [
            "Confirm institution holds active TrustEd Ireland / ILEP authorization before paying deposit",
            "Pay minimum €6,000 tuition upfront and collect official fee receipt",
            "Prepare 6-month continuous bank statement history demonstrating €10,000 living funds",
            "Submit AVATS online visa application and VFS Ireland biometrics",
        ],
    },
    "United States": {
        "country": "United States",
        "currency": "USD",
        "annual_living_floor_outer": 17000.0,
        "annual_living_floor_metro": 22000.0,
        "monthly_living_outer": 1416.67,
        "monthly_living_metro": 1833.33,
        "upfront_tuition_min_local": 0.0,
        "travel_buffer_local": 0.0,
        "visa_fee_local": 535.0,                # SEVIS I-901 + DS-160 MRV estimate
        "effective_date": "2026-01-01",
        "mandate_summary": "US I-20 Mandated Living Funds: ~$17,000–$22,000/academic year (per university I-20).",
        "psw_summary": "3-Year STEM OPT Extension (F-1 Post-Graduation).",
        "milestones": [
            "Track university priority vs final admission deadlines (funding/assistantships close early)",
            "Submit financial affidavits / loan sanction letter to trigger Form I-20",
            "Pay SEVIS I-901 fee, complete DS-160, and book F-1 biometric + visa interview slots",
            "Verify STEM CIP code eligibility for 3-year OPT extension",
        ],
    },
}


def get_visa_floor_annual_local(country: str, city: str = "") -> float:
    spec = COUNTRY_VISA_FLOORS.get((country or "").strip())
    if not spec:
        return 0.0
    city_l = (city or "").lower()
    if country == "United Kingdom":
        return float(spec["annual_living_floor_metro"] if "london" in city_l else spec["annual_living_floor_outer"])
    if country == "United States":
        metro_us = ("new york", "san francisco", "boston", "los angeles", "seattle", "chicago", "washington", "san jose", "miami", "berkeley")
        return float(spec["annual_living_floor_metro"] if any(m in city_l for m in metro_us) else spec["annual_living_floor_outer"])
    return float(spec["annual_living_floor_outer"])


def get_country_milestones(country: str) -> List[str]:
    spec = COUNTRY_VISA_FLOORS.get((country or "").strip())
    return list(spec["milestones"]) if spec else []


def seed_country_visa_floors_sync(sync_conn) -> None:
    """Idempotently creates and seeds the country_visa_floors SQLite table."""
    from sqlalchemy import text

    sync_conn.execute(text("""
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
    """))
    import json
    for spec in COUNTRY_VISA_FLOORS.values():
        sync_conn.execute(
            text("""
                INSERT INTO country_visa_floors (
                    country, currency, annual_living_floor_outer, annual_living_floor_metro,
                    monthly_living_outer, monthly_living_metro, upfront_tuition_min_local,
                    travel_buffer_local, visa_fee_local, effective_date, mandate_summary,
                    psw_summary, milestones_json
                ) VALUES (
                    :country, :currency, :outer, :metro,
                    :m_outer, :m_metro, :upfront,
                    :travel, :visa_fee, :eff_date, :summary,
                    :psw, :milestones
                )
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
            """),
            {
                "country": spec["country"],
                "currency": spec["currency"],
                "outer": spec["annual_living_floor_outer"],
                "metro": spec["annual_living_floor_metro"],
                "m_outer": spec["monthly_living_outer"],
                "m_metro": spec["monthly_living_metro"],
                "upfront": spec["upfront_tuition_min_local"],
                "travel": spec["travel_buffer_local"],
                "visa_fee": spec["visa_fee_local"],
                "eff_date": spec["effective_date"],
                "summary": spec["mandate_summary"],
                "psw": spec["psw_summary"],
                "milestones": json.dumps(spec["milestones"]),
            },
        )


def parse_intake_start_date(season: str = "FALL", year: int = 2027) -> date:
    s = (season or "FALL").upper().strip()
    y = int(year or 2027)
    if s in {"SPRING", "WINTER", "JAN", "JANUARY", "FEB", "FEBRUARY"}:
        return date(y, 1, 15)
    if s in {"SUMMER", "MAY", "JULY", "JUL", "AUG"}:
        return date(y, 7, 1)
    return date(y, 9, 1)
