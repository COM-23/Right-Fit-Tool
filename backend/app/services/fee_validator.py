"""Deterministic tuition fee normalization and sanity-check quarantine gate."""

import math
import re
from datetime import date
from typing import Dict, Any, Optional

# Default ISO currency by country (single source of truth across sync, ingest & accommodation)
COUNTRY_DEFAULT_CURRENCY: Dict[str, str] = {
    "United Kingdom": "GBP",
    "United States": "USD",
    "Australia": "AUD",
    "Canada": "CAD",
    "Ireland": "EUR",
    "Germany": "EUR",
    "France": "EUR",
    "Italy": "EUR",
    "Spain": "EUR",
    "Netherlands": "EUR",
    "Austria": "EUR",
    "Finland": "EUR",
    "Belgium": "EUR",
    "Cyprus": "EUR",
    "Malta": "EUR",
    "Greece": "EUR",
    "Latvia": "EUR",
    "Lithuania": "EUR",
    "Estonia": "EUR",
    "Luxembourg": "EUR",
    "Slovenia": "EUR",
    "Croatia": "EUR",
    "Portugal": "EUR",
    "Monaco": "EUR",
    "United Arab Emirates": "AED",
    "New Zealand": "NZD",
    "Singapore": "SGD",
    "Switzerland": "CHF",
    "Malaysia": "MYR",
    "India": "INR",
    "Sweden": "SEK",
    "Denmark": "DKK",
    "Hungary": "HUF",
    "Turkey": "TRY",
    "Japan": "JPY",
    "South Korea": "KRW",
    "China": "CNY",
    "Poland": "PLN",
    "Thailand": "THB",
    "Romania": "EUR",
    "Czech Republic": "EUR",
}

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
    "CHF": 55000.0,
    "MYR": 90000.0,
    "INR": 2500000.0,
    "SEK": 350000.0,
    "DKK": 220000.0,
    "HUF": 8000000.0,
    "TRY": 1200000.0,
    "JPY": 4500000.0,
    "KRW": 30000000.0,
    "CNY": 220000.0,
    "PLN": 120000.0,
    "THB": 900000.0,
}

# Clinical / executive exceptions (Medicine, Dentistry, Veterinary, Executive MBA)
CLINICAL_OR_EXEC_RE = re.compile(
    r"\b(?:medicine|mbbs|mbchb|dentistry|bds|dental|veterinary|oral surgery|agsm|executive mba)\b",
    re.I,
)
CLINICAL_EXCLUDE_RE = re.compile(r"\b(?:sports medicine|complementary medicine|alternative medicine)\b", re.I)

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
    "AED": 600.0,
    "NZD": 250.0,
    "SGD": 250.0,
    "CHF": 300.0,
    "MYR": 1500.0,
    "INR": 15000.0,
    "SEK": 1500.0,
    "DKK": 1200.0,
    "HUF": 80000.0,
    "TRY": 8000.0,
    "JPY": 50000.0,
    "KRW": 300000.0,
    "CNY": 1500.0,
    "PLN": 600.0,
    "THB": 8000.0,
}

_CLAUSE_SPLIT_RE = re.compile(r"(?<!\d)[;\n!?]+|(?<!\d)(?<!approx)(?<!etc)(?<!e\.g)(?<!i\.e)\.(?!\d)")


def _quarantine(reason: str) -> Dict[str, Any]:
    return {"status": "quarantined", "reason": reason}


def _has_2027_28(text: str) -> bool:
    return bool(re.search(r"\b2027\s*[-–/]\s*(?:20)?28\b", text, flags=re.I))


