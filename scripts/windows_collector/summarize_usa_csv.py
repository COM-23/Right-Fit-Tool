#!/usr/bin/env python3
"""
Builds a clean plain-text summary of scripts/windows_collector/data_usa/usa_manager_report.csv
and optionally sends it via SMTP when SMTP_* env vars are configured.

Usage:
  python3 scripts/windows_collector/summarize_usa_csv.py
  python3 scripts/windows_collector/summarize_usa_csv.py --to you@company.com
"""

from __future__ import annotations

import argparse
import csv
import os
import smtplib
import ssl
from collections import Counter
from email.message import EmailMessage
from pathlib import Path

DEFAULT_CSV = Path(__file__).resolve().parent / "data_usa" / "usa_manager_report.csv"


def build_summary(csv_path: Path) -> str:
    if not csv_path.exists() or csv_path.stat().st_size == 0:
        return f"No verified rows found yet in {csv_path}"
    with csv_path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    counts = Counter(r.get("mode", "unknown") for r in rows)
    lines = [
        "RightFit USA Scraping Report",
        f"CSV: {csv_path}",
        f"Total verified rows: {len(rows)}",
        f"  - City PBSA living costs: {counts.get('city-pbsa', 0)}",
        f"  - University accommodation: {counts.get('accommodation', 0)}",
        f"  - University-level tuition: {counts.get('uni-tuition', 0)}",
        "",
        "Sample verified rows:",
    ]
    for r in rows[:20]:
        label = r.get("university_name") or r.get("city") or "Unknown"
        lines.append(
            f"  [{r.get('mode')}] {label} | {r.get('currency')} {r.get('amount')} "
            f"{r.get('billing_unit')} | {r.get('tag')} | {r.get('source_url')}"
        )
    if len(rows) > 20:
        lines.append(f"  ... and {len(rows) - 20} more rows in the attached CSV.")
    return "\n".join(lines)


def send_smtp(to_addr: str, subject: str, body: str, csv_path: Path) -> None:
    host = (os.environ.get("SMTP_HOST") or "").strip()
    port = int(os.environ.get("SMTP_PORT") or "587")
    user = (os.environ.get("SMTP_USER") or "").strip()
    password = os.environ.get("SMTP_PASS") or ""
    sender = (os.environ.get("SMTP_FROM") or user).strip()
    if not (host and user and password and sender):
        raise RuntimeError("Missing SMTP_HOST / SMTP_USER / SMTP_PASS env vars.")

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)
    if csv_path.exists() and csv_path.stat().st_size > 0:
        msg.add_attachment(
            csv_path.read_bytes(),
            maintype="text",
            subtype="csv",
            filename=csv_path.name,
        )
    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=ctx, timeout=30) as srv:
            srv.login(user, password)
            srv.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as srv:
            srv.starttls(context=ctx)
            srv.login(user, password)
            srv.send_message(msg)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default=str(DEFAULT_CSV))
    parser.add_argument("--to", default="")
    parser.add_argument("--subject", default="RightFit USA Data Scraping Report")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    body = build_summary(csv_path)
    print(body)
    if args.to:
        send_smtp(args.to, args.subject, body, csv_path)
        print(f"\n[EMAIL SENT] -> {args.to}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
