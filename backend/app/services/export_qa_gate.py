"""
Pre-Export QA Gate, Audit Log Persistence, and LLM Tamper Guard.

Enforces hard deterministic invariants before any student-facing PDF renders:
  - Zero duplicate canonical institutions (collapses aliases & multi-campus dupes)
  - Zero blank loan/budget labels
  - Zero missing FX rates
  - Zero leaked scraper tags (ILEP:, 120 ECTS, APS required)
  - Zero passed final deadlines
  - Zero unverified/quarantined rows in student PDFs

Also locks numeric/tier/deadline fields when passing rows to Qwen / Phi-4.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import text

from app.services.domain_taxonomy import DomainTaxonomy


class ExportBlockedError(RuntimeError):
    def __init__(self, violations: List[str]) -> None:
        self.violations = violations
        super().__init__(
            f"PDF export blocked ({len(violations)} violations): " + "; ".join(violations[:10])
        )


class LLMTamperError(RuntimeError):
    pass


LOCKED_LLM_FIELDS = (
    "program_id",
    "tier",
    "status",
    "annual_tuition_local",
    "yr1_total_inr",
    "full_program_total_inr",
    "yr1_loan_inr",
    "full_program_loan_inr",
    "loan_label",
    "fx_rate_used",
    "fx_date",
    "priority_deadline",
    "final_deadline",
)

_LEAKED_TAG_RX = re.compile(
    r"(\(\s*ILEP\s*:|\|\s*\d+\s*ECTS|\(\s*APS\s+required\s*\))",
    re.I,
)

_BLOCKED_EXPORT_STATUSES = frozenset({"QUARANTINED", "REJECTED"})


def ensure_export_audit_tables_sync(sync_conn) -> None:
    """Idempotently creates export_audit_log and institution_aliases tables."""
    sync_conn.execute(text("""
        CREATE TABLE IF NOT EXISTS export_audit_log (
            export_id TEXT PRIMARY KEY,
            student_ref TEXT NOT NULL,
            as_of_date TEXT NOT NULL,
            unique_institutions INTEGER NOT NULL,
            total_programs INTEGER NOT NULL,
            passed_gate INTEGER NOT NULL,
            violations_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """))
    sync_conn.execute(text("""
        CREATE TABLE IF NOT EXISTS institution_aliases (
            normalized_alias TEXT PRIMARY KEY,
            canonical_key TEXT NOT NULL
        )
    """))


def assert_export_ready(
    student_ref: str,
    records: List[Dict[str, Any]],
    as_of: Optional[date] = None,
    sync_conn=None,
) -> None:
    """
    Validates finalized PDF export rows before rendering PDF bytes.
    Raises ExportBlockedError on any invariant breach and logs every check
    with a unique UUID export_id (prevents same-day PK collisions).
    """
    today_s = (as_of or date.today()).isoformat()
    violations: List[str] = []
    seen_inst: set[str] = set()

    for r in records:
        pid = str(r.get("program_id") or r.get("course_id") or "unknown")
        vstat = str(r.get("verification_status") or "").upper()
        if vstat in _BLOCKED_EXPORT_STATUSES:
            violations.append(f"{pid}: blocked verification_status={vstat}")
        inst_key = DomainTaxonomy.canonicalize_university(str(r.get("university_name") or ""))
        if inst_key in seen_inst:
            violations.append(f"{pid}: duplicate canonical institution '{inst_key}'")
        seen_inst.add(inst_key)
        loan_lbl = str(r.get("loan_label") or "").strip()
        if not loan_lbl:
            violations.append(f"{pid}: blank loan_label")
        title = str(r.get("program_title") or "")
        if _LEAKED_TAG_RX.search(title):
            violations.append(f"{pid}: leaked scraper tag in '{title}'")
        fx = float(r.get("fx_rate_used") or 0.0)
        if fx <= 0.0:
            violations.append(f"{pid}: missing fx_rate_used")
        fd = str(r.get("final_deadline") or "").strip()
        if fd and re.match(r"^\d{4}-\d{2}-\d{2}$", fd) and fd < today_s:
            violations.append(f"{pid}: passed final_deadline {fd}")

    if sync_conn is not None:
        ensure_export_audit_tables_sync(sync_conn)
        export_id = f"exp_{student_ref}_{today_s}_{uuid.uuid4().hex[:8]}"
        sync_conn.execute(
            text("""
                INSERT INTO export_audit_log
                (export_id, student_ref, as_of_date, unique_institutions, total_programs, passed_gate, violations_json, created_at)
                VALUES (:eid, :sref, :asof, :nuniq, :ntot, :ok, :viol, :ts)
            """),
            {
                "eid": export_id,
                "sref": str(student_ref),
                "asof": today_s,
                "nuniq": len(seen_inst),
                "ntot": len(records),
                "ok": 0 if violations else 1,
                "viol": json.dumps(violations),
                "ts": datetime.now(timezone.utc).isoformat(),
            },
        )

    if violations:
        raise ExportBlockedError(violations)


def build_llm_payload(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Returns read-only locked rows for Qwen/Phi-4. Model may only write `llm_rationale`."""
    out: List[Dict[str, Any]] = []
    for r in rows:
        item = {k: r.get(k) for k in LOCKED_LLM_FIELDS}
        item["program_title"] = r.get("program_title", "")
        item["flags"] = list(r.get("flags") or [])
        out.append(item)
    return out


def merge_and_verify_llm_output(
    rows: List[Dict[str, Any]],
    llm_rows: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Rejects any LLM output attempting to mutate a locked numeric, tier, or deadline field."""
    by_id = {str(lr.get("program_id")): lr for lr in (llm_rows or []) if lr.get("program_id")}
    for r in rows:
        pid = str(r.get("program_id") or "")
        lr = by_id.get(pid)
        if not lr:
            continue
        for k in LOCKED_LLM_FIELDS:
            if k in lr and lr[k] != r.get(k):
                raise LLMTamperError(
                    f"LLM attempted to mutate locked field '{k}' on {pid}: "
                    f"{r.get(k)!r} -> {lr[k]!r}"
                )
        txt = lr.get("llm_rationale")
        if isinstance(txt, str) and txt.strip():
            r["llm_rationale"] = txt.strip()[:500]
    return rows