def _amount_in_text(text: str, amount: float) -> bool:
    """Checks that exact numeric amount appears in text without matching inside larger numbers or wrong decimals."""
    if text is None or amount is None or not math.isfinite(float(amount)):
        return False
    val = float(amount)
    if abs(val - round(val)) < 1e-6:
        whole = int(round(val))
        forms = {str(whole), f"{whole:,}"}
        for form in forms:
            # Match whole integer, optionally followed by .00, not preceded/followed by digits or comma+digits or non-zero decimals
            if re.search(rf"(?<![\d,.]){re.escape(form)}(?:\.00)?(?![\d,]|(?:\.[1-9]\d*))", text):
                return True
        return False
    # Decimal amount (e.g. 25.5 -> 25.5 or 25.50)
    s_trim = f"{val:.2f}".rstrip("0").rstrip(".")
    s_two = f"{val:.2f}"
    for form in {s_trim, s_two, f"{int(val):,}.{s_two.split('.')[1]}"}:
        if re.search(rf"(?<![\d,.]){re.escape(form)}(?!\d)", text):
            return True
    return False


def _international_fee_is_explicit(
    quote: str, raw_fee: float, currency: str
) -> bool:
    """Require the fee amount and an international marker in the same clause."""
    intl = ("international", "overseas", "non-eu", "non eu", "non-european")
    clauses = _CLAUSE_SPLIT_RE.split(quote)
    currency_tokens = {
        "GBP": ("£", "gbp"), "USD": ("$", "usd"), "EUR": ("€", "eur"),
        "AUD": ("a$", "aud", "$"), "CAD": ("c$", "cad", "$"), "NZD": ("n$", "nzd", "$"),
        "AED": ("aed",), "SGD": ("s$", "sgd", "$"),
    }.get(currency, (currency.lower(),))
    for clause in clauses:
        low = clause.lower()
        has_amount = _amount_in_text(clause, raw_fee)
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
    require_year_evidence: bool = False,
) -> Dict[str, Any]:
    """
    Normalize tuition to annual and full-course amounts. Ambiguous fee evidence
    and implausible values are quarantined for manual review.
    """
    q_low = (quote_snippet or "").lower()
    if q_low and q_low.strip(". ") in PLACEHOLDER_QUOTES:
        return _quarantine("Placeholder Quote_Evidence rejected (missing verbatim fee text)")

    # Reject graduate salary / Glassdoor mis-scrapes (e.g. Stirling IB £41,110)
    if q_low and re.search(
        r"\b(?:glassdoor|estimated\s+salary|average\s+salary|graduate\s+salary|starting\s+pay|average\s+pay|\bsalary\b|\bearnings?\b)\b",
        q_low,
    ) and not re.search(r"\btuition\s+fee\b", q_low):
        return _quarantine("SALARY_MIS_SCRAPE: Quote describes graduate salary/Glassdoor data instead of tuition")

    # Reject pages where international fee is explicitly under review / TBC (e.g. Bradford fallback bug)
    if q_low and re.search(
        r"(?:international\s*:\s*)?(?:fees?\s+are\s+)?(?:currently\s+under\s+review|under\s+review\s+and\s+will\s+be\s+confirmed|to\s+be\s+confirmed\s+for\s+2027)",
        q_low,
    ):
        return _quarantine("UNDER_REVIEW_TBC: Quote states 2027/28 fee is under review / TBC — do not fall back to prior-year rate")

    try:
        raw = float(raw_fee_native) if raw_fee_native is not None else 0.0
    except (TypeError, ValueError):
        return _quarantine("Invalid numeric tuition input")
    if not math.isfinite(raw):
        return _quarantine("Non-finite tuition amount (NaN/Inf)")

    curr = (currency or "").strip().upper()
    if not curr or curr not in MAX_ANNUAL_TUITION:
        return _quarantine(f"Unsupported or blank currency: {curr or 'NONE'}")

    if any(m in q_low for m in DOMESTIC_FEE_MARKERS):
        if not _international_fee_is_explicit(quote_snippet or "", raw, curr):
            return _quarantine(
                "Possible domestic/UK-Home fee or mixed Home/International quote; "
                "international label is not tied to the extracted fee"
            )

    if q_low and re.search(
        r"(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad|nzd)\s*[\d,]{4,}\s*(?:to|–|-|—)\s*(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad|nzd)?\s*[\d,]{4,}",
        q_low,
    ):
        return _quarantine("needs_manual_band: Fee range detected (do not flatten to floor)")
    if q_low and ("non-lab" in q_low or "non lab" in q_low) and (
        "lab-based" in q_low or "laboratory" in q_low or "clinical" in q_low
    ):
        return _quarantine("needs_manual_band: Lab vs non-lab fee band detected")
    if q_low and re.search(r"\b(?:with\s+sqe|sqe\s+prep)\b", q_low):
        return _quarantine("needs_manual_band: SQE variant detected")
    if q_low and re.search(r"\byear\s*2\b[^.;\n]{0,40}(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)\s*[\d,]{4,}", q_low):
        return _quarantine("needs_manual_band: Multi-year step-up fee detected")

    has_stale_year = bool(re.search(r"\b(?:2025|2026)\s*[-–/]\s*(?:20)?(?:26|27)\b", q_low))
    if has_stale_year and not _has_2027_28(q_low):
        return _quarantine("STALE_YEAR: Missing explicit 2027/28 (or 2027-28) fee evidence")
    if require_year_evidence and not _has_2027_28(q_low):
        return _quarantine("STALE_YEAR: Missing explicit 2027/28 fee evidence")

    # Catch side-by-side dual-year tables where the parser grabbed the 2026/27 column instead of 2027/28 (e.g. Oxford Brookes)
    if q_low and has_stale_year and _has_2027_28(q_low):
        m_dual = re.search(
            r"international\s+full[- ]?time\s*(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)\s*([\d,]+(?:\.\d+)?)\s+(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)\s*([\d,]+(?:\.\d+)?)",
            q_low,
        )
        if m_dual:
            try:
                f_first = float(m_dual.group(1).replace(",", ""))
                f_second = float(m_dual.group(2).replace(",", ""))
                if abs(raw - f_first) < 1.0 and f_first < f_second:
                    return _quarantine(
                        f"STALE_YEAR: Dual-year table detected — extracted {curr} {f_first:,.0f} (likely 2026/27) instead of {curr} {f_second:,.0f} (2027/28)"
                    )
            except ValueError:
                pass

    if raw <= 0:
        return {"status": "tbd", "yr1_tuition_native": 0.0, "total_tuition_native": 0.0}

    try:
        duration_value = float(duration_years) if duration_years is not None else 0.0
    except (TypeError, ValueError):
        return _quarantine("Invalid duration_years")
    if not math.isfinite(duration_value) or duration_value <= 0:
        return _quarantine("Missing or invalid duration_years (must be > 0)")
    duration = duration_value

    unit = (billing_unit or "per_year").strip().lower().replace(" ", "_")
    if unit in ("per_year", "annual", "yearly", "pa"):
        if q_low and duration > 1.05 and re.search(
            r"\b(?:for\s+the\s+full\s+course|full\s+course\s+fee|total\s+tuition\s+fee|total\s+program(?:me)?\s+fee)\b",
            q_low,
        ):
            return _quarantine("FULL_COURSE_AS_ANNUAL: Quote states full/total course fee for a multi-year program under per_year billing_unit")
        annual_fee, total_fee = raw, raw * duration
    elif unit in ("per_semester", "semester"):
        annual_fee = raw * 2.0
        total_fee = annual_fee * duration
    elif unit == "total_program":
        total_fee = raw
        annual_fee = raw / duration
    elif unit in ("per_term", "term"):
        return _quarantine("Ambiguous per_term billing_unit (varies 2 vs 3 terms/year)")
    elif unit == "per_credit":
        try:
            credits = float(credits_per_year or 0.0)
        except (TypeError, ValueError):
            credits = 0.0
        if credits <= 0 or not math.isfinite(credits):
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
    if CLINICAL_OR_EXEC_RE.search(cname_low) and not CLINICAL_EXCLUDE_RE.search(cname_low):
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
    "CHF": 30000.0,
    "MYR": 60000.0,
    "INR": 600000.0,
    "SEK": 180000.0,
    "DKK": 150000.0,
    "HUF": 6000000.0,
    "TRY": 600000.0,
    "JPY": 3000000.0,
    "KRW": 24000000.0,
    "CNY": 150000.0,
    "PLN": 60000.0,
    "THB": 480000.0,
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
    "CHF": 6000.0,
    "MYR": 6000.0,
    "INR": 60000.0,
    "SEK": 36000.0,
    "DKK": 30000.0,
    "HUF": 1200000.0,
    "TRY": 80000.0,
    "JPY": 400000.0,
    "KRW": 3600000.0,
    "CNY": 18000.0,
    "PLN": 12000.0,
    "THB": 72000.0,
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
    if any(tok in q_low for tok in ("booking fee", "retainer", "application fee")) and not re.search(r"\b(?:rent|week|weekly)\b", q_low):
        return _quarantine("Booking/application fee detected instead of accommodation rent")

    try:
        raw = float(raw_amount)
    except (TypeError, ValueError):
        return _quarantine("Invalid numeric accommodation rent")
    if not math.isfinite(raw) or raw <= 0:
        return _quarantine("Zero, negative, or non-finite accommodation rent")

    curr = (currency or "").strip().upper()
    if not curr or curr not in MAX_ANNUAL_ACCOMMODATION:
        return _quarantine(f"Unsupported or blank accommodation currency: {curr or 'NONE'}")

    unit = (billing_unit or "per_year").strip().lower().replace(" ", "_")
    if unit in ("per_week", "weekly", "pw"):
        annual = raw * 44.0
    elif unit in ("per_month", "monthly", "pm"):
        annual = raw * 12.0
    elif unit in ("per_semester", "semester"):
        annual = raw * 2.0
    elif unit in ("per_term", "term"):
        return _quarantine("Ambiguous accommodation billing_unit: term")
    elif unit in ("per_year", "annual", "yearly", "pa"):
        annual = raw
    else:
        return _quarantine(f"Unknown accommodation billing_unit: {unit}")

    min_cap = MIN_ANNUAL_ACCOMMODATION.get(curr, 3200.0)
    max_cap = MAX_ANNUAL_ACCOMMODATION.get(curr, 40000.0)
    if annual < min_cap:
        return _quarantine(f"Annualized accommodation {curr} {annual:,.0f} below floor ({min_cap:,.0f}) — likely deposit or unscaled weekly rate")
    if annual > max_cap:
        return _quarantine(f"Annualized accommodation {curr} {annual:,.0f} exceeds cap ({max_cap:,.0f})")

    return {"status": "verified", "annual_accommodation_local": round(annual, 2), "currency": curr}


