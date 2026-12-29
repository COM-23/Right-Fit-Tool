#!/usr/bin/env python3
"""
Mac-side Pull & Replay Client for RightFit Windows Outbox Collector.

Zero external dependencies (Python 3 stdlib only).
1. Incrementally pulls new JSONL records from the Windows collector over Tailscale.
2. Replays each batch into the local Mac FastAPI ingest endpoints so all
   validators (fee_validator.py, should_stage_living_diff) run locally.
3. Advances the local cursor ONLY after the Mac returns HTTP 2xx.
4. Optionally pushes fresh university/city target snapshots from rightfit.db
   to the Windows collector so Windows runs autonomously while the Mac sleeps.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import ProxyHandler, Request, build_opener

_DIRECT_OPENER = build_opener(ProxyHandler({}))

DEFAULT_STATE_FILE = Path.home() / ".rightfit_windows_pull_state.json"
DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "rightfit.db"

QUEUE_TO_MAC_PATH: Dict[str, str] = {
    "official_fees": "/api/v1/universities/n8n-ingest",
    "university_accommodation": "/api/v1/universities/n8n-accommodation-ingest",
    "city_pbsa": "/api/v1/settings/city-living-benchmarks/ingest",
}


def _http_json(
    method: str,
    url: str,
    secret: str = "",
    payload: Any = None,
    timeout: int = 30,
) -> Dict[str, Any]:
    headers = {"Accept": "application/json"}
    if secret:
        headers["X-N8N-Secret"] = secret
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = Request(url, data=data, headers=headers, method=method)
    with _DIRECT_OPENER.open(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def _load_state(path: Path) -> Dict[str, int]:
    if not path.exists():
        return {q: 0 for q in QUEUE_TO_MAC_PATH}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return {q: int(raw.get(q, 0)) for q in QUEUE_TO_MAC_PATH}
    except Exception:
        return {q: 0 for q in QUEUE_TO_MAC_PATH}


def _save_state(path: Path, state: Dict[str, int]) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp.replace(path)


def _export_targets_from_db(db_path: Path, exclude_usa: bool = True) -> Dict[str, Any]:
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    try:
        uni_rows = con.execute(
            """
            SELECT id AS university_id, name AS university_name, country, city, official_website
            FROM universities
            WHERE official_website IS NOT NULL
              AND official_website LIKE 'http%'
              AND lower(official_website) NOT LIKE '%learnoverseas.com%'
              AND lower(official_website) NOT LIKE '%oncampus.global%'
              AND lower(coalesce(country, '')) NOT LIKE '%search and selection%'
            ORDER BY qs_ranking IS NULL, qs_ranking ASC
            """
        ).fetchall()
        universities = [dict(r) for r in uni_rows]

        city_rows = con.execute(
            """
            SELECT country, city, COUNT(*) AS universities_count
            FROM universities
            WHERE country IS NOT NULL AND city IS NOT NULL
              AND trim(country) != '' AND trim(city) != ''
              AND lower(trim(city)) != lower(trim(country))
              AND lower(trim(city)) NOT IN ('online', 'remote', 'distance', 'main campus', 'central')
            GROUP BY country, city
            ORDER BY universities_count DESC
            """
        ).fetchall()
        cities = [dict(r) for r in city_rows]

        # Export clean deep course-specific official URLs for official-fees mode (QS-ranked first)
        raw_courses = con.execute(
            """
            SELECT c.program_id, u.name AS university_name, u.country,
                   c.course_name, c.annual_tuition_fee, c.tuition_fee_currency,
                   c.source_url, u.qs_ranking
            FROM courses c
            JOIN universities u ON c.university_id = u.id
            WHERE c.source_url LIKE 'http%'
              AND lower(c.source_url) NOT LIKE '%learnoverseas.com%'
              AND lower(c.source_url) NOT LIKE '%oncampus.global%'
              AND lower(c.source_url) NOT LIKE '%exeterisc.com%'
              AND lower(c.source_url) NOT LIKE '%on.abdn.ac.uk%'
            ORDER BY u.qs_ranking IS NULL, u.qs_ranking ASC
            """
        ).fetchall()
        bad_paths = (
            "/phd-opportunities/",
            "/short-courses/",
            "/cpd/",
            "/online-courses/",
            "international-foundation-pathways",
            "/about-us",
            "/about/",
            "hospitals.",
            "/online-llm",
            "henley.ac.uk/study/corporate",
        )
        deep = []
        url_counts: Dict[str, int] = {}
        for r in raw_courses:
            d = dict(r)
            surl = str(d.get("source_url") or "").strip()
            low = surl.lower()
            if any(bp in low for bp in bad_paths):
                continue
            if len(urlparse(surl).path.strip("/")) <= 3:
                continue
            deep.append(d)
            url_counts[surl] = url_counts.get(surl, 0) + 1
        courses = [d for d in deep if url_counts.get(str(d.get("source_url") or "").strip(), 0) <= 3]

        def _keep_country(row: Dict[str, Any]) -> bool:
            if not exclude_usa:
                return True
            return str(row.get("country") or "").strip().lower() != "united states"

        return {
            "universities": {"universities": [r for r in universities if _keep_country(r)]},
            "cities": {"cities": [r for r in cities if _keep_country(r)]},
            "courses": {"courses": [r for r in courses if _keep_country(r)]},
        }
    finally:
        con.close()


def push_targets(windows_url: str, secret: str, db_path: Path, dry_run: bool, exclude_usa: bool = True) -> int:
    snapshots = _export_targets_from_db(db_path, exclude_usa=exclude_usa)
    for tname, body in snapshots.items():
        count = len(body.get(tname, []))
        if dry_run:
            print(f"[DRY-RUN] Would push {count} rows to {windows_url}/targets/{tname}")
            continue
        res = _http_json("POST", f"{windows_url}/targets/{tname}", secret=secret, payload=body, timeout=60)
        print(f"[TARGETS] Pushed {count} {tname} rows -> {res.get('status')}")
    return 0


def pull_and_replay(
    windows_url: str,
    mac_url: str,
    secret: str,
    state_file: Path,
    batch_size: int,
    dry_run: bool,
) -> int:
    state = _load_state(state_file)
    total_replayed = 0
    errors = 0

    for queue_name, mac_path in QUEUE_TO_MAC_PATH.items():
        offset = int(state.get(queue_name, 0))
        queue_replayed = 0
        while True:
            qs = urlencode({"queue": queue_name, "offset": offset, "limit": batch_size})
            try:
                pulled = _http_json("GET", f"{windows_url}/outbox/pull?{qs}", secret=secret, timeout=30)
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                print(f"[ERROR] Failed pulling {queue_name} from {windows_url}: {exc}", file=sys.stderr)
                errors += 1
                break

            records = pulled.get("records") or []
            if not records:
                print(f"[{queue_name}] Up to date (cursor={offset}/{pulled.get('total', offset)})")
                break

            items: List[Dict[str, Any]] = [
                r["item"] for r in records if isinstance(r, dict) and isinstance(r.get("item"), dict)
            ]
            next_offset = int(pulled.get("next_offset", offset + len(records)))

            if dry_run:
                print(f"[DRY-RUN] [{queue_name}] Would replay {len(items)} items (offset {offset} -> {next_offset})")
                offset = next_offset
                queue_replayed += len(items)
                if not pulled.get("has_more"):
                    break
                continue

            if items:
                try:
                    resp = _http_json(
                        "POST",
                        f"{mac_url}{mac_path}",
                        secret=secret,
                        payload={"items": items},
                        timeout=120,
                    )
                    print(
                        f"[{queue_name}] Replayed {len(items)} items (offset {offset} -> {next_offset}) | mac={resp}"
                    )
                except (HTTPError, URLError, TimeoutError, OSError) as exc:
                    print(
                        f"[ERROR] Mac ingest failed for {queue_name} at offset {offset} (cursor NOT advanced): {exc}",
                        file=sys.stderr,
                    )
                    errors += 1
                    break

            offset = next_offset
            queue_replayed += len(items)
            state[queue_name] = offset
            _save_state(state_file, state)

            if not pulled.get("has_more"):
                break

        total_replayed += queue_replayed

    print(f"Done. Total replayed: {total_replayed} | Errors: {errors}")
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Pull staged n8n batches from Windows collector into Mac RightFit API.")
    parser.add_argument(
        "--windows-url",
        default=os.environ.get("WINDOWS_COLLECTOR_URL", "").strip(),
        help="Windows collector URL, e.g. http://100.x.y.z:8787",
    )
    parser.add_argument(
        "--mac-url",
        default=os.environ.get("RIGHTFIT_API_BASE", "http://127.0.0.1:8000").strip(),
        help="Local Mac FastAPI URL (default: http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--secret",
        default=os.environ.get("RIGHTFIT_N8N_SECRET", "").strip(),
        help="Shared X-N8N-Secret header value",
    )
    parser.add_argument("--state-file", default=str(DEFAULT_STATE_FILE), help="Cursor JSON path")
    parser.add_argument("--batch-size", type=int, default=100, help="Items per pull/replay batch")
    parser.add_argument("--push-targets", action="store_true", help="Also push university & city targets from rightfit.db")
    parser.add_argument("--include-usa", action="store_true", help="Include United States targets (default: excluded so USA stays Mac-only)")
    parser.add_argument("--db-path", default=str(DEFAULT_DB_PATH), help="Path to local rightfit.db")
    parser.add_argument("--dry-run", action="store_true", help="Inspect without writing to Mac API or advancing cursor")
    args = parser.parse_args()

    win_url = args.windows_url.rstrip("/")
    mac_url = args.mac_url.rstrip("/")
    if not win_url:
        print("Error: pass --windows-url http://<windows-tailscale-ip>:8787 (or set WINDOWS_COLLECTOR_URL).", file=sys.stderr)
        return 2

    rc = 0
    if args.push_targets:
        rc = push_targets(win_url, args.secret, Path(args.db_path), args.dry_run, exclude_usa=not args.include_usa)
        if rc != 0:
            return rc

    return pull_and_replay(win_url, mac_url, args.secret, Path(args.state_file), args.batch_size, args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
