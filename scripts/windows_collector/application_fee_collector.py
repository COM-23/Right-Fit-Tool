#!/usr/bin/env python3
"""
RightFit Windows Official Application Fee Collector (stdlib only, resumable, proof-gated).

Reads targets/application_fee_targets.json, fetches official university admissions /
how-to-apply / application-fee pages, extracts strictly clause-grounded application fee
evidence (matching backend/app/services/fee_validator.py::validate_application_fee),
and writes verified JSONL evidence to data/outbox/application_fees.jsonl.

Safety rules:
- Never guesses or invents application fees; skips pages without same-clause proof.
- Never solves or bypasses CAPTCHAs / anti-bot gates (logs BLOCKED and skips).
- Only marks 0.0 when source explicitly states "no application fee", "free to apply",
  or "<currency> 0" in the same clause as "application fee".
- Resumable via data/application_fee_state.json; safe to stop and restart anytime.

Usage (Windows Command Prompt or Mac):
  python application_fee_collector.py --dry-run
  python application_fee_collector.py --limit 25
  python application_fee_collector.py --wave targets\\application_fee_targets.json
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTBOX_DIR = DATA_DIR / "outbox"
STATE_FILE = DATA_DIR / "application_fee_state.json"
OUTBOX_FILE = OUTBOX_DIR / "application_fees.jsonl"

APP_FEE_PATHS = (
    "/admissions/apply",
    "/how-to-apply",
    "/international/how-to-apply",
    "/study/how-to-apply",
    "/admissions/application-fee",
    "/admissions/graduate/apply",
    "/graduate/admissions/apply",
    "/postgraduate/apply",
    "/study/postgraduate/how-to-apply",
    "/apply",
    "/admissions",
)

APP_FEE_CAPS = {
    "GBP": 200.0,
    "EUR": 200.0,
    "USD": 250.0,
    "CAD": 250.0,
    "AUD": 250.0,
    "NZD": 250.0,
    "SGD": 250.0,
    "AED": 1000.0,
    "MYR": 1000.0,
    "CHF": 250.0,
    "INR": 15000.0,
}

CURR_PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = (
    ("GBP", re.compile(r"(?:£|GBP)\s*(\d+(?:\.\d{1,2})?)", re.I)),
    ("EUR", re.compile(r"(?:€|EUR)\s*(\d+(?:\.\d{1,2})?)", re.I)),
    ("AUD", re.compile(r"(?:A\$|AU\$|AUD\$?)\s*(\d+(?:\.\d{1,2})?)", re.I)),
    ("CAD", re.compile(r"(?:C\$|CA\$|CAD\$?)\s*(\d+(?:\.\d{1,2})?)", re.I)),
    ("NZD", re.compile(r"(?:NZ\$|NZD\$?)\s*(\d+(?:\.\d{1,2})?)", re.I)),
    ("SGD", re.compile(r"(?:S\$|SG\$|SGD\$?)\s*(\d+(?:\.\d{1,2})?)", re.I)),
    ("AED", re.compile(r"(?:AED|DHS\.?)\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)", re.I)),
    ("MYR", re.compile(r"(?:MYR|RM)\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)", re.I)),
    ("CHF", re.compile(r"(?:CHF)\s*(\d+(?:\.\d{1,2})?)", re.I)),
    ("INR", re.compile(r"(?:₹|INR|Rs\.?)\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)", re.I)),
    ("USD", re.compile(r"(?:US\$|USD\$?|\$)\s*(\d+(?:\.\d{1,2})?)", re.I)),
)

COUNTRY_DEFAULT_CURR = {
    "United Kingdom": "GBP",
    "Ireland": "EUR",
    "Germany": "EUR",
    "France": "EUR",
    "Italy": "EUR",
    "Spain": "EUR",
    "Netherlands": "EUR",
    "Finland": "EUR",
    "Malta": "EUR",
    "Austria": "EUR",
    "Australia": "AUD",
    "Canada": "CAD",
    "New Zealand": "NZD",
    "United States": "USD",
    "Singapore": "SGD",
    "Malaysia": "MYR",
    "United Arab Emirates": "AED",
    "Switzerland": "CHF",
    "India": "INR",
}

CLAUSE_SPLIT_RE = re.compile(r"[.;\n|]+")
ANTI_BOT_RX = re.compile(r"(captcha|cloudflare|verify you are human|access denied|attention required)", re.I)
NON_APP_FEE_MARKERS = ("deposit", "tuition deposit", "confirmation fee", "enrolment fee", "registration fee", "bench fee", "seat fee", "cas deposit")
FREE_APP_PHRASES = ("no application fee", "application is free", "free to apply", "do not charge an application fee", "no fee to apply")


def strip_html(raw_html: str) -> str:
    txt = re.sub(r"(?is)<(script|style|noscript).*?>.*?</\1>", " ", raw_html)
    txt = re.sub(r"(?i)</?(?:p|div|li|tr|br|h[1-6])[^>]*>", ". ", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html_lib.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def fetch_page(url: str, timeout: int = 12) -> Tuple[Optional[str], str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "RightFitEduBot/1.0 (+official-application-fee-verification)",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "text/html" not in ctype and "xhtml" not in ctype:
                return None, f"SKIP_CONTENT_TYPE:{ctype}"
            body = resp.read(2_000_000).decode("utf-8", errors="replace")
            if ANTI_BOT_RX.search(body[:8000]) and len(body) < 30000:
                return None, "BLOCKED_ANTI_BOT"
            return body, "OK"
    except urllib.error.HTTPError as e:
        if e.code in (403, 429, 503):
            return None, f"BLOCKED_HTTP_{e.code}"
        return None, f"HTTP_{e.code}"
    except Exception as e:
        return None, f"ERR_{type(e).__name__}"


def discover_app_fee_links(raw_html: str, base_url: str, domain: str) -> List[str]:
    found: List[str] = []
    seen = set()
    for m in re.finditer(r'href=["\']([^"\']+)["\']', raw_html, re.I):
        href = html_lib.unescape(m.group(1)).strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        full = urljoin(base_url, href)
        p = urlparse(full)
        if p.scheme not in ("http", "https"):
            continue
        if domain and domain.lower().lstrip("www.") not in (p.netloc or "").lower():
            continue
        path_low = (p.path or "").lower()
        if any(k in path_low for k in ("application-fee", "how-to-apply", "apply-now", "admissions", "postgraduate/apply", "graduate/apply")):
            clean = f"{p.scheme}://{p.netloc}{p.path}"
            if clean not in seen:
                seen.add(clean)
                found.append(clean)
        if len(found) >= 6:
            break
    return found


def extract_app_fee_evidence(text: str, url: str, country: str) -> Optional[Dict[str, Any]]:
    pref_curr = COUNTRY_DEFAULT_CURR.get(country, "")
    now_iso = datetime.now(timezone.utc).isoformat()
    positive_hits: List[Dict[str, Any]] = []
    zero_hit: Optional[Dict[str, Any]] = None

    for clause in CLAUSE_SPLIT_RE.split(text):
        cl = clause.strip()
        if len(cl) < 12 or len(cl) > 600:
            continue
        cl_low = cl.lower()
        has_app_fee = ("application fee" in cl_low or "application fees" in cl_low or "fee to apply" in cl_low)
        has_free_phrase = any(ph in cl_low for ph in FREE_APP_PHRASES)
        if not has_app_fee and not has_free_phrase:
            continue
        if any(nm in cl_low for nm in NON_APP_FEE_MARKERS) and "application fee" not in cl_low:
            continue

        # Check explicit positive currency amounts in same clause
        matched_pos = False
        for curr, rx in CURR_PATTERNS:
            if curr == "USD" and pref_curr not in ("", "USD") and "$" in cl:
                # Avoid mislabeling A$/C$/NZ$/S$ bare '$' as USD on non-US sites
                curr_use = pref_curr if pref_curr in ("AUD", "CAD", "NZD", "SGD") else curr
            else:
                curr_use = curr
            if pref_curr and curr_use != pref_curr:
                continue
            cap = APP_FEE_CAPS.get(curr_use, 250.0)
            for m in rx.finditer(cl):
                amt = float(m.group(1).replace(",", ""))
                if amt == 0.0:
                    if zero_hit is None:
                        zero_hit = {
                            "application_fee_amount": 0.0,
                            "application_fee_currency": curr_use,
                            "is_confirmed_free": True,
                            "source_url": url,
                            "quote_snippet": cl[:420],
                            "checked_at": now_iso,
                        }
                elif 5.0 <= amt <= cap:
                    matched_pos = True
                    positive_hits.append({
                        "application_fee_amount": amt,
                        "application_fee_currency": curr_use,
                        "is_confirmed_free": False,
                        "source_url": url,
                        "quote_snippet": cl[:420],
                        "checked_at": now_iso,
                    })
                    break
            if matched_pos:
                break

        if not matched_pos and has_free_phrase and zero_hit is None:
            zero_hit = {
                "application_fee_amount": 0.0,
                "application_fee_currency": pref_curr or "USD",
                "is_confirmed_free": True,
                "source_url": url,
                "quote_snippet": cl[:420],
                "checked_at": now_iso,
            }

    if positive_hits:
        return positive_hits[0]
    return zero_hit


def load_state() -> Dict[str, Any]:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"processed": {}}


def save_state(state: Dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    os.replace(tmp, STATE_FILE)


def append_outbox(record: Dict[str, Any]) -> None:
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    with OUTBOX_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="RightFit resumable official application-fee collector.")
    parser.add_argument("--wave", default="targets/application_fee_targets.json", help="Path to targets JSON.")
    parser.add_argument("--limit", type=int, default=0, help="Max universities to process (0 = all pending).")
    parser.add_argument("--dry-run", action="store_true", help="Inspect targets without network requests.")
    parser.add_argument("--delay", type=float, default=1.0, help="Polite delay seconds between requests.")
    args = parser.parse_args()

    wave_path = Path(args.wave)
    if not wave_path.is_absolute():
        wave_path = BASE_DIR / wave_path
    if not wave_path.exists():
        print(f"[FATAL] Target file not found: {wave_path}", file=sys.stderr)
        sys.exit(1)

    wave_data = json.loads(wave_path.read_text(encoding="utf-8"))
    targets: List[Dict[str, Any]] = wave_data.get("targets") or []
    state = load_state()
    done_map: Dict[str, Any] = state.setdefault("processed", {})

    pending = [t for t in targets if t["id"] not in done_map]
    if args.limit > 0:
        pending = pending[: args.limit]

    print(f"Wave: {wave_path.name} | Total targets: {len(targets)} | Pending this run: {len(pending)}")
    if args.dry_run:
        for t in pending[:15]:
            print(
                f"  [DRY-RUN] QS={str(t.get('qs_ranking') or '-'):>4s} | {t['name']} ({t['country']}) "
                f"| status={t.get('priority_group')} | courses={t.get('total_courses')} | {t.get('official_website') or 'NO_URL'}"
            )
        return

    found_cnt = 0
    blocked_cnt = 0
    no_hit_cnt = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    for idx, t in enumerate(pending, 1):
        uid = t["id"]
        name = t["name"]
        country = t.get("country") or ""
        site = (t.get("official_website") or "").strip().rstrip("/")
        if not site:
            done_map[uid] = {"status": "NO_WEBSITE", "checked_at": now_iso}
            no_hit_cnt += 1
            save_state(state)
            continue

        if not site.startswith(("http://", "https://")):
            site = "https://" + site
        domain = urlparse(site).netloc

        urls_to_try: List[str] = []
        if t.get("sample_course_url"):
            urls_to_try.append(t["sample_course_url"])
        home_html, home_status = fetch_page(site)
        if home_html:
            urls_to_try.extend(discover_app_fee_links(home_html, site, domain))
        elif home_status.startswith("BLOCKED"):
            done_map[uid] = {"status": home_status, "checked_at": now_iso}
            blocked_cnt += 1
            print(f"[{idx}/{len(pending)}] [BLOCKED] {name} -> {home_status}")
            save_state(state)
            time.sleep(args.delay)
            continue

        for pth in APP_FEE_PATHS:
            u = site + pth
            if u not in urls_to_try:
                urls_to_try.append(u)

        evidence = None
        last_status = home_status
        seen_urls = set()
        for url in urls_to_try[:8]:
            if url in seen_urls:
                continue
            seen_urls.add(url)
            raw_html, status = fetch_page(url)
            last_status = status
            if raw_html:
                ev = extract_app_fee_evidence(strip_html(raw_html), url, country)
                if ev:
                    evidence = ev
                    break
            elif status.startswith("BLOCKED"):
                blocked_cnt += 1
                break
            time.sleep(args.delay * 0.5)

        if evidence:
            rec = {
                "university_id": uid,
                "university_name": name,
                "country": country,
                "qs_ranking": t.get("qs_ranking"),
                **evidence,
            }
            append_outbox(rec)
            done_map[uid] = {"status": "VERIFIED", "amount": evidence["application_fee_amount"], "currency": evidence["application_fee_currency"], "source_url": evidence["source_url"], "checked_at": now_iso}
            found_cnt += 1
            print(f"[{idx}/{len(pending)}] [VERIFIED] {name} -> {evidence['application_fee_currency']} {evidence['application_fee_amount']} ({evidence['source_url']})")
        else:
            done_map[uid] = {"status": f"NO_EVIDENCE:{last_status}", "checked_at": now_iso}
            no_hit_cnt += 1
            print(f"[{idx}/{len(pending)}] [SKIP] {name} ({last_status})")
        save_state(state)
        time.sleep(args.delay)

    print(f"Done. Verified: {found_cnt} | Skipped/No Evidence: {no_hit_cnt} | Blocked: {blocked_cnt} | Outbox: {OUTBOX_FILE}")


if __name__ == "__main__":
    main()