def normalize_deadline(
    raw: Optional[str], intake_year: int = 2027, infer_year: bool = True
) -> Optional[str]:
    """Normalize ISO, slash, day-month, and month-day date formats to YYYY-MM-DD."""
    if raw is None or not str(raw).strip():
        return None
    s = re.sub(r"\b(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*,?\s+", "", str(raw).strip(), flags=re.I)
    s = re.sub(r"\b(\d{1,2})\s*(?:st|nd|rd|th)\b", r"\1", s, flags=re.I).strip()
    if re.search(r"\d{4}\s*[-–]\s*\d{1,2}\s+[A-Za-z]+", s):
        return None

    months = {
        "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
        "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
        "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
        "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
    }
    yr = mon = day = None

    m_ymd = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$", s)
    if m_ymd:
        yr, mon, day = map(int, m_ymd.groups())
    else:
        m_slash = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", s)
        if m_slash:
            a, b, yr = map(int, m_slash.groups())
            if a > 12 and 1 <= b <= 12:
                day, mon = a, b
            elif b > 12 and 1 <= a <= 12:
                mon, day = a, b
            else:
                return None  # ambiguous d/m vs m/d
        else:
            m_dmy = re.match(r"^(\d{1,2})\s+([A-Za-z]{3,9})(?:\s+(\d{4}))?$", s)
            if m_dmy:
                day = int(m_dmy.group(1))
                mon_key = m_dmy.group(2).lower()
                if mon_key not in months:
                    return None
                mon = months[mon_key]
                if m_dmy.group(3):
                    yr = int(m_dmy.group(3))
                elif infer_year:
                    yr = intake_year - 1 if mon >= 9 else intake_year
                else:
                    return None
            else:
                m_mdy = re.match(r"^([A-Za-z]{3,9})\s+(\d{1,2})(?:,?\s+(\d{4}))?$", s)
                if not m_mdy:
                    return None
                mon_key = m_mdy.group(1).lower()
                if mon_key not in months:
                    return None
                mon = months[mon_key]
                day = int(m_mdy.group(2))
                if m_mdy.group(3):
                    yr = int(m_mdy.group(3))
                elif infer_year:
                    yr = intake_year - 1 if mon >= 9 else intake_year
                else:
                    return None

    try:
        iso = date(yr, mon, day).isoformat()
    except (ValueError, TypeError):
        return None

    if iso in ("2027-09-01", "2027-01-01", "2026-09-01") or iso < "2026-09-01" or iso > "2028-06-30":
        return None
    return iso


