"""Deterministic tuition fee normalization and sanity-check quarantine gate."""

import re
from datetime import date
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

APP_FEE_CAPS: Dict[str, float] = {
    "GBP": 220.0,
    "EUR": 250.0,
    "AUD": 200.0,
    "CAD": 250.0,
    "USD": 325.0,
}


def _quarantine(reason: str) -> Dict[str, Any]:
    return {"status": "quarantined", "reason": reason}


def _has_2027_28(text: str) -> bool:
    return bool(re.search(r"\b2027\s*[-/]\s*28\b", text, flags=re.I))


def _international_fee_is_explicit(
    quote: str, raw_fee: float, currency: str
) -> bool:
    """Require the fee amount and an international marker in the same clause."""
    intl = ("international", "overseas", "non-eu", "non eu", "non-european")
    clauses = re.split(r"[;\n.!?]+", quote)
    amount_tokens = {str(int(round(raw_fee))), f"{int(round(raw_fee)):,}"}
    currency_tokens = {
        "GBP": ("£", "gbp"), "USD": ("$", "usd"), "EUR": ("€", "eur"),
        "AUD": ("a$", "aud"), "CAD": ("c$", "cad"), "NZD": ("n$", "nzd"),
        "AED": ("aed",), "SGD": ("s$", "sgd"),
    }.get(currency, (currency.lower(),))
    for clause in clauses:
        low = clause.lower()
        has_amount = any(re.search(rf"(?<!\d){re.escape(t)}(?!\d)", clause) for t in amount_tokens)
        has_currency = any(token in low for token in currency_tokens)
        has_intl = any(token in low for token in intl)
        if has_amount and has_currency and has_intl:
            return True
    return False


def normalize_and_validate_fee(
    raw_fee_native: float,
    billing_unit: str,
    duration_years: float,
    currency: str,
    course_name: str = "",
    credits_per_year: Optional[float] = None,
    quote_snippet: str = "",
    delivery_mode: str = "",
    non_visa: bool = False,
) -> Dict[str, Any]:
    """
    Normalize tuition to annual and full-course amounts. Ambiguous fee evidence
    and implausible values are quarantined for manual review.
    """
    q_low = (quote_snippet or "").lower()
    if q_low and q_low.strip(". ") in PLACEHOLDER_QUOTES:
        return _quarantine("Placeholder Quote_Evidence rejected (missing verbatim fee text)")

    if any(m in q_low for m in DOMESTIC_FEE_MARKERS):
        try:
            raw_for_check = float(raw_fee_native or 0.0)
        except (TypeError, ValueError):
            raw_for_check = 0.0
        curr_for_check = (currency or "USD").strip().upper()
        if not _international_fee_is_explicit(q_low, raw_for_check, curr_for_check):
            return _quarantine(
                "Possible domestic/UK-Home fee or mixed Home/International quote; "
                "international label is not tied to the extracted fee"
            )

    if q_low and re.search(
        r"(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)\s*[\d,]{4,}\s*(?:to|–|-|—)\s*(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)?\s*[\d,]{4,}",
        q_low,
    ):
        return _quarantine("needs_manual_band: Fee range detected (do not flatten to floor)")
    if q_low and ("non-lab" in q_low or "non lab" in q_low) and (
        "lab-based" in q_low or "laboratory" in q_low or "clinical" in q_low
    ):
        return _quarantine("needs_manual_band: Lab vs non-lab fee band detected")
    if q_low and re.search(r"\b(year\s*2|with\s+sqe|sqe\s+prep)\b", q_low):
        return _quarantine("needs_manual_band: Multi-year step-up or SQE variant detected")

    has_stale_year = bool(re.search(r"\b(?:2025|2026)\s*[-/]\s*(?:26|27)\b", q_low))
    if has_stale_year and not _has_2027_28(q_low):
        return _quarantine("STALE_YEAR: Missing explicit 2027/28 (or 2027-28) fee evidence")

    try:
        raw = float(raw_fee_native or 0.0)
        unit = (billing_unit or "per_year").strip().lower()
        curr = (currency or "USD").strip().upper()
        duration_value = float(duration_years) if duration_years is not None else 0.0
    except (TypeError, ValueError, AttributeError):
        return _quarantine("Invalid numeric tuition, duration, or currency input")

    if raw <= 0:
        return {"status": "tbd", "yr1_tuition_native": 0.0, "total_tuition_native": 0.0}

    if unit == "total_program":
        if duration_years is None or duration_value <= 0:
            return _quarantine("Missing duration_years for total_program")
        duration = duration_value
    else:
        duration = duration_value if duration_value > 0 else 1.0

    if unit == "per_year":
        annual_fee, total_fee = raw, raw * duration
    elif unit == "per_semester":
        annual_fee = raw * 2.0
        total_fee = annual_fee * duration
    elif unit == "total_program":
        total_fee = raw
        annual_fee = raw / duration
    elif unit == "per_credit":
        try:
            credits = float(credits_per_year or 0.0)
        except (TypeError, ValueError):
            credits = 0.0
        if credits <= 0:
            return _quarantine("Missing credits_per_year for per_credit billing_unit")
        annual_fee = raw * credits
        total_fee = annual_fee * duration
    else:
        return _quarantine(f"Unknown billing_unit: {unit}")

    cname_low = (course_name or "").lower()
    mode_low = (delivery_mode or "").strip().lower()
    online_or_short_exempt = (
        mode_low == "online"
        or "online" in mode_low
        or "distance" in mode_low
        or non_visa
        or any(ex in cname_low for ex in ("online", "distance", "pgcert", "pgdip", "certificate", "diploma"))
    )
    if curr == "GBP" and annual_fee < 15000.0 and not online_or_short_exempt:
        return _quarantine(
            f"GBP {annual_fee:,.0f} is below £15,000 UK international floor; "
            "on-campus or visa-status exemption not established"
        )

    cap = MAX_ANNUAL_TUITION.get(curr, 90000.0)
    if any(tok in cname_low for tok in CLINICAL_OR_EXEC_TOKENS):
        cap *= 1.45
    if annual_fee > cap:
        return _quarantine(
            f"Annual fee {curr} {annual_fee:,.0f} exceeds sanity cap ({curr} {cap:,.0f})"
        )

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
    """Normalize common day-month and US month-day date formats to YYYY-MM-DD."""
    if raw is None or not str(raw).strip():
        return None
    s = re.sub(r"\b(\d{1,2})\s*(?:st|nd|rd|th)\b", r"\1", str(raw).strip(), flags=re.I)
    if re.search(r"\d{4}\s*[-–]\s*\d{1,2}\s+[A-Za-z]+", s):
        return None

    candidates = [
        (r"^(\d{4})-(\d{1,2})-(\d{1,2})$", "ymd"),
        (r"^(\d{1,2})\s+([A-Za-z]{3,9})(?:\s+(\d{4}))?$", "dmy"),
        (r"^([A-Za-z]{3,9})\s+(\d{1,2}),?\s+(\d{4})$", "mdy"),
    ]
    months = {name: f"{i:02d}" for i, name in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1
    )}
    try:
        m = re.match(candidates[0][0], s, flags=re.I)
        if m:
            yr, mon, day = map(int, m.groups())
        else:
            m = re.match(candidates[1][0], s, flags=re.I)
            if m:
                day = int(m.group(1))
                mon = int(months[m.group(2)[:3].lower()])
                yr = int(m.group(3) or intake_year)
            else:
                m = re.match(candidates[2][0], s, flags=re.I)
                if not m:
                    return None
                mon = int(months[m.group(1)[:3].lower()])
                day, yr = int(m.group(2)), int(m.group(3))
        parsed = date(yr, mon, day)
        iso = parsed.isoformat()
    except (ValueError, KeyError):
        return None

    if iso in ("2027-09-01", "2027-01-01", "2026-09-01") or iso < "2027-01-15":
        return None
    return iso


