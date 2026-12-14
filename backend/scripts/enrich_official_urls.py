#!/usr/bin/env python3
"""
Enrich universities.official_website and fallback courses.source_url in rightfit.db
with real official university URLs using:
1) Research Organization Registry (ROR) official API (https://api.ror.org/v2/organizations)
2) OpenAlex Institutions API (https://api.openalex.org/institutions) fallback
Also normalizes subdomain-only portals (e.g. online.liverpool.ac.uk, hub.ucd.ie) to main university portals.
"""
import asyncio
import re
import sqlite3
from pathlib import Path
from typing import Optional
from urllib.parse import quote_plus, urlparse

import httpx

DB_PATH = Path(__file__).resolve().parents[2] / "rightfit.db"

BRANCH_MARKERS = ("dubai", "singapore", "mumbai", "bengaluru", "gift city", "toronto", "vancouver", "ras al khaimah", "london", "malaysia", "mauritius", "(into)", "(navitas)", "(kaplan)", "(study group)", "(oxford international")


def clean_uni_query(name: str) -> str:
    s = (name or "").strip()
    if s.lower().startswith("cu ("):
        return "Coventry University"
    if "international college dundee" in s.lower():
        return "University of Dundee"
    if "the college, swansea university" in s.lower():
        return "Swansea University"
    s = re.sub(r"^\([^)]+\)\s*", "", s).strip()
    s = re.sub(r"\([^)]+\)", "", s).strip()
    s = s.split(" through ")[0].split(" - ")[0].split(",")[0].strip()
    return s


def norm_tokens(text: str) -> set:
    stop = {"university", "of", "the", "and", "in", "at", "for", "college", "institute", "school", "technology", "campus", "ibc", "india"}
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) > 2 and t not in stop}


def is_branch_or_pathway(name: str) -> bool:
    low = (name or "").lower()
    return any(m in low for m in BRANCH_MARKERS)


def pick_best_ror_url(uni_name: str, country: str, items: list) -> Optional[str]:
    q_clean = clean_uni_query(uni_name)
    q_toks = norm_tokens(q_clean)
    c_low = (country or "").strip().lower()
    allow_any_country = is_branch_or_pathway(uni_name)

    for item in items[:6]:
        locs = item.get("locations") or []
        item_countries = {
            ((loc.get("geonames_details") or {}).get("country_name") or "").strip().lower()
            for loc in locs
        }
        if not allow_any_country and c_low and item_countries and c_low not in item_countries:
            continue

        names = [n.get("value", "") for n in (item.get("names") or []) if n.get("value")]
        matched = False
        for nm in names:
            if nm.lower().strip() == q_clean.lower().strip():
                matched = True
                break
            n_toks = norm_tokens(nm)
            if q_toks and n_toks and len(q_toks & n_toks) >= max(1, min(len(q_toks), len(n_toks))):
                matched = True
                break
        if not matched:
            continue

        for link in item.get("links") or []:
            if link.get("type") == "website" and str(link.get("value", "")).startswith("http"):
                url = str(link["value"]).strip()
                if url.startswith("http://"):
                    url = "https://" + url[7:]
                return url
    return None


def pick_best_openalex_url(uni_name: str, results: list) -> Optional[str]:
    q_clean = clean_uni_query(uni_name)
    q_toks = norm_tokens(q_clean)
    for item in results[:5]:
        disp = (item.get("display_name") or "").strip()
        hp = (item.get("homepage_url") or "").strip()
        if not hp.startswith("http"):
            continue
        n_toks = norm_tokens(disp)
        if disp.lower() == q_clean.lower() or (q_toks and n_toks and len(q_toks & n_toks) >= max(1, min(len(q_toks), len(n_toks)))):
            if hp.startswith("http://"):
                hp = "https://" + hp[7:]
            return hp
    return None


async def main() -> None:
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()

    # Target both remaining learnoverseas universities AND subdomain-only portals (online.*, hub.*)
    pending = cur.execute(
        """
        SELECT id, name, country, official_website
        FROM universities
        WHERE official_website LIKE '%learnoverseas%'
           OR official_website LIKE 'https://online.%'
           OR official_website LIKE 'https://hub.%'
        ORDER BY qs_ranking ASC NULLS LAST, name ASC
        """
    ).fetchall()
    print(f"Resolving {len(pending)} universities via ROR + OpenAlex...")

    sem = asyncio.Semaphore(10)
    resolved_ror = 0
    resolved_oa = 0

    async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
        async def lookup(uid: str, name: str, country: str, old_url: str):
            nonlocal resolved_ror, resolved_oa
            q = clean_uni_query(name)
            if not q:
                return None
            async with sem:
                try:
                    r = await client.get(f"https://api.ror.org/v2/organizations?query={quote_plus(q)}")
                    if r.status_code == 200:
                        url = pick_best_ror_url(name, country, r.json().get("items") or [])
                        if url:
                            resolved_ror += 1
                            return (uid, url, old_url)
                except Exception:
                    pass
                try:
                    r2 = await client.get(f"https://api.openalex.org/institutions?search={quote_plus(q)}&per-page=5")
                    if r2.status_code == 200:
                        url = pick_best_openalex_url(name, r2.json().get("results") or [])
                        if url:
                            resolved_oa += 1
                            return (uid, url, old_url)
                except Exception:
                    pass
            return None

        results = await asyncio.gather(*(lookup(uid, name, country, old_url) for uid, name, country, old_url in pending))

    updated_unis = 0
    for item in results:
        if item:
            uid, url, old_url = item
            cur.execute("UPDATE universities SET official_website = ? WHERE id = ?", (url, uid))
            # If courses under this uni only had learnoverseas or the old subdomain root, upgrade to real portal
            if "learnoverseas" in (old_url or "").lower():
                cur.execute(
                    "UPDATE courses SET source_url = ? WHERE university_id = ? AND source_url LIKE '%learnoverseas%'",
                    (url, uid),
                )
            else:
                cur.execute(
                    "UPDATE courses SET source_url = ? WHERE university_id = ? AND source_url = ?",
                    (url, uid, old_url),
                )
            updated_unis += 1

    conn.commit()
    rem_unis = cur.execute("SELECT COUNT(*) FROM universities WHERE official_website LIKE '%learnoverseas%'").fetchone()[0]
    rem_courses = cur.execute("SELECT COUNT(*) FROM courses WHERE source_url LIKE '%learnoverseas%'").fetchone()[0]
    conn.close()
    print(f"Updated {updated_unis} universities (ROR: {resolved_ror}, OpenAlex: {resolved_oa})")
    print(f"Remaining learnoverseas -> universities: {rem_unis}, courses: {rem_courses}")


if __name__ == "__main__":
    asyncio.run(main())