def _parse_fee_amount(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        fval = float(value)
        return fval if math.isfinite(fval) else None
    if isinstance(value, str):
        cleaned = re.sub(r"(?i)\b(?:gbp|usd|eur|aud|cad|nzd|aed|sgd)\b", "", value)
        cleaned = cleaned.replace(",", "").replace(" ", "")
        cleaned = re.sub(r"^[£$€]", "", cleaned)
        if not re.fullmatch(r"\d+(?:\.\d{1,2})?", cleaned):
            return None
        try:
            fval = float(cleaned)
            return fval if math.isfinite(fval) else None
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

    curr = (currency or "").strip().upper()
    if curr not in APP_FEE_CAPS:
        return _quarantine(f"Unsupported application fee currency: {curr or 'NONE'}")

    q_low = (quote_snippet or "").lower()
    haystack = f"{quote_snippet or ''} {compact_source or ''}"
    hay_low = haystack.lower()

    if any(tok in q_low for tok in NON_APP_FEE_MARKERS) and "application fee" not in q_low:
        return _quarantine("Non-application fee (admin/registration/deposit) detected")

    if amt == 0.0:
        positive_fee_claim = re.search(
            r"application fee[^.;\n]{0,50}(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)\s*(?:[1-9]\d*|0\.\d*[1-9]\d*)",
            hay_low,
        )
        if positive_fee_claim:
            return _quarantine("Extracted application fee is zero but source states a non-zero application fee")
        for clause in _CLAUSE_SPLIT_RE.split(haystack):
            cl_low = clause.lower()
            if ("application fee" in cl_low or "free to apply" in cl_low or "application is free" in cl_low) and (
                re.search(r"(?:£|gbp|\$|usd|€|eur|a\$|aud|c\$|cad)\s*0(?:\.00)?(?![\d.])", cl_low)
                or any(phrase in cl_low for phrase in ("no application fee", "application is free", "free to apply"))
            ):
                return {"status": "verified", "amount": 0.0}
        return _quarantine("Zero application fee lacks explicit source confirmation")

    cap = APP_FEE_CAPS[curr]
    if amt > cap:
        return _quarantine(
            f"Application fee {curr} {amt:,.2f} exceeds currency cap ({cap:,.2f})"
        )

    # Require amount and "application fee(s)" to appear in the same clause
    for clause in _CLAUSE_SPLIT_RE.split(haystack):
        cl_low = clause.lower()
        if ("application fee" in cl_low or "application fees" in cl_low) and _amount_in_text(clause, amt):
            return {"status": "verified", "amount": amt}

    return _quarantine("Unverified application fee (amount and 'application fee' not in same clause)")
