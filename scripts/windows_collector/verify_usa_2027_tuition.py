#!/usr/bin/env python3
"""
Audit-Safe 2027-28 / 2026-27 U.S. University Tuition & Application Fee Verifier.

Pure Python 3 stdlib (+ optional certifi on macOS Homebrew Python).
Reads:
  - scripts/windows_collector/data_usa/usa_universities_complete.csv
  - scripts/windows_collector/data_usa/usa_courses_complete.csv
Writes (never overwrites inputs):
  - scripts/windows_collector/data_usa/usa_universities_verified_2027.csv
  - scripts/windows_collector/data_usa/usa_courses_verified_2027.csv
  - scripts/windows_collector/data_usa/usa_needs_manual_review.csv
  - scripts/windows_collector/data_usa/verify_usa_2027_state.json
  - scripts/windows_collector/data_usa/usa_verified_2027_bundle.zip

Hard anti-hallucination guardrails:
  1. Official university domain (.edu / official_website / ed_price_calculator_url) only.
  2. Strict academic year check: 2027-28 or 2026-27 must literally appear in page text.
  3. Verbatim quote check: Ollama quote_snippet must exist inside normalized page text
     and contain the extracted dollar digits (or half when converted_from_semester).
  4. Domestic/resident rejection: blocks in-state / resident-only quotes.
  5. Outlier quarantine: routes <$5k, >$110k, or >1.65x / <0.55x vs ED out-of-state
     (or catalog median) to usa_needs_manual_review.csv.
  6. Scope lock: records UNDERGRADUATE / GRADUATE / GENERAL and only writes verified
     university tuition onto matching-level course rows in usa_courses_verified_2027.csv.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import ssl
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError
from urllib.parse import urljoin, urlparse
from urllib.request import HTTPSHandler, ProxyHandler, Request, build_opener

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data_usa"
UNIS_IN = DATA_DIR / "usa_universities_complete.csv"
COURSES_IN = DATA_DIR / "usa_courses_complete.csv"
UNIS_OUT = DATA_DIR / "usa_universities_verified_2027.csv"
COURSES_OUT = DATA_DIR / "usa_courses_verified_2027.csv"
REVIEW_OUT = DATA_DIR / "usa_needs_manual_review.csv"
STATE_FILE = DATA_DIR / "verify_usa_2027_state.json"
LOG_FILE = DATA_DIR / "verify_usa_2027.log"
ZIP_OUT = DATA_DIR / "usa_verified_2027_bundle.zip"

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
_BAD_DOMAINS = ("learnoverseas.com", "oncampus.global", "exeterisc.com")

COMMON_TUITION_PATHS = (
    "/tuition",
    "/tuition-and-fees",
    "/admissions/tuition-and-fees",
    "/cost-of-attendance",
    "/financial-aid/cost-of-attendance",
    "/financial-aid/tuition-and-fees",
    "/student-accounts/tuition-and-fees",
    "/bursar/tuition",
    "/international/tuition",
    "/undergraduate/tuition",
    "/graduate/tuition",
)

_YEAR_27_RX = re.compile(r"\b(?:2027\s*[-–/]\s*(?:20)?28|27\s*[-–/]\s*28)\b")
_YEAR_26_RX = re.compile(r"\b(?:2026\s*[-–/]\s*(?:20)?27|26\s*[-–/]\s*27)\b")
_INTL_RX = re.compile(r"\b(international|non-?resident|out-?of-?state|overseas)\b", re.I)
_DOMESTIC_RX = re.compile(
    r"\b(in-?state|domestic\s+students?|local\s+students?|(?<!non-)resident\s+(?:tuition|students?|rates?|fees?))\b",
    re.I,
)
_DOLLAR_RX = re.compile(r"\$\s*(\d{1,3}(?:,\d{3})+|\d{4,6})(?:\.\d{1,2})?")
_SEMESTER_RX = re.compile(r"\b(per\s+semester|each\s+semester|/\s*sem(?:ester)?|fall\s+semester|spring\s+semester)\b", re.I)
_CREDIT_RX = re.compile(r"\b(per\s+credit|per\s+unit|/\s*credit|credit\s+hour)\b", re.I)
_APP_FEE_RX = re.compile(r"application\s+fee[^$]{0,60}\$\s*(\d{1,3})\b", re.I)

try:
    import certifi  # type: ignore

    _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _SSL_CTX = ssl.create_default_context()

_OLLAMA_LOCK = threading.Lock()
_IO_LOCK = threading.Lock()


def _log(msg: str) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    with _IO_LOCK:
        print(line, flush=True)
        try:
            with LOG_FILE.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception:
            pass


def _root_edu(url: str) -> str:
    u = (url or "").strip().lower()
    if not u:
        return ""
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    host = urlparse(u).netloc.lower().lstrip("www.")
    parts = host.split(".")
    if len(parts) >= 2 and parts[-1] == "edu":
        return ".".join(parts[-2:])
    return host


def _same_institution(url: str, allowed_roots: set[str]) -> bool:
    r = _root_edu(url)
    return bool(r and r in allowed_roots)


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def _clean_html(html: str) -> str:
    txt = re.sub(r"<(script|style|noscript|svg|nav|footer|aside)[\s\S]*?</\1>", " ", html, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = (
        txt.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&#36;", "$")
        .replace("&ndash;", "-")
        .replace("&mdash;", "-")
        .replace("&#8211;", "-")
        .replace("&#8212;", "-")
    )
    return _norm_ws(txt)


def _fetch_html(url: str, timeout: int = 12) -> Tuple[int, str, str]:
    req = Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
        method="GET",
    )
    opener = build_opener(ProxyHandler({}), HTTPSHandler(context=_SSL_CTX))
    try:
        with opener.open(req, timeout=timeout) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "html" not in ctype:
                return resp.status, "", resp.geturl()
            raw = resp.read(2 * 1024 * 1024)
            return resp.status, raw.decode("utf-8", errors="ignore"), resp.geturl()
    except HTTPError as exc:
        return exc.code, "", url
    except Exception:
        return 0, "", url


_PROF_SCHOOL_SUBDOMAIN_RE = re.compile(r"^https?://(?:law|medicine|med|dental|vet|pharmacy|nursing)\.", re.I)
_ONLINE_PATH_RE = re.compile(r"(online-student|online-costs|/online/|/online-programs)", re.I)
_COA_TOTAL_RE = re.compile(r"\bcost\s+of\s+attendance\b[^.]{0,80}\b(?:will\s+be|is|totals?)\s*\$", re.I)


def _is_excluded_tuition_url(url: str) -> bool:
    return bool(_PROF_SCHOOL_SUBDOMAIN_RE.search(url or "") or _ONLINE_PATH_RE.search(url or ""))


def _extract_tuition_links(html: str, base_url: str, allowed_roots: set[str], max_links: int = 8) -> List[str]:
    pairs = re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>([\s\S]{0,180}?)</a>', html, flags=re.I)
    scored: List[Tuple[int, str]] = []
    seen = set()
    for href, label_html in pairs:
        if href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        full = urljoin(base_url, href.strip())
        parsed = urlparse(full)
        if parsed.scheme not in ("http", "https"):
            continue
        if not _same_institution(full, allowed_roots):
            continue
        low_p = parsed.path.lower()
        label = re.sub(r"<[^>]+>", " ", label_html).lower()
        if any(ext in low_p for ext in (".pdf", ".jpg", ".jpeg", ".png", ".zip", ".docx", ".xlsx")):
            continue
        if _is_excluded_tuition_url(full):
            continue
        if re.search(r"(scholarship|refund|parking|meal-?plan|commuter|health-?insurance|housing|dining|payment-?plan|calendar|waiver|login|portal|net-?price|calculator|donate|give)", low_p):
            continue
        if full in seen:
            continue
        seen.add(full)
        score = 0
        if re.search(r"(tuition-and-fees|tuition-fees|tuition_fees|cost-of-attendance|cost_of_attendance)", low_p):
            score += 12
        elif "tuition" in low_p:
            score += 9
        elif "tuition" in label or "cost of attendance" in label:
            score += 8
        if re.search(r"(international|non-?resident|out-?of-?state)", low_p + " " + label):
            score += 6
        if re.search(r"(undergraduate|graduate|bursar|student-accounts|student-finance|admissions|rates|costs?)", low_p + " " + label):
            score += 3
        if score >= 8:
            scored.append((score, full))
    scored.sort(key=lambda x: (-x[0], len(x[1])))
    return [u for _, u in scored[:max_links]]


def _detect_scope(url: str, text: str) -> str:
    low_u = (url or "").lower()
    if any(k in low_u for k in ("/undergraduate", "/undergrad", "/ug-")):
        return "UNDERGRADUATE"
    if any(k in low_u for k in ("/graduate", "/grad-", "/masters")):
        return "GRADUATE"
    head = (text or "")[:1000].lower()
    has_ug = "undergraduate" in head
    has_pg = "graduate" in head
    if has_ug and not has_pg:
        return "UNDERGRADUATE"
    if has_pg and not has_ug:
        return "GRADUATE"
    return "GENERAL"


def _detect_years_in_text(text: str) -> List[str]:
    years = []
    if _YEAR_27_RX.search(text):
        years.append("2027-28")
    if _YEAR_26_RX.search(text):
        years.append("2026-27")
    return years


def _has_plausible_tuition_dollar(text: str) -> bool:
    for m in _DOLLAR_RX.finditer(text):
        try:
            amt = float(m.group(1).replace(",", ""))
        except ValueError:
            continue
        if 3500 <= amt <= 110000:
            return True
    return False


def _extract_app_fee(text: str) -> Optional[float]:
    for m in _APP_FEE_RX.finditer(text):
        try:
            val = float(m.group(1))
        except ValueError:
            continue
        if 0 <= val <= 300:
            return val
    return None


def _page_score(url: str, text: str) -> int:
    score = 0
    years = _detect_years_in_text(text)
    if "2027-28" in years:
        score += 12
    elif "2026-27" in years:
        score += 8
    if _INTL_RX.search(text):
        score += 6
    if "tuition" in url.lower() or "cost-of-attendance" in url.lower():
        score += 5
    if re.search(r"\b(annual|academic\s+year|per\s+year|full[- ]time)\b", text, re.I):
        score += 3
    if _has_plausible_tuition_dollar(text):
        score += 4
    return score


_THIRD_PARTY_CALC_HOSTS = ("collegeboard.org", "ruffalonl.com", "studentnpc.com", "clearcostcalculator.com", "myintuition.org", "scholarships.com")


def _build_seed_urls(row: Dict[str, str]) -> Tuple[List[str], set[str]]:
    seeds: List[str] = []
    allowed_roots: set[str] = set()
    for field in ("official_website", "ed_price_calculator_url", "live_uni_tuition_url"):
        val = (row.get(field) or "").strip()
        if not val:
            continue
        if not val.startswith(("http://", "https://")):
            val = "https://" + val
        if any(bd in val.lower() for bd in _BAD_DOMAINS):
            continue
        if field == "ed_price_calculator_url" and any(tp in val.lower() for tp in _THIRD_PARTY_CALC_HOSTS):
            continue
        rk = _root_edu(val)
        if rk:
            allowed_roots.add(rk)
        if val not in seeds:
            seeds.append(val)

    # Order: 1) prior working tuition URL, 2) Scorecard ed_price_calculator_url (often on studentfinance.*!),
    # 3) homepage official_website (for link discovery), 4) targeted tuition paths & common .edu subdomains.
    ordered: List[str] = []
    for key in ("live_uni_tuition_url", "ed_price_calculator_url", "official_website"):
        v = (row.get(key) or "").strip()
        if not v:
            continue
        if not v.startswith(("http://", "https://")):
            v = "https://" + v
        if any(bd in v.lower() for bd in _BAD_DOMAINS):
            continue
        if key == "ed_price_calculator_url" and any(tp in v.lower() for tp in _THIRD_PARTY_CALC_HOSTS):
            continue
        if _same_institution(v, allowed_roots) and v not in ordered:
            ordered.append(v)

    origins: List[str] = []
    for s in seeds:
        p = urlparse(s)
        if p.scheme in ("http", "https") and p.netloc:
            orig = f"{p.scheme}://{p.netloc}"
            if orig not in origins:
                origins.append(orig)
            rk = _root_edu(s)
            if rk and rk != p.netloc.lower().lstrip("www."):
                www_orig = f"https://www.{rk}"
                if www_orig not in origins:
                    origins.append(www_orig)
            if rk and rk.endswith(".edu"):
                for sub in ("tuition", "finaid", "bursar", "studentfinance", "admissions"):
                    sub_orig = f"https://{sub}.{rk}"
                    if sub_orig not in origins:
                        origins.append(sub_orig)

    for orig in origins[:4]:
        for path in COMMON_TUITION_PATHS[:6]:
            cand = orig + path
            if cand not in ordered:
                ordered.append(cand)
    # Also try bare roots of common .edu subdomains discovered above
    for orig in origins:
        if any(orig.startswith(f"https://{sub}.") for sub in ("tuition", "finaid", "bursar", "studentfinance")):
            if orig not in ordered:
                ordered.append(orig)
    return ordered, allowed_roots


def _collect_candidate_pages(row: Dict[str, str], max_pages: int = 12) -> Tuple[List[Tuple[int, str, str]], set[str]]:
    seeds, allowed_roots = _build_seed_urls(row)
    if not allowed_roots:
        return [], allowed_roots
    visited: set[str] = set()
    queue = list(seeds)
    hits: List[Tuple[int, str, str]] = []

    while queue and len(visited) < max_pages:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)
        status, html, final_url = _fetch_html(url, timeout=10)
        if status != 200 or not html:
            continue
        if not _same_institution(final_url, allowed_roots):
            continue
        if _is_excluded_tuition_url(final_url):
            continue
        clean = _clean_html(html)
        if len(clean) >= 200 and re.search(r"\btuition\b", clean, re.I) and _has_plausible_tuition_dollar(clean):
            sc = _page_score(final_url, clean)
            hits.append((sc, final_url, clean))
            if sc >= 24:
                break
        if len(visited) <= 6:
            # Prepend newly discovered same-institution tuition links so they beat generic guessed paths
            new_links = [
                link for link in _extract_tuition_links(html, final_url, allowed_roots, max_links=6)
                if link not in visited and link not in queue
            ]
            if new_links:
                queue = new_links + queue

    hits.sort(key=lambda x: -x[0])
    return hits[:3], allowed_roots


def _extract_tuition_regex_strict(text: str) -> Optional[Dict[str, Any]]:
    years_on_page = _detect_years_in_text(text)
    if not years_on_page:
        return None
    best: Optional[Tuple[int, Dict[str, Any]]] = None
    for m in _DOLLAR_RX.finditer(text):
        try:
            amt = float(m.group(1).replace(",", ""))
        except ValueError:
            continue
        if not (3500 <= amt <= 110000):
            continue
        start = max(0, m.start() - 160)
        end = min(len(text), m.end() + 140)
        snippet = text[start:end].strip()
        near_before = text[max(0, m.start() - 80):m.start()]
        if not _INTL_RX.search(near_before):
            continue
        # Reject if closest label before number is domestic/in-state/resident
        last_intl = max((mm.start() for mm in _INTL_RX.finditer(near_before)), default=-1)
        last_dom = max((mm.start() for mm in _DOMESTIC_RX.finditer(near_before)), default=-1)
        if last_dom > last_intl:
            continue
        if re.search(r"\b(scholarship|deposit|loan|grant|stipend|health\s+insurance|housing|dining|meal|books|supplies)\b", near_before, re.I):
            continue
        if _COA_TOTAL_RE.search(snippet):
            continue
        if _CREDIT_RX.search(text[max(0, m.start() - 25):m.end() + 25]):
            continue

        year = "2027-28" if _YEAR_27_RX.search(snippet) else ("2026-27" if _YEAR_26_RX.search(snippet) else None)
        if not year:
            continue
        basis = "annual"
        annual_amt = amt
        near_after = text[m.end():m.end() + 25]
        if _SEMESTER_RX.search(near_after):
            basis = "converted_from_semester"
            annual_amt = amt * 2.0
        if not (5000 <= annual_amt <= 110000):
            continue

        score = 10 if year == "2027-28" else 7
        if re.search(r"\b(annual|academic\s+year|per\s+year|two\s+semesters?)\b", snippet, re.I):
            score += 4
        if basis == "annual":
            score += 2
        if re.search(r"\btuition\b", snippet, re.I):
            score += 2
        cand = {
            "academic_year": year,
            "annual_tuition_usd": round(annual_amt, 2),
            "raw_extracted_usd": round(amt, 2),
            "billing_basis": basis,
            "application_fee_usd": _extract_app_fee(text),
            "quote_snippet": snippet[:280],
            "extractor": "REGEX_STRICT",
        }
        if best is None or score > best[0]:
            best = (score, cand)
    return best[1] if best and best[0] >= 9 else None


def _build_ollama_context(text: str) -> str:
    windows: List[str] = []
    for m in re.finditer(r"(2027\s*[-–/]\s*(?:20)?28|2026\s*[-–/]\s*(?:20)?27|non-?resident|out-?of-?state|international\s+tuition|tuition\s+and\s+fees)", text, re.I):
        windows.append(text[max(0, m.start() - 220):min(len(text), m.end() + 340)])
        if sum(len(w) for w in windows) >= 4200:
            break
    return " ... ".join(windows)[:4600] if windows else text[:4600]


def _extract_tuition_ollama(ollama_url: str, model: str, uni_name: str, page_url: str, text: str) -> Tuple[Optional[Dict[str, Any]], str]:
    years_on_page = _detect_years_in_text(text)
    if not years_on_page or not ollama_url:
        return None, "NO_2026_2027_YEAR_ON_PAGE"

    # If the page only carries one of the two academic years, lock the prompt strictly to it
    # so small local models cannot hallucinate "2027-28" on a 2026-27 page.
    forced_year = years_on_page[0] if len(years_on_page) == 1 else None
    year_hint = (
        f'academic_year MUST be "{forced_year}" (only year present on this page).'
        if forced_year
        else f"academic_year MUST be one of {years_on_page} (prefer 2027-28 only if that dollar figure is specifically labeled 2027-28)."
    )
    ctx = _build_ollama_context(text)
    prompt = (
        f"You are a strict higher-education tuition auditor for {uni_name}.\n"
        f"Extract ONLY an explicitly stated INTERNATIONAL / NON-RESIDENT / OUT-OF-STATE tuition figure.\n"
        f"{year_hint}\n"
        "NEVER return in-state/resident tuition, per-credit rates, room/board, deposits, or scholarships.\n"
        'If the quote is per semester, set billing_basis="converted_from_semester" and put the FULL ANNUAL (2x semester) figure in annual_tuition_usd.\n'
        "Copy quote_snippet WORD-FOR-WORD (15-40 words) from Page Text so it can be verified automatically.\n"
        'Return ONLY valid JSON with keys: academic_year, annual_tuition_usd (number|null), '
        'raw_extracted_usd (number|null), billing_basis ("annual"|"converted_from_semester"|"unclear"), '
        'application_fee_usd (number|null), quote_snippet (string).\n\n'
        f"URL: {page_url}\nPage Text:\n{ctx}"
    )
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.0, "num_predict": 420, "num_ctx": 3072},
    }
    req = Request(
        f"{ollama_url.rstrip('/')}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    opener = build_opener(ProxyHandler({}))
    with _OLLAMA_LOCK:
        try:
            with opener.open(req, timeout=60) as resp:
                outer = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            return None, f"OLLAMA_ERR:{exc}"

    raw = str(outer.get("response") or "").strip()
    try:
        parsed = json.loads(raw)
    except Exception:
        m = re.search(r"\{[\s\S]*\}", raw)
        if not m:
            return None, "OLLAMA_BAD_JSON"
        try:
            parsed = json.loads(m.group(0))
        except Exception:
            return None, "OLLAMA_BAD_JSON"

    year = str(parsed.get("academic_year") or "").strip()
    # Normalize "2027-2028" -> "2027-28", "2026-2027" -> "2026-27", "2027/28" -> "2027-28"
    if re.fullmatch(r"(?:20)?27\s*[-–/]\s*(?:20)?28", year):
        year = "2027-28"
    elif re.fullmatch(r"(?:20)?26\s*[-–/]\s*(?:20)?27", year):
        year = "2026-27"
    if forced_year:
        # Page literally only publishes one academic year; clamp strictly to what exists on the page.
        year = forced_year
    if year not in ("2027-28", "2026-27"):
        return None, f"INVALID_YEAR:{year or 'NONE'}"
    if year not in years_on_page:
        return None, f"YEAR_NOT_IN_PAGE:{year}"

    basis = str(parsed.get("billing_basis") or "unclear").strip().lower()
    if basis not in ("annual", "converted_from_semester"):
        return None, f"UNCLEAR_BASIS:{basis}"

    try:
        annual = float(parsed.get("annual_tuition_usd") or 0)
        raw_val = float(parsed.get("raw_extracted_usd") or annual)
    except (TypeError, ValueError):
        return None, "NON_NUMERIC_TUITION"
    if annual <= 0:
        return None, "EMPTY_TUITION"

    import html as _html
    quote = _norm_ws(_html.unescape(str(parsed.get("quote_snippet") or "")))
    norm_page = _norm_ws(_html.unescape(text)).lower()
    norm_q_low = quote.lower()
    # Compare verbatim first, then punctuation/dash-normalized fallback (handles en-dash vs hyphen & stray commas)
    def _loose(s: str) -> str:
        return re.sub(r"[\s–—\-/,:;·•*]+", " ", s).strip()
    if len(quote) < 12 or (norm_q_low not in norm_page and _loose(norm_q_low) not in _loose(norm_page)):
        return None, "QUOTE_NOT_VERBATIM"
    if _CREDIT_RX.search(quote):
        return None, "CREDIT_RATE_REJECTED"
    if _DOMESTIC_RX.search(quote) and not _INTL_RX.search(quote):
        return None
    if _COA_TOTAL_RE.search(quote):
        return None, "DOMESTIC_QUOTE_REJECTED"
    if basis == "converted_from_semester" and not _SEMESTER_RX.search(quote):
        return None, "SEMESTER_CONVERSION_UNVERIFIED"

    # Anti-hallucination: verify raw_val (or annual) digits literally exist inside quote_snippet
    def _num_in_quote(val: float, q: str) -> bool:
        n = int(round(val))
        return str(n) in q or f"{n:,}" in q

    if not (_num_in_quote(raw_val, quote) or _num_in_quote(annual, quote)):
        return None, "DIGITS_NOT_IN_QUOTE"

    # Verify conversion math when converted_from_semester
    if basis == "converted_from_semester" and abs(annual - raw_val * 2.0) > max(50.0, annual * 0.03):
        annual = round(raw_val * 2.0, 2)

    app_fee = _extract_app_fee(text)
    if app_fee is None and isinstance(parsed.get("application_fee_usd"), (int, float)):
        af = float(parsed["application_fee_usd"])
        if 0 <= af <= 300 and _num_in_quote(af, text) and re.search(r"application\s+fee", text, re.I):
            app_fee = af

    return {
        "academic_year": year,
        "annual_tuition_usd": round(annual, 2),
        "raw_extracted_usd": round(raw_val, 2),
        "billing_basis": basis,
        "application_fee_usd": app_fee,
        "quote_snippet": quote[:280],
        "extractor": "OLLAMA_VERIFIED",
    }, "OK"


def _sanity_check(tuition: float, ref_ed: str, ref_cat: str) -> Tuple[bool, str]:
    if not tuition or tuition < 5000 or tuition > 110000:
        return False, f"OUT_OF_BOUNDS(${tuition:,.0f})"
    ref = 0.0
    for cand in (ref_ed, ref_cat):
        try:
            v = float(cand or 0)
        except ValueError:
            v = 0.0
        if v > 0:
            ref = v
            break
    if ref > 0:
        ratio = tuition / ref
        if ratio < 0.55 or ratio > 1.65:
            return False, f"DEVIATES_FROM_REF({ratio:.2f}x vs ${ref:,.0f})"
    return True, "OK"


def _load_state() -> Dict[str, Any]:
    if not STATE_FILE.exists():
        return {"results": {}}
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return {"results": dict(data.get("results") or {})}
    except Exception:
        return {"results": {}}


def _save_state(state: Dict[str, Any]) -> None:
    tmp = STATE_FILE.with_suffix(".json.tmp")
    with _IO_LOCK:
        tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        tmp.replace(STATE_FILE)


def _process_one(row: Dict[str, str], ollama_url: str, model: str, delay: float) -> Dict[str, Any]:
    uni = row["university_name"]
    pages, allowed_roots = _collect_candidate_pages(row)
    if not allowed_roots:
        return {"university_name": uni, "status": "MANUAL_REVIEW", "reason": "NO_OFFICIAL_WEBSITE", "source_url": row.get("official_website", "")}
    if not pages:
        return {"university_name": uni, "status": "MANUAL_REVIEW", "reason": "NO_TUITION_PAGE_FOUND", "source_url": row.get("official_website", "")}

    last_err = "NO_2026_2027_MATCH"
    last_url = pages[0][1]
    for _, url, text in pages:
        last_url = url
        extracted = _extract_tuition_regex_strict(text)
        err = "OK" if extracted else "REGEX_MISS"
        if not extracted and ollama_url:
            extracted, err = _extract_tuition_ollama(ollama_url, model, uni, url, text)
        if not extracted:
            last_err = err
            continue

        tuition = float(extracted["annual_tuition_usd"])
        ok, s_reason = _sanity_check(
            tuition,
            row.get("ed_tuition_out_of_state_usd", ""),
            row.get("catalog_tuition_median_usd", ""),
        )
        scope = _detect_scope(url, text)
        if not ok:
            return {
                "university_name": uni,
                "status": "MANUAL_REVIEW",
                "reason": f"QUARANTINED:{s_reason}",
                "extracted_tuition": tuition,
                "extracted_year": extracted["academic_year"],
                "scope": scope,
                "source_url": url,
                "quote_snippet": extracted["quote_snippet"],
                "extractor": extracted["extractor"],
            }
        if delay > 0:
            time.sleep(delay)
        return {
            "university_name": uni,
            "status": f"VERIFIED_OFFICIAL_{extracted['academic_year'].replace('-', '_')}",
            "academic_year": extracted["academic_year"],
            "annual_tuition_usd": tuition,
            "application_fee_usd": extracted.get("application_fee_usd"),
            "billing_basis": extracted["billing_basis"],
            "scope": scope,
            "source_url": url,
            "quote_snippet": extracted["quote_snippet"],
            "extractor": extracted["extractor"],
        }

    return {
        "university_name": uni,
        "status": "MANUAL_REVIEW",
        "reason": last_err,
        "source_url": last_url,
    }


def _write_outputs(unis: List[Dict[str, str]], courses: List[Dict[str, str]], results: Dict[str, Dict[str, Any]]) -> Tuple[int, int]:
    extra_cols = [
        "verified_academic_year",
        "verified_official_tuition_usd_yr",
        "verified_tuition_scope",
        "verified_application_fee_usd",
        "verified_billing_basis",
        "verified_source_url",
        "verified_quote_snippet",
        "verified_extractor",
        "verification_status",
    ]
    review_rows: List[Dict[str, Any]] = []
    verified_n = 0

    uni_fields = list(unis[0].keys()) + [c for c in extra_cols if c not in unis[0]]
    with UNIS_OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=uni_fields)
        w.writeheader()
        for u in unis:
            r = results.get(u["university_name"]) or {}
            out = dict(u)
            if str(r.get("status") or "").startswith("VERIFIED_OFFICIAL_"):
                verified_n += 1
                out["verified_academic_year"] = r.get("academic_year", "")
                out["verified_official_tuition_usd_yr"] = r.get("annual_tuition_usd", "")
                out["verified_tuition_scope"] = r.get("scope", "GENERAL")
                out["verified_application_fee_usd"] = "" if r.get("application_fee_usd") is None else r.get("application_fee_usd")
                out["verified_billing_basis"] = r.get("billing_basis", "")
                out["verified_source_url"] = r.get("source_url", "")
                out["verified_quote_snippet"] = r.get("quote_snippet", "")
                out["verified_extractor"] = r.get("extractor", "")
                out["verification_status"] = r["status"]
            else:
                out["verified_academic_year"] = ""
                out["verified_official_tuition_usd_yr"] = ""
                out["verified_tuition_scope"] = ""
                out["verified_application_fee_usd"] = ""
                out["verified_billing_basis"] = ""
                out["verified_source_url"] = r.get("source_url", "")
                out["verified_quote_snippet"] = ""
                out["verified_extractor"] = ""
                out["verification_status"] = "NEEDS_MANUAL_REVIEW" if r else "PENDING"
                if r:
                    review_rows.append({
                        "university_name": u["university_name"],
                        "official_website": u.get("official_website", ""),
                        "checked_url": r.get("source_url", ""),
                        "ed_tuition_out_of_state_usd": u.get("ed_tuition_out_of_state_usd", ""),
                        "catalog_tuition_median_usd": u.get("catalog_tuition_median_usd", ""),
                        "extracted_tuition": r.get("extracted_tuition", ""),
                        "extracted_year": r.get("extracted_year", ""),
                        "reason": r.get("reason", ""),
                        "quote_snippet": r.get("quote_snippet", ""),
                    })
            w.writerow(out)

    course_fields = list(courses[0].keys()) + [c for c in extra_cols if c not in courses[0]]
    with COURSES_OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=course_fields)
        w.writeheader()
        for c in courses:
            r = results.get(c["university_name"]) or {}
            out = dict(c)
            lvl = str(c.get("degree_level") or "").upper()
            scope = str(r.get("scope") or "GENERAL").upper()
            scope_ok = (scope == "GENERAL") or (scope == "UNDERGRADUATE" and lvl == "UG") or (scope == "GRADUATE" and lvl == "PG")
            if str(r.get("status") or "").startswith("VERIFIED_OFFICIAL_") and scope_ok:
                out["verified_academic_year"] = r.get("academic_year", "")
                out["verified_official_tuition_usd_yr"] = r.get("annual_tuition_usd", "")
                out["verified_tuition_scope"] = scope
                out["verified_application_fee_usd"] = "" if r.get("application_fee_usd") is None else r.get("application_fee_usd")
                out["verified_billing_basis"] = r.get("billing_basis", "")
                out["verified_source_url"] = r.get("source_url", "")
                out["verified_quote_snippet"] = r.get("quote_snippet", "")
                out["verified_extractor"] = r.get("extractor", "")
                out["verification_status"] = r["status"]
            elif str(r.get("status") or "").startswith("VERIFIED_OFFICIAL_") and not scope_ok:
                out["verified_academic_year"] = r.get("academic_year", "")
                out["verified_official_tuition_usd_yr"] = ""
                out["verified_tuition_scope"] = f"SKIPPED_MISMATCH({scope}_FOR_{lvl})"
                out["verified_application_fee_usd"] = "" if r.get("application_fee_usd") is None else r.get("application_fee_usd")
                out["verified_billing_basis"] = ""
                out["verified_source_url"] = r.get("source_url", "")
                out["verified_quote_snippet"] = ""
                out["verified_extractor"] = r.get("extractor", "")
                out["verification_status"] = "SCOPE_MISMATCH_KEPT_CATALOG"
            else:
                out["verified_academic_year"] = ""
                out["verified_official_tuition_usd_yr"] = ""
                out["verified_tuition_scope"] = ""
                out["verified_application_fee_usd"] = ""
                out["verified_billing_basis"] = ""
                out["verified_source_url"] = ""
                out["verified_quote_snippet"] = ""
                out["verified_extractor"] = ""
                out["verification_status"] = "NEEDS_MANUAL_REVIEW" if r else "PENDING"
            w.writerow(out)

    rev_fields = [
        "university_name", "official_website", "checked_url",
        "ed_tuition_out_of_state_usd", "catalog_tuition_median_usd",
        "extracted_tuition", "extracted_year", "reason", "quote_snippet",
    ]
    with REVIEW_OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rev_fields)
        w.writeheader()
        w.writerows(review_rows)

    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(UNIS_OUT, arcname=UNIS_OUT.name)
        zf.write(COURSES_OUT, arcname=COURSES_OUT.name)
        zf.write(REVIEW_OUT, arcname=REVIEW_OUT.name)

    return verified_n, len(review_rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit-safe USA 2027-28 / 2026-27 tuition & app fee verifier.")
    parser.add_argument("--ollama-url", default=os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434"))
    parser.add_argument("--ollama-model", default=os.environ.get("OLLAMA_MODEL", "qwen2.5:3b"))
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--delay", type=float, default=0.3)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    with UNIS_IN.open(encoding="utf-8") as fh:
        unis = list(csv.DictReader(fh))
    with COURSES_IN.open(encoding="utf-8") as fh:
        courses = list(csv.DictReader(fh))

    state = _load_state()
    results: Dict[str, Dict[str, Any]] = state["results"]
    pending = [u for u in unis if args.force or u["university_name"] not in results]
    if args.limit:
        pending = pending[:args.limit]

    _log(f"Verifier start: total={len(unis)} pending={len(pending)} model={args.ollama_model} workers={args.workers} dry_run={args.dry_run}")
    done_now = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {pool.submit(_process_one, u, args.ollama_url, args.ollama_model, args.delay): u for u in pending}
        for fut in as_completed(futs):
            u = futs[fut]
            name = u["university_name"]
            try:
                res = fut.result()
            except Exception as exc:
                res = {"university_name": name, "status": "MANUAL_REVIEW", "reason": f"WORKER_ERR:{exc}", "source_url": u.get("official_website", "")}
            done_now += 1
            if str(res.get("status") or "").startswith("VERIFIED_OFFICIAL_"):
                _log(
                    f"[{done_now}/{len(pending)}] VERIFIED {res['academic_year']} | {name} | "
                    f"${res['annual_tuition_usd']:,.0f}/yr ({res['scope']}, {res['extractor']}) | {res['source_url']}"
                )
            else:
                _log(f"[{done_now}/{len(pending)}] REVIEW | {name} | {res.get('reason')} | {res.get('source_url', '')}")
            if not args.dry_run:
                results[name] = res
                if done_now % 5 == 0 or done_now == len(pending):
                    state["results"] = results
                    _save_state(state)

    if not args.dry_run:
        verified_n, review_n = _write_outputs(unis, courses, results)
        _log(f"DONE: verified={verified_n}/{len(unis)} manual_review={review_n} zip={ZIP_OUT.stat().st_size / 1024:.1f}KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
