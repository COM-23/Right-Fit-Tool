"""Deterministic tuition fee normalization and sanity-check quarantine gate."""

from typing import Dict, Any, Optional

# Sanity bounds for ANNUAL international tuition in native currency
MAX_ANNUAL_TUITION: Dict[str, float] = {
    "AUD": 72000.0,
    "GBP": 48000.0,
    "CAD": 75000.0,
    "USD": 75000.0,
    "EUR": 35000.0,
    "NZD": 65000.0,
    "AED": 180000.0,
    "SGD": 75000.0,
}

# Clinical / executive exceptions (Medicine, Dentistry, Veterinary, Executive MBA)
CLINICAL_OR_EXEC_TOKENS = (
    "medicine", "mbbs", "mbchb", "dentistry", "bds", "dental",
    "veterinary", "oral surgery", "agsm", "executive mba",
)

DOMESTIC_FEE_MARKERS = (
    "select a country", "uk students", "home students", "home fee",
    "domestic fee", "uk/home", "home/uk", "uk/eu", "uk tuition",
    "domestic students", "resident tuition", "in-state",
    "uk undergraduate", "uk/ireland", "uk / ireland", "uk and republic of ireland",
    "eu fee", "eu/uk", "eea fee", "home:",
)

PLACEHOLDER_QUOTES = (
    "verified from official page",
    "verified",
    "official page",
    "see website",
)

NON_APP_FEE_MARKERS = (
    "administration fee",
    "registration fee",
    "deposit",
    "learner protection",
    "enrolment fee",
    "per 60 credits",
    "per credit",
    "distance learning",
)


def normalize_and_validate_fee(
    raw_fee_native: float,
    billing_unit: str,
    duration_years: float,
    currency: str,
    course_name: str = "",
    credits_per_year: Optional[float] = None,
    quote_snippet: str = "",
) -> Dict[str, Any]:
    """
    Normalizes per_year / total_program / per_credit / per_semester tuition into
    1-year and full-course totals and quarantines obvious domestic or outlier fees.
    """
    q_low = (quote_snippet or "").lower()
    if q_low and q_low.strip(". ") in PLACEHOLDER_QUOTES:
        return {
            "status": "quarantined",
            "reason": "Placeholder Quote_Evidence rejected (missing verbatim fee text)",
        }
    if q_low and any(m in q_low for m in DOMESTIC_FEE_MARKERS):
        if not any(ok in q_low for ok in ("international", "overseas", "non-eu", "non eu")):
            return {
                "status": "quarantined",
                "reason": "Possible domestic/UK-Home default fee or country selector detected without explicit International label",
            }
    import re
    if q_low and re.search(r"(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)\s*[\d,]{4,}\s*(?:to|–|-|—)\s*(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)?\s*[\d,]{4,}", q_low):
        return {
            "status": "quarantined",
            "reason": "needs_manual_band: Fee range detected (do not flatten to floor)",
        }
    if q_low and ("non-lab" in q_low or "non lab" in q_low) and ("lab-based" in q_low or "laboratory" in q_low or "clinical" in q_low):
        return {
            "status": "quarantined",
            "reason": "needs_manual_band: Lab vs non-lab fee band detected",
        }
    if q_low and re.search(r"\b(year\s*2|with\s+sqe|sqe\s+prep)\b", q_low):
        return {
            "status": "quarantined",
            "reason": "needs_manual_band: Multi-year step-up or SQE variant detected",
        }
    if q_low and re.search(r"\b(2025/26|2026/27)\b", q_low) and not re.search(r"\b2027(?:/28)?\b", q_low):
        return {
            "status": "quarantined",
            "reason": "STALE_YEAR: Quote references 2025/26 or 2026/27 instead of 2027/28",
        }
    raw = float(raw_fee_native or 0.0)
    unit = (billing_unit or "per_year").strip().lower()
    duration = max(0.25, float(duration_years or 1.0))
    curr = (currency or "USD").strip().upper()

    if raw <= 0:
        return {"status": "tbd", "yr1_tuition_native": 0.0, "total_tuition_native": 0.0}

    if unit == "per_year":
        annual_fee = raw
        total_fee = raw * duration
    elif unit == "per_semester":
        annual_fee = raw * 2.0
        total_fee = annual_fee * duration
    elif unit == "total_program":
        total_fee = raw
        annual_fee = raw / duration
    elif unit == "per_credit":
        credits = float(credits_per_year or 0.0)
        if credits <= 0:
            return {"status": "quarantined", "reason": "Missing credits_per_year for per_credit billing_unit"}
        annual_fee = raw * credits
        total_fee = annual_fee * duration
    else:
        return {"status": "quarantined", "reason": f"Unknown billing_unit: {unit}"}

    cname_low = (course_name or "").lower()
    if curr == "GBP" and annual_fee < 15000.0:
        if not any(ex in cname_low for ex in ("online", "distance", "pgcert", "pgdip", "certificate", "diploma")):
            return {
                "status": "quarantined",
                "reason": f"GBP {annual_fee:,.0f} is below £15,000 UK international floor (likely Home/Domestic rate)",
            }

    cap = MAX_ANNUAL_TUITION.get(curr, 90000.0)
    if any(tok in cname_low for tok in CLINICAL_OR_EXEC_TOKENS):
        cap = cap * 1.45

    if annual_fee > cap:
        return {
            "status": "quarantined",
            "reason": f"Annual fee {curr} {annual_fee:,.0f} exceeds sanity cap ({curr} {cap:,.0f})",
        }

    return {
        "status": "verified",
        "yr1_tuition_native": round(annual_fee, 2),
        "total_tuition_native": round(total_fee, 2),
    }


