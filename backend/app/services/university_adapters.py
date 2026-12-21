"""Deterministic per-university HTML adapters for tricky fee pages."""

import re
from typing import Dict, Any, Optional


def _strip_html(raw_html: str) -> str:
    txt = re.sub(r"<(script|style|noscript|svg|nav|header|footer|aside)[^>]*>.*?</\1>", " ", raw_html or "", flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = txt.replace("&nbsp;", " ").replace("&amp;", "&").replace("&ast;", "*").replace("&#163;", "£").replace("&pound;", "£").replace("&#8364;", "€").replace("&euro;", "€")
    return " ".join(txt.split())


def parse_ucd_html(raw_html: str) -> Optional[Dict[str, Any]]:
    """Strictly extracts Non-EU fee from UCD pages and ignores EU fee."""
    txt = _strip_html(raw_html)
    m = re.search(r"non[-\s]?eu\s+fee\s+per\s+year\s*[-:]\s*(?:€|EUR)?\s*([\d,]{4,})", txt, re.I)
    if not m:
        return None
    fee = float(m.group(1).replace(",", ""))
    return {
        "annual_tuition_fee": fee,
        "spring_tuition_fee": None,
        "tuition_fee_currency": "EUR",
        "billing_unit": "per_year",
        "quote_snippet": f"nonEU fee per year - EUR {int(fee):,}",
    }


def parse_qmul_html(raw_html: str) -> Optional[Dict[str, Any]]:
    """Extracts September 2027 Overseas fee from QMUL pages, skipping SQE / part-time / Year 2."""
    txt = _strip_html(raw_html)
    blocks = re.split(r"Starting\s+in\s+", txt, flags=re.I)
    for b in blocks:
        if re.match(r"^(?:September|Fall)\s*202[78]", b, re.I) and not re.search(r"\b(?:part-time|sqe)\b", b, re.I):
            if re.search(r"\byear\s*2\b", b, re.I):
                return None
            m = re.search(r"Overseas:\s*(?:£|GBP)\s*([\d,]{4,})", b, re.I)
            if m:
                fee = float(m.group(1).replace(",", ""))
                return {
                    "annual_tuition_fee": fee,
                    "spring_tuition_fee": None,
                    "tuition_fee_currency": "GBP",
                    "billing_unit": "per_year",
                    "quote_snippet": f"Full-time September 2027 Overseas: GBP {int(fee):,}",
                }
    return None


def parse_birmingham_html(raw_html: str) -> Optional[Dict[str, Any]]:
    """Separates January 2027 (Spring) vs September 2027 (Fall) international fees on Birmingham pages."""
    txt = _strip_html(raw_html)
    m_jan = re.search(r"January\s*2027[^£\d]{0,60}(?:£|GBP)\s*([\d,]{4,})", txt, re.I) or re.search(r"(?:£|GBP)\s*([\d,]{4,})\s*(?:\([^)]*\)\s*)?(?:Full-time\s*)?January\s*2027", txt, re.I)
    m_sep = re.search(r"September\s*2027[^£\d]{0,60}(?:£|GBP)\s*([\d,]{4,})", txt, re.I) or re.search(r"(?:£|GBP)\s*([\d,]{4,})\s*(?:\([^)]*\)\s*)?(?:Full-time\s*)?September\s*2027", txt, re.I)
    m_pgr = re.search(r"International[^£\d]{0,40}(?:£|GBP)\s*([\d,]{4,})\s*\(?\s*full-time", txt, re.I)

    fall_fee = float(m_sep.group(1).replace(",", "")) if m_sep else (float(m_pgr.group(1).replace(",", "")) if m_pgr else None)
    spring_fee = float(m_jan.group(1).replace(",", "")) if m_jan else None
    if not fall_fee and not spring_fee:
        return None
    if fall_fee and fall_fee < 15000:
        return None

    parts = []
    if fall_fee:
        parts.append(f"International Full-time September 2027: GBP {int(fall_fee):,}")
    if spring_fee:
        parts.append(f"International Full-time January 2027: GBP {int(spring_fee):,}")
    return {
        "annual_tuition_fee": fall_fee,
        "spring_tuition_fee": spring_fee,
        "tuition_fee_currency": "GBP",
        "billing_unit": "per_year",
        "quote_snippet": " | ".join(parts),
    }


def parse_leeds_html(raw_html: str) -> Optional[Dict[str, Any]]:
    """Extracts International total/annual fee from University of Leeds course pages."""
    txt = _strip_html(raw_html)
    m = re.search(r"International[^£\d]{0,80}(?:£|GBP)\s*([\d,]{4,})\s*\((?:Total|per\s*year)\)", txt, re.I)
    if not m:
        return None
    fee = float(m.group(1).replace(",", ""))
    if fee < 15000:
        return None
    return {
        "annual_tuition_fee": fee,
        "spring_tuition_fee": None,
        "tuition_fee_currency": "GBP",
        "billing_unit": "per_year",
        "quote_snippet": f"International fee: GBP {int(fee):,}",
    }


def parse_glasgow_html(raw_html: str) -> Optional[Dict[str, Any]]:
    """Extracts International & EU full-time fee from University of Glasgow course pages."""
    txt = _strip_html(raw_html)
    m = re.search(r"(?:International\s*(?:&|and)\s*EU|Overseas)[^£\d]{0,90}(?:£|GBP)\s*([\d,]{4,})", txt, re.I)
    if not m:
        return None
    fee = float(m.group(1).replace(",", ""))
    if fee < 15000:
        return None
    return {
        "annual_tuition_fee": fee,
        "spring_tuition_fee": None,
        "tuition_fee_currency": "GBP",
        "billing_unit": "per_year",
        "quote_snippet": f"International full-time fee: GBP {int(fee):,}",
    }


def parse_exeter_html(raw_html: str) -> Optional[Dict[str, Any]]:
    """Picks the latest academic year (2027/28 over 2026/27 over 2025/26) on Exeter pages."""
    txt = _strip_html(raw_html)
    blocks = re.findall(
        r"(20\d{2}/\d{2}).{0,160}?International\s*:\s*(?:£|GBP\s*)([\d,]{4,})",
        txt,
        flags=re.I | re.S,
    )
    if not blocks:
        return None
    latest_year, latest_fee = sorted(blocks, key=lambda x: x[0], reverse=True)[0]
    fee = float(latest_fee.replace(",", ""))
    if fee < 15000:
        return None
    dl_m = re.search(r"(?:Application\s+deadline|Closing\s+date)[^0-9A-Za-z]{0,25}(\d{1,2}\s*(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}(?:\s+202[678])?)", txt, re.I)
    return {
        "annual_tuition_fee": fee,
        "spring_tuition_fee": None,
        "tuition_fee_currency": "GBP",
        "billing_unit": "per_year",
        "application_deadline_fall": dl_m.group(1) if dl_m else None,
        "quote_snippet": f"Tuition Fees per year {latest_year} International: GBP {int(fee):,} full-time",
    }


def _extract_intake_fee_from_chunks(raw_html: str, target_months: tuple) -> Optional[tuple]:
    """Splits stripped text by intake-month headings and extracts the Overseas/International fee from the target month's block."""
    txt = _strip_html(raw_html)
    parts = re.split(r"(?=\b(?:January|February|March|April|September|October)\s+2027\b)", txt, flags=re.I)
    for part in parts:
        m_head = re.match(r"^(January|February|March|April|September|October)\s+2027\b", part.strip(), re.I)
        if not m_head or m_head.group(1).lower() not in target_months:
            continue
        m_fee = re.search(r"(?:Overseas|International)[^£\d]{0,80}(?:£|GBP)\s*([\d,]{4,})", part[:350], re.I)
        if m_fee:
            fee = float(m_fee.group(1).replace(",", ""))
            if fee >= 15000:
                return m_head.group(0), fee, txt
    return None


def parse_surrey_html(raw_html: str) -> Optional[Dict[str, Any]]:
    """Targets September/October 2027 overseas fee on Surrey pages, skipping Feb/Apr 2027 (2026/27) first-tab rates."""
    hit = _extract_intake_fee_from_chunks(raw_html, ("september", "october"))
    if not hit:
        return None
    intake_label, fee, txt = hit
    # Skip 23 January 2027 ("not requiring a visa"); prefer July 2027 international deadline
    dl_m = re.search(r"(?:visa\s+required|international\s+applicants)[^0-9]{0,50}(\d{1,2}\s+July\s+2027)", txt, re.I)
    return {
        "annual_tuition_fee": fee,
        "spring_tuition_fee": None,
        "tuition_fee_currency": "GBP",
        "billing_unit": "per_year",
        "application_deadline_fall": dl_m.group(1) if dl_m else None,
        "quote_snippet": f"{intake_label} Overseas fee: GBP {int(fee):,}",
    }


def parse_hw_html(raw_html: str) -> Optional[Dict[str, Any]]:
    """Targets September 2027 overseas fee on Heriot-Watt pages, skipping Jan 2027 first-tab rates."""
    hit = _extract_intake_fee_from_chunks(raw_html, ("september",))
    if not hit:
        return None
    intake_label, fee, _ = hit
    return {
        "annual_tuition_fee": fee,
        "spring_tuition_fee": None,
        "tuition_fee_currency": "GBP",
        "billing_unit": "per_year",
        "quote_snippet": f"{intake_label} Overseas fee: GBP {int(fee):,}",
    }


def parse_kcl_html(raw_html: str) -> Optional[Dict[str, Any]]:
    """Extracts 2027/28 full-time International tuition from King's College London pages, skipping Home/part-time fees."""
    txt = _strip_html(raw_html)
    m = re.search(
        r"International\s+Tuition\s+Fees\s*(202[78]/\d{2})?.{0,120}?Full[\s-]+time\s+tuition\s+fees?\s*:\s*(?:£|GBP\s*)([\d,]{4,})",
        txt,
        flags=re.I | re.S,
    )
    if not m:
        m = re.search(
            r"Overseas.{0,120}?Full[\s-]+time\s+tuition\s+fees?\s*:\s*(?:£|GBP\s*)([\d,]{4,})",
            txt,
            flags=re.I | re.S,
        )
        yr_lbl = "2027/28" if "2027/28" in txt else ""
    else:
        yr_lbl = m.group(1) or ""
    if not m:
        return None
    fee_str = m.group(2) if m.lastindex and m.lastindex >= 2 else m.group(1)
    fee = float(fee_str.replace(",", ""))
    if fee < 15000:
        return None
    yr_part = f" {yr_lbl}" if yr_lbl else ""
    return {
        "annual_tuition_fee": fee,
        "spring_tuition_fee": None,
        "tuition_fee_currency": "GBP",
        "billing_unit": "per_year",
        "quote_snippet": f"International Tuition Fees{yr_part} Full time tuition fees: GBP {int(fee):,} for the first year",
    }


MANUAL_PARTNER_ONLY_DOMAINS = ("oncampus.global", "exeterisc.com", "on.abdn.ac.uk", "henley.ac.uk/study/corporate")
BLOCKED_URL_PATTERNS = ("/phd-opportunities/", "/short-courses/", "/cpd/", "/online-courses/", "international-foundation-pathways")


def is_manual_partner_domain(url: str) -> bool:
    u_low = (url or "").lower()
    return any(dom in u_low for dom in MANUAL_PARTNER_ONLY_DOMAINS)


def is_blocked_scrape_url(url: str) -> bool:
    """Blocks pathway tables, PhD vacancy ads, short courses, and CPD pages from tuition sync."""
    u_low = (url or "").lower()
    return is_manual_partner_domain(u_low) or any(pat in u_low for pat in BLOCKED_URL_PATTERNS)


def extract_with_university_adapter(url: str, raw_html: str) -> Optional[Dict[str, Any]]:
    """Routes known complex university domains to deterministic adapters before LLM fallback."""
    u_low = (url or "").lower()
    if "ucd.ie" in u_low:
        return parse_ucd_html(raw_html)
    if "qmul.ac.uk" in u_low:
        return parse_qmul_html(raw_html)
    if "birmingham.ac.uk" in u_low:
        return parse_birmingham_html(raw_html)
    if "leeds.ac.uk" in u_low:
        return parse_leeds_html(raw_html)
    if "gla.ac.uk" in u_low:
        return parse_glasgow_html(raw_html)
    if "exeter.ac.uk" in u_low:
        return parse_exeter_html(raw_html)
    if "surrey.ac.uk" in u_low:
        return parse_surrey_html(raw_html)
    if "hw.ac.uk" in u_low:
        return parse_hw_html(raw_html)
    if "kcl.ac.uk" in u_low:
        return parse_kcl_html(raw_html)
    return None