def _parse_fee_amount(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = re.sub(r"(?i)\b(?:gbp|usd|eur|aud|cad|nzd|aed|sgd)\b", "", value)
        cleaned = cleaned.replace(",", "").replace(" ", "")
        cleaned = re.sub(r"^[£$€]", "", cleaned)
        if not re.fullmatch(r"\d+(?:\.\d{1,2})?", cleaned):
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def validate_application_fee(
    amount: Optional[float],
    quote_snippet: str = "",
    compact_source: str = "",
    currency: str = "GBP",
) -> Dict[str, Any]:
    """
    Validate an application fee against source text, reject non-application
    charges, parse numeric strings, and apply currency-specific sanity caps.
    """
    amt = _parse_fee_amount(amount)
    if amt is None or amt < 0:
        return {"status": "skip", "reason": "Missing, invalid, or negative application fee"}

    q_low = (quote_snippet or "").lower()
    haystack = f"{quote_snippet or ''} {compact_source or ''}"
    hay_low = haystack.lower()

    if any(tok in q_low for tok in NON_APP_FEE_MARKERS) and "application fee" not in q_low:
        return _quarantine("Non-application fee (admin/registration/deposit) detected")

    if amt == 0.0:
        positive_fee_claim = re.search(
            r"application fee[^.;\n]{0,50}(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)?\s*\d[\d,]*(?:\.\d{1,2})?",
            hay_low,
        )
        if positive_fee_claim:
            return _quarantine("Extracted application fee is zero but source states a non-zero application fee")
        if re.search(r"(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)\s*0(?:\.00)?\b", hay_low) or any(
            phrase in hay_low for phrase in ("no application fee", "application is free", "free to apply")
        ):
            return {"status": "verified", "amount": 0.0}
        return {"status": "quarantined", "reason": "Zero application fee lacks explicit source confirmation"}

    curr = (currency or "GBP").strip().upper()
    cap = APP_FEE_CAPS.get(curr, 325.0)
    if amt > cap:
        return _quarantine(
            f"Application fee {curr} {amt:,.2f} exceeds currency cap ({cap:,.2f})"
        )

    whole = int(round(amt))
    numeric_forms = {str(whole), f"{whole:,}"}
    if not any(re.search(rf"(?<!\d){re.escape(form)}(?!\d)", haystack) for form in numeric_forms):
        return _quarantine(f"Unverified application fee ({whole} missing from source)")

    if "application fee" not in hay_low and "application fees" not in hay_low:
        return _quarantine("Source does not explicitly identify this charge as an application fee")

    return {"status": "verified", "amount": amt}