MAX_ANNUAL_ACCOMMODATION: Dict[str, float] = {
    "GBP": 28000.0,
    "USD": 36000.0,
    "EUR": 24000.0,
    "AUD": 42000.0,
    "CAD": 36000.0,
    "NZD": 34000.0,
    "AED": 120000.0,
    "SGD": 36000.0,
}

MIN_ANNUAL_ACCOMMODATION: Dict[str, float] = {
    "GBP": 3600.0,
    "USD": 5000.0,
    "EUR": 3200.0,
    "AUD": 6000.0,
    "CAD": 5000.0,
    "NZD": 5000.0,
    "AED": 12000.0,
    "SGD": 4800.0,
}


def normalize_and_validate_accommodation(
    raw_amount: float,
    billing_unit: str,
    currency: str,
    quote_snippet: str = "",
) -> Dict[str, Any]:
    """
    Normalizes per_week (*44), per_month (*12), per_semester (*2), or per_year
    university accommodation rent into an annual figure and blocks deposits/outliers.
    """
    q_low = (quote_snippet or "").lower()
    if any(tok in q_low for tok in ("booking fee", "retainer", "application fee")) and "rent" not in q_low and "week" not in q_low:
        return {"status": "quarantined", "reason": "Booking/application fee detected instead of accommodation rent"}

    raw = float(raw_amount or 0.0)
    unit = (billing_unit or "per_year").strip().lower()
    curr = (currency or "GBP").strip().upper()
    if raw <= 0:
        return {"status": "quarantined", "reason": "Zero or negative accommodation rent"}

    if unit in ("per_week", "weekly", "pw"):
        annual = raw * 44.0
    elif unit in ("per_month", "monthly", "pm"):
        annual = raw * 12.0
    elif unit in ("per_semester", "semester", "term"):
        annual = raw * 2.0
    elif unit in ("per_year", "annual", "yearly", "pa"):
        annual = raw
    else:
        return {"status": "quarantined", "reason": f"Unknown accommodation billing_unit: {unit}"}

    min_cap = MIN_ANNUAL_ACCOMMODATION.get(curr, 3200.0)
    max_cap = MAX_ANNUAL_ACCOMMODATION.get(curr, 40000.0)
    if annual < min_cap:
        return {"status": "quarantined", "reason": f"Annualized accommodation {curr} {annual:,.0f} below floor ({min_cap:,.0f}) — likely deposit or unscaled weekly rate"}
    if annual > max_cap:
        return {"status": "quarantined", "reason": f"Annualized accommodation {curr} {annual:,.0f} exceeds cap ({max_cap:,.0f})"}

    return {"status": "verified", "annual_accommodation_local": round(annual, 2), "currency": curr}


def normalize_deadline(raw: Optional[str], intake_year: int = 2027) -> Optional[str]:
    """Normalizes '31 st January', '30 June', '1 June' -> 'YYYY-MM-DD', rejecting date ranges."""
    import re
    if not raw or not str(raw).strip():
        return None
    s = re.sub(r"\b(\d{1,2})\s*(?:st|nd|rd|th)\b", r"\1", str(raw).strip(), flags=re.I)
    if re.search(r"\d{4}\s*[-–]\s*\d{1,2}\s+[A-Za-z]+", s):
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        if s in ("2027-09-01", "2027-01-01", "2026-09-01") or s < "2027-01-15":
            return None
        return s
    months = {
        "jan": "01", "feb": "02", "mar": "03", "apr": "04",
        "may": "05", "jun": "06", "jul": "07", "aug": "08",
        "sep": "09", "oct": "10", "nov": "11", "dec": "12",
    }
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3,9})(?:\s+(\d{4}))?", s)
    if m:
        mon = months.get(m.group(2)[:3].lower())
        yr = int(m.group(3)) if m.group(3) else intake_year
        if mon:
            iso = f"{yr}-{mon}-{int(m.group(1)):02d}"
            if iso in ("2027-09-01", "2027-01-01", "2026-09-01") or iso < "2027-01-15":
                return None
            return iso
    return None


def validate_application_fee(
    amount: Optional[float],
    quote_snippet: str = "",
    compact_source: str = "",
) -> Dict[str, Any]:
    """
    Verifies extracted application_fee_amount appears verbatim in the quote/source
    and rejects non-application charges (admin/registration/deposit/learner protection).
    """
    if amount is None or not isinstance(amount, (int, float)) or amount < 0:
        return {"status": "skip", "reason": "Missing or negative application fee"}

    amt = float(amount)
    if amt == 0.0:
        return {"status": "verified", "amount": 0.0}
    if amt > 250.0:
        return {"status": "quarantined", "reason": f"Application fee {amt:,.0f} exceeds max cap (250) — likely tuition/credit band"}

    q_low = (quote_snippet or "").lower()
    if any(tok in q_low for tok in NON_APP_FEE_MARKERS) and "application fee" not in q_low:
        return {"status": "quarantined", "reason": "Non-application fee (admin/registration/deposit) detected"}

    digits = str(int(round(amt)))
    fmt_digits = f"{int(round(amt)):,}"
    haystack = f"{quote_snippet or ''} {compact_source or ''}"
    if digits not in haystack and fmt_digits not in haystack:
        return {"status": "quarantined", "reason": f"Unverified application fee ({digits} missing from source)"}

    return {"status": "verified", "amount": amt}
