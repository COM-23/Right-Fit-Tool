#!/usr/bin/env python3
"""
RightFit Windows Autonomous Overnight Worker (Zero-n8n, Zero external deps).

Runs alongside collector.py on the Windows server using Python 3 stdlib only.
No n8n UI, no Node.js, no $env bugs, no silent failures.

Jobs supported (--mode):
  accommodation  Auto-discovers official university halls / pricing pages across
                 data/targets/universities.json, extracts verified weekly/monthly/
                 annual student rents (regex median first, Linux Ollama qwen2.5:3b
                 fallback only when needed), and posts to the local collector.
  city-pbsa      Fetches live University Living __NEXT_DATA__ student PBSA medians
                 for supported countries in data/targets/cities.json (deduplicated
                 per country/city, skipping noisy aliases).
  all            Runs accommodation + city-pbsa in sequence.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import ssl
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import ProxyHandler, Request, build_opener

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("COLLECTOR_DATA_DIR", BASE_DIR / "data"))
TARGETS_DIR = DATA_DIR / "targets"
STATE_FILE = DATA_DIR / "worker_state.json"
LOG_FILE = DATA_DIR / "worker.log"

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

_BAD_DOMAINS = ("learnoverseas.com", "oncampus.global", "exeterisc.com")
_FULL_YEAR_WEEKLY_COUNTRIES = frozenset({"australia", "new zealand", "united states", "canada"})

_CURR_SYM_MAP = {
    "£": "GBP",
    "€": "EUR",
    "A$": "AUD",
    "AU$": "AUD",
    "C$": "CAD",
    "CA$": "CAD",
    "NZ$": "NZD",
    "S$": "SGD",
    "AED": "AED",
    "GBP": "GBP",
    "EUR": "EUR",
    "USD": "USD",
    "AUD": "AUD",
    "CAD": "CAD",
    "NZD": "NZD",
    "SGD": "SGD",
    "CHF": "CHF",
    "$": None,  # inferred from country
}

_COUNTRY_CURRENCY = {
    "united kingdom": "GBP",
    "ireland": "EUR",
    "germany": "EUR",
    "france": "EUR",
    "italy": "EUR",
    "spain": "EUR",
    "netherlands": "EUR",
    "austria": "EUR",
    "finland": "EUR",
    "australia": "AUD",
    "canada": "CAD",
    "united states": "USD",
    "new zealand": "NZD",
    "united arab emirates": "AED",
    "singapore": "SGD",
    "switzerland": "CHF",
}

_MIN_ANNUAL_RENT = {
    "GBP": 4840.0, "USD": 5000.0, "EUR": 3200.0, "AUD": 6000.0,
    "CAD": 5000.0, "NZD": 5000.0, "AED": 12000.0, "SGD": 4800.0, "CHF": 6000.0,
}
_MAX_ANNUAL_RENT = {
    "GBP": 28000.0, "USD": 36000.0, "EUR": 24000.0, "AUD": 42000.0,
    "CAD": 36000.0, "NZD": 34000.0, "AED": 120000.0, "SGD": 36000.0, "CHF": 30000.0,
}

_MIN_ANNUAL_TUITION = {
    "GBP": 15000.0, "EUR": 5000.0, "AUD": 15000.0, "CAD": 10000.0,
    "USD": 10000.0, "NZD": 15000.0, "SGD": 12000.0, "AED": 25000.0, "CHF": 1000.0,
}
_MAX_ANNUAL_TUITION = {
    "GBP": 65000.0, "EUR": 55000.0, "AUD": 85000.0, "CAD": 85000.0,
    "USD": 95000.0, "NZD": 65000.0, "SGD": 75000.0, "AED": 160000.0, "CHF": 65000.0,
}

_STALE_YEAR_RE = re.compile(r"\b202[456][-/–]\s*(?:20)?2[567]\b")
_FRESH_YEAR_RE = re.compile(r"\b2027[-/–]\s*(?:20)?28\b", re.I)
_DOMESTIC_ONLY_RE = re.compile(r"\b(home\s+students?|uk\s+students?|uk/home|domestic\s+students?|eu\s+students?|local\s+students?|in-?state|(?<!non-)resident\s+(?:tuition|students?|rates?|fees?))\b", re.I)
_INTL_RE = re.compile(r"\b(international|overseas|non-?eu|out-?of-?state|non-?resident)\b", re.I)

_UL_COUNTRY_SLUGS = {
    "united kingdom": "united-kingdom",
    "united states": "united-states",
    "australia": "australia",
    "canada": "canada",
    "ireland": "ireland",
    "germany": "germany",
    "united arab emirates": "united-arab-emirates",
    "france": "france",
    "italy": "italy",
    "spain": "spain",
}

_UL_CITY_OVERRIDES = {
    ("canada", "london"): "london-canada",
    ("canada", "kingston"): "kingston-canada",
    ("canada", "halifax"): "halifax-2",
    ("canada", "hamilton"): "hamilton-2",
    ("australia", "newcastle"): "newcastle-2",
    ("united-states", "new-york-city"): "new-york",
}

# Cities excluded from automated UL sync (known low-sample/alias/state-label noise)
_UL_SKIP_CITIES = frozenset({
    ("ireland", "maynooth"),
    ("ireland", "leinster"),
    ("ireland", "munster"),
    ("france", "ile-de-france"),
    ("france", "île-de-france"),
    ("united arab emirates", "dubai knowledge park"),
    ("united arab emirates", "dubai international academic city"),
    ("australia", "new south wales"),
    ("australia", "victoria"),
    ("australia", "queensland"),
    ("australia", "western australia"),
    ("australia", "south australia"),
    ("australia", "australian capital territory"),
    ("germany", "bavaria"),
    ("germany", "brandenburg"),
    ("italy", "lombardy"),
    ("united kingdom", "essex"),
    ("united kingdom", "surrey"),
    ("united kingdom", "bedfordshire"),
})

# Non-T1 college towns cannot exceed T1 metro rents from tiny PBSA samples.
_NON_T1_RENT_CAPS = {
    "USD": 1550.0,
    "EUR": 1150.0,
    "GBP": 1250.0,
    "AUD": 2665.0,
    "CAD": 2000.0,
    "AED": 3600.0,
}
_T1_METROS = frozenset({
    ("united states", "new york"), ("united states", "new york city"), ("united states", "manhattan"),
    ("united states", "boston"), ("united states", "san francisco"), ("united states", "los angeles"),
    ("united states", "berkeley"), ("united states", "cambridge"),
    ("united kingdom", "london"),
    ("australia", "sydney"), ("australia", "melbourne"),
    ("canada", "toronto"), ("canada", "vancouver"),
    ("ireland", "dublin"),
    ("france", "paris"),
    ("germany", "munich"),
    ("italy", "milan"),
    ("united arab emirates", "dubai"),
})

_DIRECT_OPENER = build_opener(ProxyHandler({}))
_WEB_SSL_CTX = None
try:
    import certifi  # type: ignore

    _WEB_SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _WEB_SSL_CTX = ssl.create_default_context()


def _log(msg: str) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    try:
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except Exception:
        pass


def _load_env_file() -> None:
    env_file = BASE_DIR / "collector.env"
    if not env_file.exists():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def _load_state() -> Dict[str, Any]:
    if not STATE_FILE.exists():
        return {"uni_done": [], "city_done": [], "course_done": [], "uni_tuition_done": []}
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return {
            "uni_done": list(data.get("uni_done") or []),
            "city_done": list(data.get("city_done") or []),
            "course_done": list(data.get("course_done") or []),
            "uni_tuition_done": list(data.get("uni_tuition_done") or []),
        }
    except Exception:
        return {"uni_done": [], "city_done": [], "course_done": [], "uni_tuition_done": []}


_CSV_FIELDS = [
    "timestamp_utc",
    "mode",
    "country",
    "university_name",
    "city",
    "course_name",
    "program_id",
    "currency",
    "amount",
    "billing_unit",
    "sample_size",
    "source_url",
    "tag",
]


def _matches_country(value: str, country_filter: str) -> bool:
    if not country_filter:
        return True
    return str(value or "").strip().lower() == country_filter


def _append_csv_row(csv_path: str, row: Dict[str, Any]) -> None:
    if not csv_path:
        return
    p = Path(csv_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    write_header = not p.exists() or p.stat().st_size == 0
    payload = {k: row.get(k, "") for k in _CSV_FIELDS}
    if not payload["timestamp_utc"]:
        payload["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
    with p.open("a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=_CSV_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerow(payload)


def _save_state(state: Dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)


def _fetch_text(url: str, timeout: int = 18) -> Tuple[int, str, str]:
    req = Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-GB,en;q=0.9",
        },
        method="GET",
    )
    opener = build_opener()
    # Attach certifi context when available (needed on Homebrew macOS Python).
    from urllib.request import HTTPSHandler

    opener = build_opener(ProxyHandler({}), HTTPSHandler(context=_WEB_SSL_CTX))
    try:
        with opener.open(req, timeout=timeout) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "pdf" in ctype or "image" in ctype or "zip" in ctype:
                return resp.status, "", resp.geturl()
            raw = resp.read(2 * 1024 * 1024)
            return resp.status, raw.decode("utf-8", errors="ignore"), resp.geturl()
    except HTTPError as exc:
        return exc.code, "", url
    except Exception:
        return 0, "", url


def _post_json(url: str, payload: Dict[str, Any], secret: str = "", timeout: int = 30) -> Dict[str, Any]:
    headers = {"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"}
    if secret:
        headers["X-N8N-Secret"] = secret
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = Request(url, data=data, headers=headers, method="POST")
    with _DIRECT_OPENER.open(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def _clean_html_text(html: str) -> str:
    txt = re.sub(r"<(script|style|noscript|svg|nav|header|footer|aside)[\s\S]*?</\1>", " ", html, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = (
        txt.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&pound;", "£")
        .replace("&#163;", "£")
        .replace("&euro;", "€")
        .replace("&#8364;", "€")
    )
    return re.sub(r"\s+", " ", txt).strip()


def _extract_pricing_links(html: str, base_url: str, max_links: int = 5) -> List[str]:
    base_host = urlparse(base_url).netloc.lower().lstrip("www.")
    hrefs = re.findall(r'href=["\']([^"\'#]+)["\']', html, flags=re.I)
    scored: List[Tuple[int, str]] = []
    seen = set()
    for href in hrefs:
        if href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        full = urljoin(base_url, href.strip())
        parsed = urlparse(full)
        if parsed.scheme not in ("http", "https"):
            continue
        host = parsed.netloc.lower().lstrip("www.")
        if host != base_host and not host.endswith("." + base_host):
            continue
        low_p = parsed.path.lower()
        if any(ext in low_p for ext in (".pdf", ".jpg", ".jpeg", ".png", ".zip", ".docx")):
            continue
        if re.search(r"(private-?rented|privately-?rented|private-?housing|letting-?agent|flatting|fees-and-funding|planning-your-finances|meal-?plan|commuter)", low_p):
            continue
        if full in seen:
            continue
        seen.add(full)
        score = 0
        if re.search(r"(accommodation|housing|residence|halls|living)", low_p):
            score += 3
        if re.search(r"(cost|price|pricing|fee|rate|rent|compare|room)", low_p):
            score += 5
        if score >= 8:
            scored.append((score, full))
    scored.sort(key=lambda x: (-x[0], len(x[1])))
    return [u for _, u in scored[:max_links]]


def _annual_multiplier(unit: str, country: str) -> int:
    u = unit.lower()
    if "week" in u:
        return 52 if country.strip().lower() in _FULL_YEAR_WEEKLY_COUNTRIES else 44
    if "month" in u:
        return 12
    if "semester" in u:
        return 2
    return 1


def _extract_rents_regex(text: str, country: str) -> Tuple[Optional[Dict[str, Any]], int]:
    default_curr = _COUNTRY_CURRENCY.get(country.strip().lower())
    if not default_curr or default_curr not in _MAX_ANNUAL_RENT:
        return None, 0

    pat = re.compile(
        r"(£|€|AU\$|A\$|CA\$|C\$|NZ\$|S\$|GBP|EUR|USD|AUD|CAD|NZD|SGD|CHF|AED|\$)\s*"
        r"(\d[\d,]*(?:\.\d{1,2})?)\s*"
        r"(?:to\s*[-–]?\s*(?:£|€|AU\$|A\$|CA\$|C\$|NZ\$|S\$|GBP|EUR|USD|AUD|CAD|NZD|SGD|CHF|AED|\$)?\s*\d[\d,]*(?:\.\d{1,2})?\s*)?"
        r"(per\s*week|pw|p/w|/week|/wk|a\s*week|weekly|per\s*month|pm|p/m|/month|/mo|a\s*month|monthly|per\s*year|annual(?:ly)?|p\.a\.)",
        re.I,
    )
    _HARD_SKIP_RENT_RE = re.compile(
        r"\b(bursar(?:y|ies)|scholarship|tuition\s+(?:fee\s+)?waiver|waiver|ukvi|uk\s+visas?|"
        r"visa\s+require|recommends?\s+you\s+budget|total\s+support|"
        r"summer[- ]?(?:only|school|accommodation|housing|residence)|"
        r"minimum\s+stay|short[- ]term|meal[- ]?plan|commuter)\b",
        re.I,
    )
    skip_ctx = re.compile(r"\b(deposit|booking fee|retainer|tuition|application fee|damage|fine|penalty|admin fee|laundry|bus|meal plan only)\b", re.I)

    samples: List[Tuple[float, str, float, str]] = []  # (raw_amt, unit, annual, snippet)
    for m in pat.finditer(text):
        sym, num_s, unit_s = m.group(1), m.group(2), m.group(3)
        curr = _CURR_SYM_MAP.get(sym.upper() if len(sym) > 1 else sym, default_curr) or default_curr
        if curr != default_curr:
            continue
        ctx_start = max(0, m.start() - 100)
        ctx_end = min(len(text), m.end() + 100)
        snippet = text[ctx_start:ctx_end].strip()
        # Hard-reject bursaries, scholarships, waivers, UKVI/visa floors, summer-only, and min-stay blurbs (NO escape hatch)
        if _HARD_SKIP_RENT_RE.search(snippet):
            continue
        if skip_ctx.search(snippet) and not re.search(r"\b(rent|room|hall|catered|self-catered|ensuite|en-suite|studio|flat)\b", snippet, re.I):
            continue
        if re.search(r"\b(starting\s+(?:at|from)|from\s+around|as\s+low\s+as)\b", snippet, re.I):
            continue
        try:
            amt = float(num_s.replace(",", ""))
        except ValueError:
            continue
        u_low = unit_s.lower()
        if any(tok in u_low for tok in ("week", "pw", "p/w", "/wk")):
            unit = "per_week"
        elif any(tok in u_low for tok in ("month", "pm", "p/m", "/mo")):
            unit = "per_month"
        else:
            unit = "per_year"
        ann = amt * _annual_multiplier(unit, country)
        if _MIN_ANNUAL_RENT[curr] <= ann <= _MAX_ANNUAL_RENT[curr]:
            samples.append((amt, unit, ann, snippet))

    if not samples:
        return None, 0

    # Prefer the dominant billing unit among extracted rents.
    unit_counts: Dict[str, List[Tuple[float, str, float, str]]] = {}
    for s in samples:
        unit_counts.setdefault(s[1], []).append(s)
    best_unit, group = max(unit_counts.items(), key=lambda kv: len(kv[1]))
    group.sort(key=lambda x: x[0])
    med = group[len(group) // 2]
    med_raw = round(statistics.median(x[0] for x in group), 2)
    quote = f"Median of {len(group)} official rent rates ({default_curr} {med_raw:.0f} {best_unit.replace('_', ' ')}): {med[3][:220]}"
    return (
        {
            "raw_rent": med_raw,
            "billing_unit": best_unit,
            "currency": default_curr,
            "source_type": "UNI_HALLS",
            "quote_snippet": quote,
        },
        len(group),
    )


def _extract_rent_ollama(ollama_url: str, model: str, uni_name: str, country: str, text: str) -> Optional[Dict[str, Any]]:
    default_curr = _COUNTRY_CURRENCY.get(country.strip().lower())
    if not ollama_url or not default_curr:
        return None
    prompt = (
        f'Extract ONLY explicitly stated full-year university student ACCOMMODATION / HALL / DORM rent as JSON for "{uni_name}". '
        "NEVER extract tuition fees, tuition waivers, bursaries, scholarships, UKVI/visa living requirements, "
        "summer-only/short-term housing, minimum stay notices, application fees, or deposits. "
        'Return keys: raw_rent (number or null), billing_unit ("per_week"|"per_month"|"per_year"|null), '
        "currency (3-letter ISO code or null), quote_snippet (verbatim rent sentence containing the number).\n\n"
        f"Page Text:\n{text[:3500]}"
    )
    body = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.0, "num_predict": 220, "num_ctx": 2048},
        "prompt": prompt,
    }
    try:
        res = _post_json(f"{ollama_url.rstrip('/')}/api/generate", body, timeout=60)
    except Exception as exc:
        _log(f"  [OLLAMA ERR] {uni_name}: {exc}")
        return None
    raw = str(res.get("response") or "").strip()
    try:
        parsed = json.loads(raw)
    except Exception:
        m = re.search(r"\{[\s\S]*\}", raw)
        if not m:
            return None
        try:
            parsed = json.loads(m.group(0))
        except Exception:
            return None
    rent = parsed.get("raw_rent")
    curr = str(parsed.get("currency") or default_curr).strip().upper()
    unit = str(parsed.get("billing_unit") or "per_year").strip().lower()
    quote = str(parsed.get("quote_snippet") or "").strip()
    if not isinstance(rent, (int, float)) or rent <= 0 or curr not in _MAX_ANNUAL_RENT:
        return None
    # Anti-hallucination guard: both the quote and the numeric rent must actually exist in page text.
    norm_page = re.sub(r"\s+", " ", text).lower()
    norm_quote = re.sub(r"\s+", " ", quote).lower().strip()
    if len(norm_quote) < 12 or norm_quote not in norm_page:
        return None
    if re.search(
        r"\b(bursar(?:y|ies)|scholarship|waiver|ukvi|uk\s+visas?|visa\s+require|"
        r"recommends?\s+you\s+budget|total\s+support|summer[- ]?(?:only|school|accommodation|housing|residence)|"
        r"minimum\s+stay|short[- ]term|meal[- ]?plan|commuter)\b",
        norm_quote,
        re.I,
    ):
        return None
    num_int = int(round(rent))
    if str(num_int) not in norm_quote and f"{num_int:,}" not in norm_quote:
        return None
    if re.search(r"\b(starting\s+(?:at|from)|from\s+around|as\s+low\s+as)\b", norm_quote, re.I):
        return None
    ann = float(rent) * _annual_multiplier(unit, country)
    if not (_MIN_ANNUAL_RENT[curr] <= ann <= _MAX_ANNUAL_RENT[curr]):
        return None
    return {
        "raw_rent": round(float(rent), 2),
        "billing_unit": unit,
        "currency": curr,
        "source_type": "UNI_HALLS",
        "quote_snippet": quote[:280],
    }


def _scrape_one_university(u: Dict[str, Any], ollama_url: str, model: str) -> Tuple[Optional[Dict[str, Any]], str]:
    name = str(u.get("university_name") or u.get("name") or "").strip()
    country = str(u.get("country") or "").strip()
    web = str(u.get("official_website") or "").strip()
    explicit = str(u.get("accommodation_url") or "").strip()
    if not web.startswith("http") or any(d in web.lower() for d in _BAD_DOMAINS):
        return None, "SKIP_DOMAIN"
    if re.search(r"\(\s*online\s*\)", name, re.I):
        return None, "SKIP_ONLINE_UNI"

    parsed = urlparse(web)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    c_low = country.lower()
    candidates: List[str] = []
    if explicit.startswith("http"):
        candidates.append(explicit)
    if "united states" in c_low or "canada" in c_low:
        candidates.extend([f"{origin}/housing", f"{origin}/housing/rates", f"{origin}/residential-life"])
    elif "germany" in c_low:
        candidates.extend([f"{origin}/en/living", f"{origin}/en/accommodation"])
    else:
        candidates.extend([
            f"{origin}/accommodation",
            f"{origin}/accommodation/fees",
            f"{origin}/accommodation/prices",
            f"{origin}/study/accommodation",
            f"{origin}/student-life/accommodation",
        ])

    visited = set()
    queue = list(candidates)
    best_result: Optional[Dict[str, Any]] = None
    best_n = 0
    best_url = ""
    fallback_text = ""
    fallback_url = ""

    while queue and len(visited) < 8:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)
        status, html, final_url = _fetch_text(url)
        if status != 200 or not html:
            continue
        final_path = urlparse(final_url).path.strip("/")
        if len(final_path) < 4 or re.search(r"(flatting|private-?rented|fees-and-funding|planning-your-finances|meal-?plan|commuter|^en/study$)", final_path, re.I):
            continue
        clean = _clean_html_text(html)
        if len(clean) < 120:
            continue
        res, n = _extract_rents_regex(clean, country)
        if res and n > best_n:
            best_result = res
            best_n = n
            best_url = final_url
            if best_n >= 3:
                break
        if not fallback_text and re.search(r"\b(accommodation|housing|residence|halls|rent)\b", clean, re.I):
            fallback_text = clean
            fallback_url = final_url
        if len(visited) <= 3:
            for link in _extract_pricing_links(html, final_url, max_links=4):
                if link not in visited and link not in queue:
                    queue.append(link)

    if best_result:
        best_result["university_id"] = u.get("university_id")
        best_result["university_name"] = name
        best_result["source_url"] = best_url
        return best_result, f"REGEX_OK(n={best_n})"

    if fallback_text and ollama_url:
        res_ai = _extract_rent_ollama(ollama_url, model, name, country, fallback_text)
        if res_ai:
            res_ai["university_id"] = u.get("university_id")
            res_ai["university_name"] = name
            res_ai["source_url"] = fallback_url
            return res_ai, "OLLAMA_OK"

    return None, f"NO_RENT_FOUND(pages={len(visited)})"


def _parse_ul_city(html: str, country: str, city: str, url: str) -> Optional[Dict[str, Any]]:
    m = re.search(r'<script[^>]+id="__NEXT_DATA__"[^>]*>([\s\S]*?)</script>', html)
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
    except Exception:
        return None
    pp = data.get("props", {}).get("pageProps", {})
    pi = pp.get("_propertyInfo", {})
    raw_props = list(pi.get("properties") or []) + list(pi.get("mostViewedProperties") or [])
    if not raw_props:
        return None
    week_mult = 52 if country.strip().lower() in _FULL_YEAR_WEEKLY_COUNTRIES else 44
    seen = set()
    by_curr: Dict[str, List[float]] = {}
    curr_alias = {"EURO": "EUR", "EUROS": "EUR", "POUND": "GBP", "POUNDS": "GBP", "DOLLAR": "USD", "DIRHAM": "AED"}
    for p in raw_props:
        if not isinstance(p, dict) or p.get("isSoldOut") is True:
            continue
        pid = p.get("_id") or p.get("slug") or p.get("name")
        if pid in seen:
            continue
        seen.add(pid)
        curr = str(p.get("baseCurrencyCode") or "").strip().upper()
        curr = curr_alias.get(curr, curr)
        try:
            price = float(p.get("minPrice") or 0)
        except (TypeError, ValueError):
            continue
        if price <= 0 or not curr:
            continue
        unit_hint = " ".join(str(p.get(k) or "") for k in ("priceUnit", "displayPrice", "tenancyUnit")).lower()
        if any(t in unit_hint for t in ("week", "/wk", "pw")):
            ann = price * week_mult
        elif any(t in unit_hint for t in ("month", "/mo", "pm")):
            ann = price * 12
        elif "sem" in unit_hint:
            ann = price * 2
        elif any(t in unit_hint for t in ("year", "annual")):
            ann = price
        else:
            continue
        by_curr.setdefault(curr, []).append(ann)
    if not by_curr:
        return None
    dom_curr, anns = max(by_curr.items(), key=lambda kv: len(kv[1]))
    monthly = round(statistics.median(anns) / 12.0, 2)
    return {
        "city": city,
        "country": country,
        "currency": dom_curr,
        "monthly_rent_local": monthly,
        "source_type": "PBSA_API",
        "provider": "UNIVERSITY_LIVING",
        "source_url": url,
        "quote_snippet": f"Median of {len(anns)} University Living PBSA listings ({dom_curr} {round(monthly)}/mo)",
        "sample_size": len(anns),
        "areas": [],
    }


def run_accommodation(args: argparse.Namespace, secret: str, state: Dict[str, Any]) -> None:
    if args.only_unis:
        unis = json.loads(args.only_unis)
    else:
        tfile = TARGETS_DIR / "universities.json"
        if not tfile.exists():
            _log(f"[ERROR] Missing {tfile}. Push targets from Mac first.")
            return
        unis = json.loads(tfile.read_text(encoding="utf-8")).get("universities", [])

    country_filter = (args.country or "").strip().lower()
    done = set(state.get("uni_done") or [])
    processed = 0
    found = 0
    for u in unis:
        if not _matches_country(u.get("country"), country_filter):
            continue
        if args.limit and processed >= args.limit:
            break
        uid = str(u.get("university_id") or u.get("university_name") or "")
        if not args.force and uid in done:
            continue
        processed += 1
        # Skip non-city labels & strip country suffixes (e.g. ", England", ", Ireland")
        raw_city = str(u.get("city") or "").strip()
        city_clean = re.sub(r",\s*(england|scotland|wales|northern ireland|ireland|uk|united kingdom|australia|usa|united states)\s*$", "", raw_city, flags=re.I).strip()
        if city_clean.lower() in ("", "united kingdom", "ireland", "various", "online", "bavaria", "connacht", "leinster", "munster", "new south wales", "victoria"):
            city_clean = ""
        item, reason = _scrape_one_university(u, args.ollama_url, args.ollama_model)
        if item and city_clean:
            item["city"] = city_clean
        if item:
            found += 1
            _log(
                f"[UNI OK] {item['university_name']} | {item['currency']} {item['raw_rent']} "
                f"{item['billing_unit']} | {reason} | {item['source_url']}"
            )
            if not args.dry_run and args.export_csv:
                _append_csv_row(
                    args.export_csv,
                    {
                        "mode": "accommodation",
                        "country": u.get("country") or "",
                        "university_name": item.get("university_name") or "",
                        "city": u.get("city") or "",
                        "currency": item.get("currency") or "",
                        "amount": item.get("raw_rent") or "",
                        "billing_unit": item.get("billing_unit") or "",
                        "source_url": item.get("source_url") or "",
                        "tag": reason,
                    },
                )
            if not args.dry_run and not args.no_post:
                res = _post_json(
                    f"{args.collector_url.rstrip('/')}/api/v1/universities/n8n-accommodation-ingest",
                    {"items": [item]},
                    secret=secret,
                )
                _log(f"  -> queued: {res}")
        else:
            _log(f"[UNI SKIP] {u.get('university_name')} | {reason}")
        if not args.dry_run and not args.only_unis:
            done.add(uid)
            state["uni_done"] = sorted(done)
            _save_state(state)
        if args.delay > 0:
            time.sleep(args.delay)
    _log(f"[ACCOMMODATION DONE] processed={processed} found={found}")


def run_city_pbsa(args: argparse.Namespace, secret: str, state: Dict[str, Any]) -> None:
    tfile = TARGETS_DIR / "cities.json"
    if not tfile.exists():
        _log(f"[ERROR] Missing {tfile}. Push targets from Mac first.")
        return
    cities = json.loads(tfile.read_text(encoding="utf-8")).get("cities", [])
    country_filter = (args.country or "").strip().lower()
    done = set(state.get("city_done") or [])
    processed = 0
    found = 0
    for c in cities:
        if args.limit and processed >= args.limit:
            break
        country = str(c.get("country") or "").strip()
        if not _matches_country(country, country_filter):
            continue
        city = str(c.get("city") or "").split(",")[0].strip()
        c_low, city_low = country.lower(), city.lower()
        c_slug = _UL_COUNTRY_SLUGS.get(c_low)
        if not c_slug or (c_low, city_low) in _UL_SKIP_CITIES:
            continue
        key = f"{c_low}::{city_low}"
        if not args.force and key in done:
            continue
        raw_slug = re.sub(r"[^a-z0-9]+", "-", city_low).strip("-")
        if not raw_slug:
            continue
        slug = _UL_CITY_OVERRIDES.get((c_slug, raw_slug), raw_slug)
        url = f"https://www.universityliving.com/{c_slug}/city/{slug}"
        processed += 1
        status, html, final_url = _fetch_text(url)
        item = _parse_ul_city(html, country, city, final_url) if status == 200 and html else None
        curr_up = str((item or {}).get("currency") or "").upper()
        m_rent = float((item or {}).get("monthly_rent_local") or 0.0)
        cap = _NON_T1_RENT_CAPS.get(curr_up)
        over_cap = bool(cap and m_rent > cap and (c_low, city_low) not in _T1_METROS)
        if item and item.get("sample_size", 0) >= 6 and not over_cap:
            found += 1
            _log(
                f"[CITY OK] {country} / {city} | {item['currency']} {item['monthly_rent_local']}/mo "
                f"(n={item['sample_size']})"
            )
            if not args.dry_run and args.export_csv:
                _append_csv_row(
                    args.export_csv,
                    {
                        "mode": "city-pbsa",
                        "country": country,
                        "city": city,
                        "currency": item.get("currency") or "",
                        "amount": item.get("monthly_rent_local") or "",
                        "billing_unit": "per_month",
                        "sample_size": item.get("sample_size") or "",
                        "source_url": item.get("source_url") or final_url,
                        "tag": "UL_PBSA_OK",
                    },
                )
            if not args.dry_run and not args.no_post:
                res = _post_json(
                    f"{args.collector_url.rstrip('/')}/api/v1/settings/city-living-benchmarks/ingest",
                    {"items": [item]},
                    secret=secret,
                )
                _log(f"  -> queued: {res}")
        else:
            _log(f"[CITY SKIP] {country} / {city} | HTTP {status} | n={item.get('sample_size') if item else 0}")
        if not args.dry_run:
            done.add(key)
            state["city_done"] = sorted(done)
            _save_state(state)
        if args.delay > 0:
            time.sleep(args.delay)
    _log(f"[CITY PBSA DONE] processed={processed} found={found}")


_QUAL_TOKENS = (
    ("pgcert", re.compile(r"\b(pg\s*cert|postgraduate\s+certificate)\b", re.I)),
    ("pgdip", re.compile(r"\b(pg\s*dip|postgraduate\s+diploma)\b", re.I)),
    ("llm", re.compile(r"\b(ll\.?m)\b", re.I)),
    ("msc", re.compile(r"\b(m\.?sc|master\s+of\s+science)\b", re.I)),
    ("mba", re.compile(r"\b(mba)\b", re.I)),
    ("ma", re.compile(r"\b(m\.?a\.?\s|master\s+of\s+arts)\b", re.I)),
    ("bsc", re.compile(r"\b(b\.?sc|bachelor\s+of\s+science)\b", re.I)),
)
_TOTAL_PROG_FEE_RE = re.compile(
    r"\b(total\s+(?:programme|program|course)\s+fee|entire\s+(?:programme|program|course)|for\s+all\s+\d+\s+years|full\s+\d+[- ]year\s+(?:programme|program|fee))\b",
    re.I,
)


def _qual_mismatch(course_name: str, text_before_fee: str) -> bool:
    if not course_name:
        return False
    target_quals = {q for q, rx in _QUAL_TOKENS if rx.search(course_name)}
    if not target_quals:
        return False
    # Check if quote explicitly names a different qualification closer than target
    closest_q, closest_pos = None, -1
    for q, rx in _QUAL_TOKENS:
        for mm in rx.finditer(text_before_fee):
            if mm.start() > closest_pos:
                closest_pos = mm.start()
                closest_q = q
    return bool(closest_q and closest_q not in target_quals)


def _extract_tuition_regex(text: str, country: str, existing_curr: str = "", course_name: str = "") -> Optional[Dict[str, Any]]:
    curr = (existing_curr or _COUNTRY_CURRENCY.get(country.strip().lower()) or "").strip().upper()
    if curr not in _MAX_ANNUAL_TUITION:
        return None

    pat = re.compile(
        r"(£|€|AU\$|A\$|CA\$|C\$|NZ\$|S\$|GBP|EUR|USD|AUD|CAD|NZD|SGD|CHF|AED|\$)\s*"
        r"(\d{1,3}(?:,\d{3})+|\d{4,6})(?:\.\d{1,2})?",
        re.I,
    )
    best: Optional[Tuple[int, float, str]] = None  # (score, fee, snippet)
    for m in pat.finditer(text):
        sym, num_s = m.group(1), m.group(2)
        found_curr = _CURR_SYM_MAP.get(sym.upper() if len(sym) > 1 else sym, curr) or curr
        if found_curr != curr:
            continue
        try:
            amt = float(num_s.replace(",", ""))
        except ValueError:
            continue
        if not (_MIN_ANNUAL_TUITION[curr] <= amt <= _MAX_ANNUAL_TUITION[curr]):
            continue
        # Focus window around matched number (clause-level)
        c_start = max(0, m.start() - 160)
        c_end = min(len(text), m.end() + 120)
        snippet = text[c_start:c_end].strip()
        near_before = text[max(0, m.start() - 75):m.start()]
        if not _INTL_RE.search(near_before):
            continue
        # Reject if the closest fee label right before this number is Domestic/Home/UK/EU.
        last_intl = max((mm.start() for mm in _INTL_RE.finditer(near_before)), default=-1)
        last_dom = max((mm.start() for mm in _DOMESTIC_ONLY_RE.finditer(near_before)), default=-1)
        if last_dom > last_intl:
            continue
        very_near_before = text[max(0, m.start() - 25):m.start()]
        if re.search(r"\b(deposit|scholarship|bursary|waiver|discount|up\s+to|stipend|living\s+cost)\b", near_before, re.I):
            continue
        if re.search(r"\b(placement\s+year|part-?time)\b", very_near_before, re.I):
            continue
        if _TOTAL_PROG_FEE_RE.search(snippet):
            continue
        if _qual_mismatch(course_name, near_before):
            continue
        if _STALE_YEAR_RE.search(snippet) and not _FRESH_YEAR_RE.search(snippet):
            continue
        # Two-column fee tables (e.g. "2026/27 2027/28 ... International full-time £18,200 £18,900"):
        # prefer the second (2027/28) fee even if labels like "per year" / "full-time" sit between columns.
        after_txt = text[m.end():m.end() + 120]
        if _STALE_YEAR_RE.search(snippet) and _FRESH_YEAR_RE.search(snippet):
            pair_m = re.search(
                r"(?:£|€|AU\$|A\$|CA\$|C\$|NZ\$|S\$|GBP|EUR|USD|AUD|CAD|NZD|SGD|CHF|AED|\$)\s*(\d{1,3}(?:,\d{3})+|\d{4,6})(?:\.\d{1,2})?",
                after_txt,
                re.I,
            )
            if pair_m and not re.search(r"\b(placement|deposit|waiver|scholarship)\b", after_txt[:pair_m.start()], re.I):
                try:
                    second_amt = float(pair_m.group(1).replace(",", ""))
                    if _MIN_ANNUAL_TUITION[curr] <= second_amt <= _MAX_ANNUAL_TUITION[curr]:
                        amt = second_amt
                except ValueError:
                    pass
        score = 1
        if _FRESH_YEAR_RE.search(snippet):
            score += 5
        if _INTL_RE.search(near_before):
            score += 3
        if re.search(r"\b(tuition|fee|fees|full-?time)\b", snippet, re.I):
            score += 2
        if best is None or score > best[0]:
            best = (score, amt, snippet)

    if not best or best[0] < 4:
        return None
    _, fee, snippet = best
    return {
        "annual_tuition_fee": round(fee, 2),
        "tuition_fee_currency": curr,
        "billing_unit": "per_year",
        "quote_snippet": snippet[:280],
    }


def _extract_tuition_ollama(ollama_url: str, model: str, course_name: str, uni_name: str, country: str, existing_curr: str, text: str) -> Optional[Dict[str, Any]]:
    curr = (existing_curr or _COUNTRY_CURRENCY.get(country.strip().lower()) or "").strip().upper()
    if not ollama_url or curr not in _MAX_ANNUAL_TUITION:
        return None
    # Focus only on windows mentioning international/overseas + tuition/fee
    windows = []
    for m in re.finditer(r"\b(international|overseas|2027[-/–]28|tuition\s+fee)\b", text, re.I):
        start = max(0, m.start() - 200)
        end = min(len(text), m.end() + 300)
        windows.append(text[start:end])
        if sum(len(w) for w in windows) >= 3400:
            break
    ctx = " ... ".join(windows)[:3600] if windows else text[:3600]
    prompt = (
        f'Extract ONLY explicitly stated 2027/28 INTERNATIONAL / OVERSEAS tuition fee as JSON for "{course_name}" at "{uni_name}". '
        "NEVER extract UK/Home/Domestic/EU/Local/In-State fees, deposits, scholarships, or 2025/26 or 2026/27 fees. "
        'Return keys: annual_tuition_fee (number or null), spring_tuition_fee (number or null), currency (3-letter ISO code or null), '
        'quote_snippet (verbatim sentence copied word-for-word from Page Text containing the fee).\n\n'
        f"Page Text:\n{ctx}"
    )
    body = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.0, "num_predict": 240, "num_ctx": 2048},
        "prompt": prompt,
    }
    try:
        res = _post_json(f"{ollama_url.rstrip('/')}/api/generate", body, timeout=60)
    except Exception as exc:
        _log(f"  [OLLAMA ERR] {uni_name} / {course_name}: {exc}")
        return None
    raw = str(res.get("response") or "").strip()
    try:
        parsed = json.loads(raw)
    except Exception:
        m = re.search(r"\{[\s\S]*\}", raw)
        if not m:
            return None
        try:
            parsed = json.loads(m.group(0))
        except Exception:
            return None
    fee = parsed.get("annual_tuition_fee")
    spr = parsed.get("spring_tuition_fee")
    out_curr = str(parsed.get("currency") or curr).strip().upper()
    quote = str(parsed.get("quote_snippet") or "").strip()
    if out_curr != curr or not isinstance(fee, (int, float)):
        return None
    if not (_MIN_ANNUAL_TUITION[curr] <= float(fee) <= _MAX_ANNUAL_TUITION[curr]):
        return None
    # Anti-hallucination: quote must exist verbatim in page text and contain the fee digits.
    norm_page = re.sub(r"\s+", " ", text).lower()
    norm_quote = re.sub(r"\s+", " ", quote).lower().strip()
    if len(norm_quote) < 12 or norm_quote not in norm_page:
        return None
    if re.search(
        r"\b(bursar(?:y|ies)|scholarship|waiver|ukvi|uk\s+visas?|visa\s+require|"
        r"recommends?\s+you\s+budget|total\s+support|summer[- ]?(?:only|school|accommodation|housing|residence)|"
        r"minimum\s+stay|short[- ]term|meal[- ]?plan|commuter)\b",
        norm_quote,
        re.I,
    ):
        return None
    num_int = int(round(fee))
    if str(num_int) not in norm_quote and f"{num_int:,}" not in norm_quote:
        return None
    if _STALE_YEAR_RE.search(norm_quote) and not _FRESH_YEAR_RE.search(norm_quote):
        return None
    if _DOMESTIC_ONLY_RE.search(norm_quote) and not _INTL_RE.search(norm_quote):
        return None
    if _TOTAL_PROG_FEE_RE.search(norm_quote):
        return None
    if _qual_mismatch(course_name, norm_quote):
        return None
    out: Dict[str, Any] = {
        "annual_tuition_fee": round(float(fee), 2),
        "tuition_fee_currency": out_curr,
        "billing_unit": "per_year",
        "quote_snippet": quote[:280],
    }
    if isinstance(spr, (int, float)) and _MIN_ANNUAL_TUITION[curr] <= float(spr) <= _MAX_ANNUAL_TUITION[curr]:
        out["spring_tuition_fee"] = round(float(spr), 2)
    return out


def run_official_fees(args: argparse.Namespace, secret: str, state: Dict[str, Any]) -> None:
    if args.only_courses:
        courses = json.loads(args.only_courses)
    else:
        tfile = TARGETS_DIR / "courses.json"
        if not tfile.exists():
            _log(f"[ERROR] Missing {tfile}. Run pull_from_windows.py --push-targets from Mac first.")
            return
        raw_courses = json.loads(tfile.read_text(encoding="utf-8")).get("courses", [])
        # Interleave round-robin across universities so one blocked uni (e.g. UCL 403)
        # never starves hundreds of readable universities behind it.
        from collections import defaultdict, deque
        by_uni: Dict[str, deque] = defaultdict(deque)
        for rc in raw_courses:
            by_uni[str(rc.get("university_name") or "Unknown")].append(rc)
        courses = []
        uni_order = list(by_uni.keys())
        while True:
            added = False
            for uname in uni_order:
                q = by_uni[uname]
                if q:
                    courses.append(q.popleft())
                    added = True
            if not added:
                break

    country_filter = (args.country or "").strip().lower()
    done = set(state.get("course_done") or [])
    seen_urls = set()
    uni_403_streak: Dict[str, int] = {}
    blocked_unis = set()
    processed = 0
    found = 0
    for c in courses:
        if not _matches_country(c.get("country"), country_filter):
            continue
        if args.limit and processed >= args.limit:
            break
        surl = str(c.get("source_url") or "").strip()
        pid = str(c.get("program_id") or surl)
        uni = str(c.get("university_name") or "").strip()
        if not surl.startswith("http") or surl in seen_urls or uni in blocked_unis:
            continue
        if not args.force and pid in done:
            continue
        seen_urls.add(surl)
        processed += 1
        cname = str(c.get("course_name") or "").strip()
        country = str(c.get("country") or "").strip()
        curr = str(c.get("tuition_fee_currency") or "").strip().upper()
        status, html, final_url = _fetch_text(surl)
        if status == 403:
            uni_403_streak[uni] = uni_403_streak.get(uni, 0) + 1
            if uni_403_streak[uni] >= 5:
                blocked_unis.add(uni)
                _log(f"[FEE BLOCK] {uni} | 5x HTTP 403 — skipping remaining courses for this run")
        elif status == 200:
            uni_403_streak[uni] = 0
        if status != 200 or not html:
            _log(f"[FEE SKIP] {uni} | {cname[:40]} | HTTP {status}")
        else:
            clean = _clean_html_text(html)
            item = _extract_tuition_regex(clean, country, curr, course_name=cname)
            tag = "REGEX_OK"
            if not item and args.ollama_url and _INTL_RE.search(clean):
                item = _extract_tuition_ollama(args.ollama_url, args.ollama_model, cname, uni, country, curr, clean)
                tag = "OLLAMA_OK"
            if item:
                found += 1
                item["program_id"] = c.get("program_id")
                item["university_name"] = uni
                item["course_name"] = cname
                item["source_url"] = final_url
                _log(
                    f"[FEE OK] {uni} | {cname[:38]} | {item['tuition_fee_currency']} {item['annual_tuition_fee']} | {tag}"
                )
                if not args.dry_run and args.export_csv:
                    _append_csv_row(
                        args.export_csv,
                        {
                            "mode": "official-fees",
                            "country": country,
                            "university_name": uni,
                            "course_name": cname,
                            "program_id": c.get("program_id") or "",
                            "currency": item.get("tuition_fee_currency") or "",
                            "amount": item.get("annual_tuition_fee") or "",
                            "billing_unit": item.get("billing_unit") or "per_year",
                            "source_url": final_url,
                            "tag": tag,
                        },
                    )
                if not args.dry_run and not args.no_post:
                    res = _post_json(
                        f"{args.collector_url.rstrip('/')}/api/v1/universities/n8n-ingest",
                        {"items": [item]},
                        secret=secret,
                    )
                    _log(f"  -> queued: {res}")
            else:
                _log(f"[FEE SKIP] {uni} | {cname[:40]} | NO_VERIFIED_INTL_FEE")
        if not args.dry_run and not args.only_courses:
            done.add(pid)
            state["course_done"] = sorted(done)
            _save_state(state)
        if args.delay > 0:
            time.sleep(args.delay)
    _log(f"[OFFICIAL FEES DONE] processed={processed} found={found}")


def _extract_tuition_links(html: str, base_url: str, max_links: int = 5) -> List[str]:
    base_host = urlparse(base_url).netloc.lower().lstrip("www.")
    hrefs = re.findall(r'href=["\']([^"\'#]+)["\']', html, flags=re.I)
    scored: List[Tuple[int, str]] = []
    seen = set()
    for href in hrefs:
        if href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        full = urljoin(base_url, href.strip())
        parsed = urlparse(full)
        if parsed.scheme not in ("http", "https"):
            continue
        host = parsed.netloc.lower().lstrip("www.")
        if host != base_host and not host.endswith("." + base_host):
            continue
        low_p = parsed.path.lower()
        if any(ext in low_p for ext in (".pdf", ".jpg", ".jpeg", ".png", ".zip", ".docx", ".xlsx")):
            continue
        if re.search(r"(scholarship|refund|parking|meal-?plan|health-?insurance|housing|dining|calendar|payment-?plan|waiver)", low_p):
            continue
        if full in seen:
            continue
        seen.add(full)
        score = 0
        if re.search(r"(tuition|cost-of-attendance|cost_of_attendance|fees-and-costs|tuition-fees)", low_p):
            score += 8
        if re.search(r"(international|non-?resident|out-?of-?state|undergraduate|graduate|bursar|student-accounts|admissions)", low_p):
            score += 3
        if re.search(r"(cost|fee|rate)", low_p):
            score += 2
        if score >= 8:
            scored.append((score, full))
    scored.sort(key=lambda x: (-x[0], len(x[1])))
    return [u for _, u in scored[:max_links]]


def _scrape_one_uni_tuition(u: Dict[str, Any], ollama_url: str, model: str) -> Tuple[Optional[Dict[str, Any]], str]:
    web = str(u.get("official_website") or "").strip()
    country = str(u.get("country") or "").strip()
    name = str(u.get("university_name") or "").strip()
    if not web.startswith("http") or any(bd in web.lower() for bd in _BAD_DOMAINS):
        return None, "BAD_WEBSITE"

    parsed = urlparse(web)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    candidates: List[str] = [
        f"{origin}/tuition",
        f"{origin}/tuition-and-fees",
        f"{origin}/admissions/tuition-and-fees",
        f"{origin}/cost-of-attendance",
        f"{origin}/financial-aid/cost-of-attendance",
        f"{origin}/international/tuition",
        f"{origin}/bursar/tuition-and-fees",
        web,
    ]
    visited = set()
    queue = list(candidates)
    fallback_text = ""
    fallback_url = ""

    while queue and len(visited) < 6:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)
        status, html, final_url = _fetch_text(url, timeout=12)
        if status != 200 or not html:
            continue
        clean = _clean_html_text(html)
        if len(clean) < 120:
            continue
        item = _extract_tuition_regex(clean, country, "")
        if item:
            item["university_id"] = u.get("university_id")
            item["university_name"] = name
            item["source_url"] = final_url
            return item, "REGEX_OK"
        if not fallback_text and _INTL_RE.search(clean) and re.search(r"\b(tuition|fees?|cost of attendance)\b", clean, re.I):
            fallback_text = clean
            fallback_url = final_url
        if len(visited) <= 3:
            for link in _extract_tuition_links(html, final_url, max_links=4):
                if link not in visited and link not in queue:
                    queue.append(link)

    if fallback_text and ollama_url:
        res_ai = _extract_tuition_ollama(ollama_url, model, "General Tuition (Annual)", name, country, "", fallback_text)
        if res_ai:
            res_ai["university_id"] = u.get("university_id")
            res_ai["university_name"] = name
            res_ai["source_url"] = fallback_url
            return res_ai, "OLLAMA_OK"

    return None, f"NO_VERIFIED_INTL_TUITION(pages={len(visited)})"


def run_uni_tuition(args: argparse.Namespace, secret: str, state: Dict[str, Any]) -> None:
    if args.only_unis:
        unis = json.loads(args.only_unis)
    else:
        tfile = TARGETS_DIR / "universities.json"
        if not tfile.exists():
            _log(f"[ERROR] Missing {tfile}. Export targets first.")
            return
        unis = json.loads(tfile.read_text(encoding="utf-8")).get("universities", [])

    country_filter = (args.country or "").strip().lower()
    done = set(state.get("uni_tuition_done") or [])
    processed = 0
    found = 0
    for u in unis:
        if not _matches_country(u.get("country"), country_filter):
            continue
        if args.limit and processed >= args.limit:
            break
        uid = str(u.get("university_id") or u.get("university_name") or "")
        if not args.force and uid in done:
            continue
        processed += 1
        item, reason = _scrape_one_uni_tuition(u, args.ollama_url, args.ollama_model)
        if item:
            found += 1
            _log(
                f"[UNI FEE OK] {item['university_name']} | {item['tuition_fee_currency']} "
                f"{item['annual_tuition_fee']} | {reason} | {item['source_url']}"
            )
            if not args.dry_run and args.export_csv:
                _append_csv_row(
                    args.export_csv,
                    {
                        "mode": "uni-tuition",
                        "country": u.get("country") or "",
                        "university_name": item.get("university_name") or "",
                        "city": u.get("city") or "",
                        "course_name": "University-Level Annual International Tuition",
                        "currency": item.get("tuition_fee_currency") or "",
                        "amount": item.get("annual_tuition_fee") or "",
                        "billing_unit": item.get("billing_unit") or "per_year",
                        "source_url": item.get("source_url") or "",
                        "tag": reason,
                    },
                )
        else:
            _log(f"[UNI FEE SKIP] {u.get('university_name')} | {reason}")
        if not args.dry_run and not args.only_unis:
            done.add(uid)
            state["uni_tuition_done"] = sorted(done)
            _save_state(state)
        if args.delay > 0:
            time.sleep(args.delay)
    _log(f"[UNI TUITION DONE] processed={processed} found={found}")


def main() -> int:
    _load_env_file()
    parser = argparse.ArgumentParser(description="RightFit standalone Windows overnight worker (zero n8n).")
    parser.add_argument("--mode", choices=["accommodation", "city-pbsa", "official-fees", "uni-tuition", "all", "usa-full"], default="all")
    parser.add_argument("--collector-url", default=os.environ.get("RIGHTFIT_API_BASE", "http://127.0.0.1:8787"))
    parser.add_argument("--ollama-url", default=os.environ.get("OLLAMA_BASE_URL", "http://100.108.167.89:11434"))
    parser.add_argument("--ollama-model", default=os.environ.get("OLLAMA_MODEL", "qwen2.5:3b"))
    parser.add_argument("--limit", type=int, default=0, help="Max items per mode (0 = all)")
    parser.add_argument("--delay", type=float, default=0.8, help="Delay seconds between targets")
    parser.add_argument("--dry-run", action="store_true", help="Log extracted data without posting or saving state")
    parser.add_argument("--force", action="store_true", help="Ignore resume state and re-check items")
    parser.add_argument("--country", default="", help="Optional exact country filter (e.g. 'United States')")
    parser.add_argument("--export-csv", default="", help="Optional CSV path to append every verified result row")
    parser.add_argument("--no-post", action="store_true", help="Save resume state and CSV locally without posting to collector/API")
    parser.add_argument("--only-unis", default="", help="JSON list of university objects for targeted test")
    parser.add_argument("--only-courses", default="", help="JSON list of course objects for targeted test")
    args = parser.parse_args()

    secret = (os.environ.get("RIGHTFIT_N8N_SECRET") or "").strip()
    state = _load_state()
    _log(
        f"Worker start mode={args.mode} country={args.country or 'ALL'} "
        f"collector={args.collector_url} ollama={args.ollama_url} "
        f"dry_run={args.dry_run} no_post={args.no_post} csv={args.export_csv or '-'}"
    )

    if args.mode == "usa-full":
        run_city_pbsa(args, secret, state)
        run_accommodation(args, secret, state)
        run_uni_tuition(args, secret, state)
        return 0

    if args.mode in ("accommodation", "all"):
        run_accommodation(args, secret, state)
    if args.mode in ("city-pbsa", "all"):
        run_city_pbsa(args, secret, state)
    if args.mode in ("official-fees", "all"):
        run_official_fees(args, secret, state)
    if args.mode == "uni-tuition":
        run_uni_tuition(args, secret, state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
