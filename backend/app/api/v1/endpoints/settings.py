import os
import re
import json
import time
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Body, Depends, Header, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.models.user import User
from app.models.student import Student
from app.models.university import Course, University
from app.api.deps import get_current_user

router = APIRouter()

SETTINGS_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../data/system_settings.json"))

DEFAULT_SETTINGS = {
    "fiduciary_rules": {
        "tier1_cutoff_percentage": 65.0,
        "pathway_trigger_percentage": 60.0,
        "german_max_backlogs": 2,
        "min_ielts_standard": 6.0,
        "min_ielts_subscore": 5.5,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "updated_by": "System Administrator"
    },
    "branch_compliance": {
        "branch_name": "Learn Overseas",
        "branch_code": "560020",
        "state_jurisdiction": "Karnataka, India",
        "lead_compliance_officer": "Priya Sharma (Senior Advisor)",
        "official_email": "blr.central@learnoverseas.com",
        "phone": "+91 80 4567 8900",
        "dpdp_status": "Fully Enforced",
        "ukvi_status": "Verified",
        "fiduciary_gate_status": "Active HITL"
    },
    "ai_engine": {
        "enabled": True,
        "endpoint": "http://127.0.0.1:11434",
        "model": "qwen2.5:3b",
        "temperature": 0.15,
        "max_tokens": 512,
        "status": "ONLINE",
        "last_updated": datetime.now(timezone.utc).isoformat()
    },
    "n8n_workflow": {
        "enabled": True,
        "mode": "builtin",
        "webhook_url": "",
        "auth_secret": "",
        "batch_limit": 5,
        "last_sync_at": None,
        "last_sync_summary": "Ready (Built-in Mode)"
    },
    "support_portal": {
        "url": "https://it.learnoverseas.co.in",
        "email": "it.support@learnoverseas.co.in",
        "helpline": "+91 80 4567 8900 (Ext. 404)",
        "desk_name": "Bangalore Central IT Desk",
        "sla": "< 2 Hours Resolution",
        "status": "ONLINE",
        "last_updated": datetime.now(timezone.utc).isoformat()
    },
    "rbac_matrix": [
        {
            "capability": "New Student Intake & Profiling",
            "super_admin": "Full Access",
            "branch_manager": "Full Access",
            "senior_counsellor": "Full Access",
            "admissions_officer": "Full Access"
        },
        {
            "capability": "What-If Dynamic Profile Tuning",
            "super_admin": "Full Access",
            "branch_manager": "Full Access",
            "senior_counsellor": "Full Access",
            "admissions_officer": "Full Access"
        },
        {
            "capability": "Plan Certification & Counsellor Sign-Off",
            "super_admin": "Authorize",
            "branch_manager": "Authorize",
            "senior_counsellor": "Authorize",
            "admissions_officer": "Review Only"
        },
        {
            "capability": "Official Study-Abroad PDF Export",
            "super_admin": "Certified",
            "branch_manager": "Certified",
            "senior_counsellor": "Certified",
            "admissions_officer": "Draft Watermark"
        },
        {
            "capability": "Staff Account Creation & Role Deletion",
            "super_admin": "Unrestricted",
            "branch_manager": "Branch Only",
            "senior_counsellor": "Restricted",
            "admissions_officer": "Restricted"
        }
    ]
}

START_TIME = time.time()


def load_settings() -> Dict[str, Any]:
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return DEFAULT_SETTINGS.copy()
    return DEFAULT_SETTINGS.copy()


def save_settings(data: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class FiduciaryRulesPayload(BaseModel):
    tier1_cutoff_percentage: float = 65.0
    pathway_trigger_percentage: float = 60.0
    german_max_backlogs: int = 2
    min_ielts_standard: float = 6.0
    min_ielts_subscore: float = 5.5


class BranchCompliancePayload(BaseModel):
    branch_name: str
    branch_code: str
    state_jurisdiction: str
    lead_compliance_officer: str
    official_email: Optional[str] = "blr.central@learnoverseas.com"
    phone: Optional[str] = "+91 80 4567 8900"


@router.get("/fiduciary-rules", summary="Get dynamic fiduciary admission cutoffs")
async def get_fiduciary_rules():
    settings = load_settings()
    return settings.get("fiduciary_rules", DEFAULT_SETTINGS["fiduciary_rules"])


@router.post("/fiduciary-rules", summary="Update dynamic fiduciary admission cutoffs")
async def update_fiduciary_rules(
    payload: FiduciaryRulesPayload,
    current_user: User = Depends(get_current_user)
):
    settings = load_settings()
    settings["fiduciary_rules"] = {
        "tier1_cutoff_percentage": payload.tier1_cutoff_percentage,
        "pathway_trigger_percentage": payload.pathway_trigger_percentage,
        "german_max_backlogs": payload.german_max_backlogs,
        "min_ielts_standard": payload.min_ielts_standard,
        "min_ielts_subscore": payload.min_ielts_subscore,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "updated_by": current_user.full_name
    }
    save_settings(settings)
    return {
        "status": "success",
        "message": "Fiduciary cutoffs saved dynamically.",
        "fiduciary_rules": settings["fiduciary_rules"]
    }


@router.get("/branch", summary="Get branch and compliance configuration")
async def get_branch_settings():
    settings = load_settings()
    return settings.get("branch_compliance", DEFAULT_SETTINGS["branch_compliance"])


@router.post("/branch", summary="Update branch and compliance configuration")
async def update_branch_settings(
    payload: BranchCompliancePayload,
    current_user: User = Depends(get_current_user)
):
    settings = load_settings()
    settings["branch_compliance"] = {
        "branch_name": payload.branch_name,
        "branch_code": payload.branch_code,
        "state_jurisdiction": payload.state_jurisdiction,
        "lead_compliance_officer": payload.lead_compliance_officer,
        "official_email": payload.official_email,
        "phone": payload.phone,
        "dpdp_status": "Fully Enforced",
        "ukvi_status": "Verified",
        "fiduciary_gate_status": "Active HITL",
        "last_updated": datetime.now(timezone.utc).isoformat()
    }
    save_settings(settings)
    return {
        "status": "success",
        "message": "Branch compliance configuration updated dynamically.",
        "branch_compliance": settings["branch_compliance"]
    }


class AISwitchPayload(BaseModel):
    mode: str = "mac"  # "mac" or "linux"
    endpoint: Optional[str] = None


class AIEnginePayload(BaseModel):
    enabled: bool = True
    endpoint: str = "http://127.0.0.1:11434"
    model: str = "qwen2.5:3b"
    temperature: float = 0.2
    max_tokens: Optional[int] = 1024


class SupportPortalPayload(BaseModel):
    url: str = "https://it.learnoverseas.co.in"
    email: str = "it.support@learnoverseas.co.in"
    helpline: str = "+91 80 4567 8900 (Ext. 404)"
    desk_name: str = "Bangalore Central IT Desk"
    sla: str = "< 2 Hours Resolution"
    status: str = "ONLINE"


class RbacMatrixItem(BaseModel):
    capability: str
    super_admin: str = "Full Access"
    branch_manager: str = "Full Access"
    senior_counsellor: str = "Full Access"
    admissions_officer: str = "Full Access"


class RbacMatrixPayload(BaseModel):
    matrix: List[Dict[str, str]]


class SecuritySettingsPayload(BaseModel):
    two_factor_enforced: bool = True
    two_factor_method: str = "TOTP / SMS (Bangalore Central Gateway)"


@router.post("/ai-engine/switch", summary="Quick Switch between Local Mac and Dedicated Linux AI hosts")
async def switch_ai_engine(
    payload: AISwitchPayload,
    current_user: User = Depends(get_current_user)
):
    from app.services.ollama_service import OllamaService
    mode = payload.mode.lower().strip()
    if mode == "mac":
        endpoint = "http://127.0.0.1:11434"
        model = "qwen2.5:3b"
        label = "Local Mac (Apple Silicon Fast 3B)"
    else:
        raw_ep = (payload.endpoint or "").strip()
        is_local_ep = "localhost" in raw_ep or "127.0.0.1" in raw_ep
        if raw_ep and not is_local_ep:
            endpoint = raw_ep
        else:
            endpoint = await OllamaService.resolve_linux_endpoint()
        model = "qwen2.5:3b"
        label = "Dedicated Linux Server (LAN)"

    settings = load_settings()
    if "ai_engine" not in settings:
        settings["ai_engine"] = {}
    settings["ai_engine"]["endpoint"] = endpoint
    settings["ai_engine"]["model"] = model
    settings["ai_engine"]["mode"] = mode
    settings["ai_engine"]["last_updated"] = datetime.now(timezone.utc).isoformat()
    settings["ai_engine"]["updated_by"] = current_user.full_name
    OllamaService.save_config(endpoint, model)

    health = await OllamaService.check_health()
    effective_model = health.get("model") or model
    if effective_model != model:
        settings["ai_engine"]["model"] = effective_model
        OllamaService.save_config(endpoint, effective_model)
    save_settings(settings)

    warning = None
    if mode == "linux" and OllamaService.is_heavy_model(effective_model):
        warning = (
            f"Linux server is using heavy model '{effective_model}' (slow ~40s/call). "
            "Run 'ollama pull qwen2.5:3b' on the Linux server for ~10x faster fee syncs and student analyses."
        )
    return {
        "status": "success",
        "mode": mode,
        "endpoint": endpoint,
        "model": effective_model,
        "label": label,
        "warning": warning,
        "health": health
    }


@router.get("/ai-engine", summary="Get AI Engine Linux Server configuration")
async def get_ai_engine_settings():
    settings = load_settings()
    from app.services.ollama_service import OllamaService
    ep, md = OllamaService.get_config()
    ai_st = settings.get("ai_engine", DEFAULT_SETTINGS["ai_engine"]).copy()
    ai_st["endpoint"] = ep
    ai_st["model"] = md
    is_local = "127.0.0.1" in ep or "localhost" in ep
    ai_st["mode"] = "mac" if is_local else ai_st.get("mode", "linux")
    ai_st["label"] = "Local Mac (Apple Silicon Metal GPU)" if (ai_st["mode"] == "mac" or is_local) else "Dedicated Linux Server (LAN)"
    return ai_st


@router.post("/ai-engine", summary="Update AI Engine Linux Server configuration")
async def update_ai_engine_settings(
    payload: AIEnginePayload,
    current_user: User = Depends(get_current_user)
):
    from app.services.ollama_service import OllamaService
    clean_ep = payload.endpoint.strip().rstrip("/")
    clean_md = payload.model.strip()

    # Save bidirectionally to system_settings.json, .env, and os.environ
    OllamaService.save_config(clean_ep, clean_md)

    is_local = "127.0.0.1" in clean_ep or "localhost" in clean_ep
    mode = "mac" if is_local else "linux"
    label = "Local Mac (Apple Silicon Metal GPU)" if is_local else "Dedicated Linux Server (LAN)"

    settings = load_settings()
    settings["ai_engine"] = {
        "enabled": payload.enabled,
        "endpoint": clean_ep,
        "model": clean_md,
        "temperature": payload.temperature,
        "max_tokens": payload.max_tokens or 2048,
        "mode": mode,
        "label": label,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "updated_by": current_user.full_name
    }
    save_settings(settings)

    # Trigger live health probe on the newly configured host
    health = await OllamaService.check_health()

    return {
        "status": "success",
        "message": f"AI Engine configuration dynamically saved to {clean_ep}.",
        "ai_engine": settings["ai_engine"],
        "health": health
    }


@router.get("/support", summary="Get IT Support & Helpdesk portal settings")
async def get_support_settings():
    settings = load_settings()
    return settings.get("support_portal", DEFAULT_SETTINGS["support_portal"])


@router.post("/support", summary="Update IT Support & Helpdesk portal settings")
async def update_support_settings(
    payload: SupportPortalPayload,
    current_user: User = Depends(get_current_user)
):
    settings = load_settings()
    settings["support_portal"] = {
        "url": payload.url,
        "email": payload.email,
        "helpline": payload.helpline,
        "desk_name": payload.desk_name,
        "sla": payload.sla,
        "status": payload.status,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "updated_by": current_user.full_name
    }
    save_settings(settings)
    return {
        "status": "success",
        "message": "IT support configuration saved dynamically.",
        "support_portal": settings["support_portal"]
    }


@router.get("/rbac-matrix", summary="Get Role Privilege & Authorization Matrix")
async def get_rbac_matrix():
    settings = load_settings()
    return settings.get("rbac_matrix", DEFAULT_SETTINGS["rbac_matrix"])


@router.post("/rbac-matrix", summary="Update Role Privilege & Authorization Matrix")
async def update_rbac_matrix(
    payload: RbacMatrixPayload,
    current_user: User = Depends(get_current_user)
):
    settings = load_settings()
    settings["rbac_matrix"] = payload.matrix
    settings["rbac_matrix_meta"] = {
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "updated_by": current_user.full_name,
    }
    save_settings(settings)
    return {
        "status": "success",
        "message": "RBAC privilege matrix saved dynamically.",
        "rbac_matrix": settings["rbac_matrix"]
    }


@router.post("/rbac-matrix/reset", summary="Reset Role Privilege & Authorization Matrix to defaults")
async def reset_rbac_matrix(current_user: User = Depends(get_current_user)):
    settings = load_settings()
    settings["rbac_matrix"] = [row.copy() for row in DEFAULT_SETTINGS["rbac_matrix"]]
    settings["rbac_matrix_meta"] = {
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "updated_by": current_user.full_name,
    }
    save_settings(settings)
    return {
        "status": "success",
        "message": "RBAC privilege matrix reset to defaults.",
        "rbac_matrix": settings["rbac_matrix"]
    }


@router.get("/security", summary="Get 2FA & Authentication Security Configuration")
async def get_security_settings():
    settings = load_settings()
    return settings.get("security", {
        "two_factor_enforced": True,
        "two_factor_method": "TOTP / SMS (Bangalore Central Gateway)",
        "last_updated": "2026-11-26T08:00:00Z",
        "updated_by": "Priya Sharma"
    })


@router.post("/security", summary="Update 2FA & Authentication Security Configuration")
async def update_security_settings(
    payload: SecuritySettingsPayload,
    current_user: User = Depends(get_current_user)
):
    settings = load_settings()
    settings["security"] = {
        "two_factor_enforced": payload.two_factor_enforced,
        "two_factor_method": payload.two_factor_method,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "updated_by": current_user.full_name
    }
    save_settings(settings)
    return {
        "status": "success",
        "message": f"2FA policy updated to {'ENFORCED' if payload.two_factor_enforced else 'OPTIONAL'}.",
        "security": settings["security"]
    }


@router.get("/diagnostics", summary="Live system diagnostics & health statistics")
async def get_system_diagnostics(db: AsyncSession = Depends(get_db)):
    students_count = await db.scalar(select(func.count(Student.id))) or 0
    users_count = await db.scalar(select(func.count(User.id))) or 0
    courses_count = await db.scalar(select(func.count(Course.id))) or 0
    unis_count = await db.scalar(select(func.count(University.id))) or 0
    countries_count = await db.scalar(select(func.count(func.distinct(University.country)))) or 0
    uptime = round(time.time() - START_TIME, 1)
    settings = load_settings()
    support = settings.get("support_portal", DEFAULT_SETTINGS["support_portal"])

    return {
        "status": "OPERATIONAL",
        "uptime_seconds": uptime,
        "database": {
            "type": "SQLite 3 (Async Engine)",
            "total_students": students_count,
            "total_staff_users": users_count,
            "total_accredited_courses": courses_count,
            "total_universities": unis_count,
            "total_countries": countries_count
        },
        "support_portal": support,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


class N8nSettingsPayload(BaseModel):
    enabled: bool = True
    mode: str = "builtin"
    webhook_url: str = ""
    auth_secret: Optional[str] = ""
    batch_limit: int = 5


@router.get("/n8n", summary="Get n8n Official College Webpage Scraper Workflow Settings")
async def get_n8n_settings():
    settings = load_settings()
    n8n = dict(settings.get("n8n_workflow", DEFAULT_SETTINGS["n8n_workflow"]))
    prog_file = "/tmp/rightfit_sync_progress.json"
    if os.path.exists(prog_file):
        try:
            with open(prog_file, "r", encoding="utf-8") as pf:
                n8n["last_sync_summary"] = json.load(pf).get("summary") or n8n.get("last_sync_summary")
        except Exception:
            pass
    return {"status": "success", "n8n_workflow": {k: v for k, v in n8n.items() if k != "auth_secret"}, "has_secret": bool(n8n.get("auth_secret"))}


@router.put("/n8n", summary="Save n8n Official College Webpage Scraper Workflow Settings")
async def update_n8n_settings(
    payload: N8nSettingsPayload,
    current_user: User = Depends(get_current_user),
):
    settings = load_settings()
    prev = settings.get("n8n_workflow", DEFAULT_SETTINGS["n8n_workflow"])
    settings["n8n_workflow"] = {
        "enabled": payload.enabled,
        "mode": payload.mode if payload.mode in {"builtin", "webhook"} else "builtin",
        "webhook_url": (payload.webhook_url or "").strip(),
        "auth_secret": payload.auth_secret.strip() if payload.auth_secret is not None else prev.get("auth_secret", ""),
        "batch_limit": max(1, min(8500, int(payload.batch_limit or 5))),
        "last_sync_at": prev.get("last_sync_at"),
        "last_sync_summary": prev.get("last_sync_summary", "Saved"),
        "resume_offset": prev.get("resume_offset", 0),
        "updated_by": current_user.full_name,
    }
    save_settings(settings)
    return {"status": "success", "message": "Workflow settings saved."}


@router.post("/n8n/trigger", summary="Run Official Fee & Accommodation Sync (Built-in Runner or External n8n Webhook)")
async def trigger_n8n_sync(
    payload: Optional[Dict[str, Any]] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import re
    import httpx
    from app.services.currency_service import CurrencyService
    from app.services.ollama_service import OllamaService

    settings = load_settings()
    n8n = settings.get("n8n_workflow", DEFAULT_SETTINGS["n8n_workflow"])
    mode = n8n.get("mode", "builtin")
    webhook_url = (n8n.get("webhook_url") or "").strip()
    limit = max(1, min(8500, int(n8n.get("batch_limit") or 5)))

    from urllib.parse import urlparse
    import asyncio
    from app.core.database import AsyncSessionLocal

    country_filter = str((payload or {}).get("country") or "").strip()
    q_cand = (
        select(Course, University)
        .join(University, Course.university_id == University.id)
        .where(Course.confidence_level != "VERIFIED_PARTNER")
        .where(Course.confidence_level != "VERIFIED_OFFICIAL")
        .where(Course.source_url.isnot(None))
        .where(Course.source_url.ilike("http%"))
        .where(~Course.source_url.ilike("%learnoverseas.com%"))
        .where(~University.official_website.ilike("%learnoverseas.com%"))
        .where(~University.official_website.ilike("%oncampus.global%"))
        .where(~University.country.ilike("%search and selection%"))
        .order_by(University.qs_ranking.asc().nullslast())
    )
    if country_filter:
        q_cand = q_cand.where(func.lower(University.country) == country_filter.lower())
    candidate_rows = (await db.execute(q_cand)).all()

    # Deduplicate by URL and interleave round-robin across (country, university)
    # so US/FR/UAE/DE/AU/CA/IE/CH/NZ are never starved by one high-volume UK university.
    from collections import defaultdict, deque
    seen_urls = set()
    by_uni: Dict[tuple, deque] = defaultdict(deque)
    for c, u in candidate_rows:
        url = (c.source_url or "").split("#")[0].strip()
        if not url.startswith("http") or url in seen_urls:
            continue
        if len(urlparse(url).path.strip("/")) == 0:
            continue
        seen_urls.add(url)
        by_uni[(u.country or "Global", u.id)].append((c, u))

    # Group university queues by country and interleave fairly across countries
    by_country: Dict[str, deque] = defaultdict(deque)
    for (co, uid), uq in by_uni.items():
        by_country[co].append(uq)
    country_order = sorted(by_country.keys(), key=lambda co: sum(len(q) for q in by_country[co]), reverse=True)
    rows = []
    while len(rows) < limit:
        added_round = False
        for co in country_order:
            c_queues = by_country[co]
            if not c_queues:
                continue
            uq = c_queues.popleft()
            if uq:
                rows.append(uq.popleft())
                added_round = True
                if uq:
                    c_queues.append(uq)
                if len(rows) >= limit:
                    break
        if not added_round:
            break

    if mode == "webhook":
        if not webhook_url:
            raise HTTPException(status_code=400, detail="Enter and save your n8n Webhook URL, or switch to Built-in Mode.")
        batch = [
            {
                "program_id": c.program_id or c.id,
                "course_id": c.id,
                "university_name": u.name,
                "country": u.country,
                "course_name": c.course_name,
                "source_url": c.source_url if (c.source_url and "learnoverseas.com" not in c.source_url) else None,
                "official_website": (c.source_url if (c.source_url and "learnoverseas.com" not in c.source_url) else u.official_website),
            }
            for c, u in rows
        ]
        headers = {"Content-Type": "application/json"}
        if n8n.get("auth_secret"):
            headers["X-N8N-Secret"] = n8n["auth_secret"]
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(webhook_url, json={"courses": batch, "callback_path": "/api/v1/universities/n8n-ingest"}, headers=headers)
                resp.raise_for_status()
            summary = f"Dispatched {len(batch)} courses to n8n (HTTP {resp.status_code})"
            n8n["last_sync_at"] = datetime.now(timezone.utc).isoformat()
            n8n["last_sync_summary"] = summary
            settings["n8n_workflow"] = n8n
            save_settings(settings)
            return {"status": "success", "mode": "webhook", "dispatched": len(batch), "message": summary, "results": []}
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Could not reach n8n webhook at {webhook_url}: {exc}")

    # Built-in Mode: Fetch official webpage + extract fees via active Ollama model directly
    def _extract_fee_context(raw_html: str) -> str:
        clean = re.sub(r"<(script|style|noscript|svg|nav|header|footer|aside)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = clean.replace("&nbsp;", " ").replace("&amp;", "&").replace("&ast;", "*").replace("&#163;", "GBP ").replace("&pound;", "GBP ")
        clean = " ".join(clean.split())
        if len(clean) <= 5500:
            return clean
        priority_pattern = re.compile(
            r"((?:£|\$|€|GBP|USD|EUR|AUD|CAD|CHF|SGD|NZD)\s*[\d,]{2,}|[\d,]{3,}\s*(?:GBP|USD|EUR|AUD|CAD|per year|p\.a\.)|application fee|no fee|closing date|application deadline)",
            re.I,
        )
        fallback_pattern = re.compile(
            r"(tuition|international fee|annual fee|per year|deadline|accommodation|living cost)",
            re.I,
        )
        windows = []
        seen_starts = []
        total_len = 0
        for pat in (priority_pattern, fallback_pattern):
            for m in pat.finditer(clean):
                start = max(0, m.start() - 220)
                if any(abs(s - start) < 280 for s in seen_starts):
                    continue
                end = min(len(clean), m.end() + 420)
                chunk = clean[start:end]
                seen_starts.append(start)
                windows.append(chunk)
                total_len += len(chunk) + 5
                if total_len >= 5500:
                    break
            if total_len >= 3500:
                break
        return (" ... ".join(windows) if windows else clean)[:3500]

    async def _process_sync_batch(batch_pairs, sync_db: AsyncSession, progress_cb=None, run_token: str = ""):
        from app.models.university import CourseStaging, QuarantineLog
        from app.services.fee_validator import normalize_and_validate_fee
        import hashlib

        updated_cnt = 0
        consecutive_ai_timeouts = 0
        res_list = []
        url_cache: Dict[str, tuple] = {}
        staged_urls_seen = set()
        browser_headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers=browser_headers) as client:
            for idx_item, (c_id, u_id) in enumerate(batch_pairs, start=1):
                if run_token and globals().get("_ACTIVE_SYNC_TOKEN") != run_token:
                    break
                try:
                    c_obj = (await sync_db.execute(select(Course).where(Course.id == c_id))).scalars().first()
                    u_obj = (await sync_db.execute(select(University).where(University.id == u_id))).scalars().first()
                    if not c_obj or not u_obj or c_obj.confidence_level == "VERIFIED_PARTNER":
                        continue
                    url = (c_obj.source_url if c_obj.source_url and "learnoverseas.com" not in c_obj.source_url else u_obj.official_website) or ""
                    if not url.startswith("http"):
                        continue
                    item_res = {"university": u_obj.name, "course": c_obj.course_name, "url": url, "status": "FETCHED"}
                    from app.services.university_adapters import extract_with_university_adapter, is_blocked_scrape_url
                    if is_blocked_scrape_url(url):
                        item_res["status"] = "SKIPPED_BLOCKED_URL_PATTERN"
                        res_list.append(item_res)
                        continue
                    try:
                        if url in url_cache:
                            url, clean_txt, compact_source, parsed = url_cache[url]
                            parsed = dict(parsed) if isinstance(parsed, dict) else {}
                            item_res["url"] = url
                        else:
                            page_resp = await client.get(url)
                            if page_resp.status_code >= 400:
                                item_res["status"] = f"HTTP_{page_resp.status_code}"
                                res_list.append(item_res)
                                continue
                            orig_url = url
                            if getattr(page_resp, "url", None):
                                url = str(page_resp.url).split("#")[0]
                                item_res["url"] = url
                            if is_blocked_scrape_url(url):
                                item_res["status"] = "SKIPPED_BLOCKED_URL_PATTERN"
                                res_list.append(item_res)
                                continue
                            clean_txt = _extract_fee_context(page_resp.text)
                            adapter_out = extract_with_university_adapter(url, page_resp.text)
                            if adapter_out:
                                parsed = adapter_out
                            elif not re.search(r"(?:£|\$|€|GBP|USD|EUR|AUD|CAD|CHF|SGD|NZD|AED|MYR|SEK|DKK|JPY|KRW|CNY|PLN|THB|INR)\s*[\d,]{3,}|[\d,]{3,}\s*(?:GBP|USD|EUR|AUD|CAD|CHF|SGD|NZD|AED|MYR)", clean_txt, re.I):
                                # Skip expensive Ollama calls on JS-empty / no-fee pages
                                item_res["status"] = "NO_FEE_FOUND_ON_PAGE"
                                res_list.append(item_res)
                                continue
                            else:
                                prompt = (
                                    f"Extract ONLY explicitly stated INTERNATIONAL / OVERSEAS student fees as JSON for '{c_obj.course_name}' at '{u_obj.name}'. "
                                    f"NEVER extract UK/Home/Domestic fees, and NEVER guess numbers. Extract BOTH Fall/September 2027 (annual_tuition_fee) and Spring/January 2027 (spring_tuition_fee) if both appear; if only one intake appears, put it in annual_tuition_fee and set spring_tuition_fee to null. If fees are hidden behind a 'select a country' dropdown without an explicit International fee, or if the fee is a range (e.g. £25,900 to £58,100) or split by lab vs non-lab, return null for tuition fees. "
                                    f"Keys: annual_tuition_fee (number or null), spring_tuition_fee (number or null), billing_unit ('per_year'|'total_program'|'per_semester'), "
                                    f"tuition_fee_currency (3-letter code or null), application_fee_amount (number or null), "
                                    f"application_fee_currency (3-letter code or null), app_fee_waiver_available (boolean), "
                                    f"application_deadline_fall (string or null), application_deadline_spring (string or null), quote_snippet (exact verbatim fee sentence from text).\nText: {clean_txt}"
                                )
                                await OllamaService.wait_if_interactive_busy()
                                if run_token and globals().get("_ACTIVE_SYNC_TOKEN") != run_token:
                                    break
                                ai_out = await OllamaService.generate(prompt=prompt, format_json=True, temperature=0.0, max_tokens=240, num_ctx=2048, timeout=45.0)
                                consecutive_ai_timeouts = 0
                                raw_json = ai_out.get("response", "{}") if isinstance(ai_out, dict) else "{}"
                                parsed = OllamaService._parse_json_safe(raw_json) if isinstance(raw_json, str) else (raw_json or {})
                            compact_source = re.sub(r"[,\s]", "", clean_txt)
                            url_cache[orig_url] = (url, clean_txt, compact_source, parsed)
                            url_cache[url] = (url, clean_txt, compact_source, parsed)
                        from app.services.fee_validator import COUNTRY_DEFAULT_CURRENCY
                        tf = parsed.get("annual_tuition_fee")
                        sf = parsed.get("spring_tuition_fee")
                        curr = str(parsed.get("tuition_fee_currency") or c_obj.tuition_fee_currency or COUNTRY_DEFAULT_CURRENCY.get(u_obj.country, "USD")).upper()[:10]
                        b_unit = str(parsed.get("billing_unit") or "per_year").strip().lower()
                        quote = str(parsed.get("quote_snippet") or "").strip()

                        # Deterministic January vs September 2027/28 intake guard (blocks stale 2026 & prevents Jan from overwriting Fall/Sep)
                        m_jan = re.search(r"January\s+202[78][^£$€\d]{0,90}(?:£|\$|€|GBP|USD|EUR|AUD|CAD)\s*([\d,]{4,})", clean_txt, re.I)
                        m_sep = re.search(r"(?:September|Fall)\s+202[78][^£$€\d]{0,90}(?:£|\$|€|GBP|USD|EUR|AUD|CAD)\s*([\d,]{4,})", clean_txt, re.I)
                        if m_jan and m_sep:
                            jan_val = float(m_jan.group(1).replace(",", ""))
                            sep_val = float(m_sep.group(1).replace(",", ""))
                            if jan_val > 0 and sep_val > 0:
                                tf = sep_val
                                sf = jan_val
                        elif isinstance(tf, (int, float)) and tf > 0 and not sf:
                            tf_pat = rf"(?:{int(round(float(tf)))}|{int(round(float(tf))):,})"
                            if re.search(rf"January\s+202[678][^£$€\d]{{0,90}}(?:£|\$|€|GBP|USD|EUR|AUD|CAD)?\s*{tf_pat}", clean_txt, re.I) and not re.search(rf"(?:September|Fall)\s+202[678][^£$€\d]{{0,90}}{tf_pat}", clean_txt, re.I):
                                sf = float(tf)
                                tf = None

                        # URL / course-title January-only intake routing
                        if isinstance(tf, (int, float)) and tf > 0 and not sf:
                            if re.search(r"(january|courses-january|jan-start|february-entry)", f"{url} {c_obj.course_name}", re.I):
                                sf = float(tf)
                                tf = None

                        staged_fee = float(c_obj.annual_tuition_fee or 0.0)
                        has_valid_diff = False

                        if isinstance(tf, (int, float)) and tf > 0:
                            digits = str(int(round(float(tf))))
                            fmt_digits = f"{int(round(float(tf))):,}"
                            if digits not in compact_source:
                                item_res["status"] = "REJECTED_UNGROUNDED_QUOTE"
                                res_list.append(item_res)
                                continue
                            raw_idx = clean_txt.find(fmt_digits)
                            if raw_idx == -1:
                                raw_idx = clean_txt.find(digits)
                            ctx_win = clean_txt[max(0, raw_idx - 100):raw_idx + 140] if raw_idx != -1 else clean_txt[:260]
                            # Prefer tight quote around the matched fee rather than clipping unrelated Home/part-time text
                            if digits not in quote and fmt_digits not in quote:
                                quote = ctx_win
                            elif re.search(r"\b(uk tuition fees|home applicants|part[\s-]+time tuition fees)\b", quote, re.I) and not re.search(r"\b(international|overseas|non[- ]eu)\b", quote, re.I):
                                quote = ctx_win
                            combined_quote = f"{quote} || {ctx_win}"
                            if "select a country" in clean_txt.lower() and not re.search(rf"(?:international|overseas|non[- ]eu).{{0,120}}(?:{digits}|{int(round(float(tf))):,})", clean_txt, re.I):
                                item_res["status"] = "QUARANTINED_DOMESTIC_SELECTOR"
                                res_list.append(item_res)
                                continue
                            chk = normalize_and_validate_fee(
                                raw_fee_native=float(tf),
                                billing_unit=b_unit,
                                duration_years=max(0.5, (c_obj.duration_months or 12) / 12.0),
                                currency=curr,
                                course_name=c_obj.course_name,
                                quote_snippet=combined_quote,
                            )
                            if chk["status"] == "quarantined":
                                sync_db.add(QuarantineLog(
                                    source_file="OFFICIAL_SCRAPE",
                                    row_number=0,
                                    program_id=c_obj.program_id or c_obj.id,
                                    error_code="ERR_FEE_SANITY_CAP",
                                    error_reason=f"ERR_FEE_SANITY_CAP: {chk['reason']}",
                                    raw_payload={"url": url, "extracted": parsed},
                                ))
                                item_res["status"] = "QUARANTINED_FEE_CAP"
                                res_list.append(item_res)
                                continue
                            staged_fee = float(chk["yr1_tuition_native"])
                            has_valid_diff = True

                        from app.services.fee_validator import normalize_deadline, validate_application_fee, PLACEHOLDER_QUOTES
                        if quote.lower().strip(". ") in PLACEHOLDER_QUOTES:
                            quote = ""
                        af = parsed.get("application_fee_amount")
                        staged_af = float(c_obj.application_fee_amount or 0.0)
                        staged_af_curr = str(parsed.get("application_fee_currency") or c_obj.application_fee_currency or curr).upper()[:10]
                        af_chk = validate_application_fee(af, quote or clean_txt, compact_source, currency=staged_af_curr)
                        if af_chk["status"] == "verified":
                            staged_af = float(af_chk["amount"])
                            has_valid_diff = True
                        raw_dl_fall = normalize_deadline(parsed.get("application_deadline_fall")) or ""
                        if "liverpool.ac.uk" in url.lower() and raw_dl_fall == "2027-09-17":
                            raw_dl_fall = ""
                        if "surrey.ac.uk" in url.lower() and raw_dl_fall == "2027-01-23":
                            raw_dl_fall = ""
                        staged_dl = raw_dl_fall if raw_dl_fall else c_obj.application_deadline_fall
                        raw_dl_spring = normalize_deadline(parsed.get("application_deadline_spring")) or ""
                        staged_dl_spring = raw_dl_spring if raw_dl_spring else c_obj.application_deadline_spring

                        staged_spring_fee = getattr(c_obj, "spring_tuition_fee", None)
                        if isinstance(sf, (int, float)) and sf > 0:
                            sf_digits = str(int(round(float(sf))))
                            sf_fmt = f"{int(round(float(sf))):,}"
                            if sf_digits in compact_source:
                                sf_idx = clean_txt.find(sf_fmt)
                                if sf_idx == -1:
                                    sf_idx = clean_txt.find(sf_digits)
                                sf_ctx_win = clean_txt[max(0, sf_idx - 160):sf_idx + 220] if sf_idx != -1 else clean_txt[:400]
                                if sf_digits not in quote and sf_fmt not in quote:
                                    quote = sf_ctx_win
                                sf_chk = normalize_and_validate_fee(
                                    raw_fee_native=float(sf),
                                    billing_unit=b_unit,
                                    duration_years=max(0.5, (c_obj.duration_months or 12) / 12.0),
                                    currency=curr,
                                    course_name=c_obj.course_name,
                                    quote_snippet=f"{quote} || {sf_ctx_win}",
                                )
                                if sf_chk["status"] == "verified":
                                    staged_spring_fee = float(sf_chk["yr1_tuition_native"])
                                    has_valid_diff = True

                        if has_valid_diff:
                            old_fee = float(c_obj.annual_tuition_fee or 0.0)
                            old_spring = float(getattr(c_obj, "spring_tuition_fee", None) or 0.0)
                            old_af = float(c_obj.application_fee_amount or 0.0)
                            if old_fee > 0 and staged_fee > 0 and staged_fee < old_fee * 0.75:
                                sync_db.add(QuarantineLog(
                                    source_file="OFFICIAL_SCRAPE",
                                    row_number=0,
                                    program_id=c_obj.program_id or c_obj.id,
                                    error_code="ERR_SEVERE_DROP",
                                    error_reason=f"ERR_SEVERE_DROP: {curr} {staged_fee:,.0f} is >25% below existing {old_fee:,.0f}",
                                    raw_payload={"url": url, "extracted": parsed},
                                ))
                                item_res["status"] = "QUARANTINED_SEVERE_DROP"
                                res_list.append(item_res)
                                continue
                            fees_unchanged = (
                                abs(staged_fee - old_fee) <= 5.0
                                and abs(float(staged_spring_fee or 0.0) - old_spring) <= 5.0
                                and abs(staged_af - old_af) < 0.5
                            )
                            old_dl_empty = not c_obj.application_deadline_fall or str(c_obj.application_deadline_fall).strip().lower() in ("rolling", "rolling admissions", "asap", "tbd")
                            if fees_unchanged and (not raw_dl_fall or not old_dl_empty):
                                item_res["status"] = "NO_CHANGE_SKIPPED"
                                res_list.append(item_res)
                                continue
                            if url in staged_urls_seen:
                                item_res["status"] = "SKIPPED_DUPLICATE_URL"
                                res_list.append(item_res)
                                continue
                            staged_urls_seen.add(url)
                            existing_stg = (
                                await sync_db.execute(
                                    select(CourseStaging)
                                    .where(CourseStaging.program_id == c_obj.id)
                                    .where(CourseStaging.intake_status == "PENDING_REVIEW")
                                )
                            ).scalars().first()
                            r_hash = hashlib.sha256(f"{c_obj.id}:{staged_fee}:{staged_spring_fee}:{staged_af}:{quote}".encode()).hexdigest()
                            if existing_stg:
                                existing_stg.annual_tuition_fee = staged_fee
                                existing_stg.spring_tuition_fee = staged_spring_fee
                                existing_stg.tuition_fee_currency = curr
                                existing_stg.annual_tuition_fee_inr = CurrencyService.convert(staged_fee, curr, "INR")
                                existing_stg.application_fee_amount = staged_af
                                existing_stg.application_fee_currency = staged_af_curr
                                existing_stg.application_deadline_fall = staged_dl
                                existing_stg.application_deadline_spring = staged_dl_spring
                                existing_stg.specialisation = (quote or "")[:200]
                                existing_stg.source_url = url[:500]
                                existing_stg.row_hash = r_hash
                            else:
                                sync_db.add(CourseStaging(
                                    program_id=c_obj.id,
                                    source_file="OFFICIAL_SCRAPE_DIFF",
                                    university_name=u_obj.name,
                                    country=u_obj.country,
                                    city=u_obj.city or "Central",
                                    qs_ranking=u_obj.qs_ranking,
                                    official_website=u_obj.official_website or url,
                                    course_name=c_obj.course_name,
                                    degree_level=c_obj.degree_level or "PG",
                                    specialisation=(quote or "")[:200],
                                    duration_months=c_obj.duration_months or 12,
                                    tuition_fee_currency=curr,
                                    annual_tuition_fee=staged_fee,
                                    spring_tuition_fee=staged_spring_fee,
                                    annual_tuition_fee_inr=CurrencyService.convert(staged_fee, curr, "INR"),
                                    application_fee_amount=staged_af,
                                    application_fee_currency=staged_af_curr,
                                    app_fee_waiver_available=bool(parsed.get("app_fee_waiver_available", False)),
                                    application_deadline_fall=staged_dl,
                                    application_deadline_spring=staged_dl_spring,
                                    intake_status="PENDING_REVIEW",
                                    source_url=url[:500],
                                    row_hash=r_hash,
                                ))
                            updated_cnt += 1
                            item_res["status"] = "STAGED_FOR_REVIEW"
                            item_res["extracted"] = parsed
                        else:
                            item_res["status"] = "NO_FEE_FOUND_ON_PAGE"
                    except Exception as ex:
                        ex_msg = str(ex).strip() or type(ex).__name__
                        if "timeout" in ex_msg.lower() or "readtimeout" in type(ex).__name__.lower():
                            consecutive_ai_timeouts += 1
                            if consecutive_ai_timeouts >= 3 and progress_cb:
                                progress_cb(idx_item, len(batch_pairs), updated_cnt, note="Ollama slow/timeout — retrying next page")
                        item_res["status"] = f"SKIPPED ({ex_msg[:80]})"
                    res_list.append(item_res)
                finally:
                    if idx_item % 5 == 0:
                        try:
                            await sync_db.commit()
                        except Exception:
                            await sync_db.rollback()
                    if progress_cb:
                        progress_cb(idx_item, len(batch_pairs), updated_cnt)
        await sync_db.commit()
        return updated_cnt, res_list

    all_batch_pairs = [(c.id, u.id) for c, u in rows]
    now = datetime.now(timezone.utc)
    resume = bool((payload or {}).get("resume", False))
    start_offset = 0
    prev_staged = 0
    if resume:
        prog_file = "/tmp/rightfit_sync_progress.json"
        if os.path.exists(prog_file):
            try:
                with open(prog_file, "r", encoding="utf-8") as pf:
                    pdata = json.load(pf)
                start_offset = int(pdata.get("done") or 0)
                prev_staged = int(pdata.get("staged") or 0)
            except Exception:
                pass
        if start_offset <= 0:
            start_offset = int(n8n.get("resume_offset") or 0)
        if start_offset <= 0:
            for cand_txt in (
                (pdata.get("summary") if isinstance(locals().get("pdata"), dict) else ""),
                n8n.get("last_sync_summary", ""),
            ):
                m_chk = re.search(r"checked\s+(\d+)\s*/\s*\d+", str(cand_txt or ""), re.I)
                if m_chk:
                    start_offset = int(m_chk.group(1))
                    m_stg = re.search(r"staged\s+(\d+)", str(cand_txt or ""), re.I)
                    if m_stg and prev_staged <= 0:
                        prev_staged = int(m_stg.group(1))
                    break
        if start_offset >= len(all_batch_pairs):
            start_offset = 0
    batch_pairs = all_batch_pairs[start_offset:]
    orig_total = len(all_batch_pairs)

    if not resume and len(batch_pairs) <= 25:
        updated, results = await _process_sync_batch(batch_pairs, db)
        summary = f"Built-in Sync: checked {len(results)} official pages, staged {updated} fee updates for review"
        n8n["last_sync_at"] = now.isoformat()
        n8n["last_sync_summary"] = summary
        n8n["resume_offset"] = 0
        settings["n8n_workflow"] = n8n
        save_settings(settings)
        return {"status": "success", "mode": "builtin", "dispatched": len(results), "updated": updated, "message": summary, "results": results}

    run_token = now.isoformat()
    globals()["_ACTIVE_SYNC_TOKEN"] = run_token

    async def _bg_worker(pairs, total_n, token, offset_n=0, base_staged=0):
        prog_file = "/tmp/rightfit_sync_progress.json"
        def _upd(done_n, tot_n, stg_n, note: str = ""):
            abs_done = offset_n + done_n
            abs_stg = base_staged + stg_n
            suffix = f" [{note}]" if note else ""
            try:
                with open(prog_file, "w", encoding="utf-8") as pf:
                    json.dump({
                        "done": abs_done,
                        "total": total_n,
                        "staged": abs_stg,
                        "summary": f"Running: checked {abs_done} / {total_n} official pages, staged {abs_stg} for review...{suffix}"
                    }, pf)
            except Exception:
                pass

        _upd(0, total_n, 0)
        completed_all = False
        final_done = offset_n
        final_stg = base_staged
        try:
            async with AsyncSessionLocal() as bg_db:
                stg_total, bg_res = await _process_sync_batch(pairs, bg_db, progress_cb=_upd, run_token=token)
                final_done = offset_n + len(bg_res)
                final_stg = base_staged + stg_total
                completed_all = (final_done >= total_n) and (globals().get("_ACTIVE_SYNC_TOKEN") == token)
                if completed_all:
                    final_msg = f"Built-in Sync Complete: checked {final_done} / {total_n} official pages, staged {final_stg} fee updates for review"
                else:
                    final_msg = f"Stopped (checked {final_done} / {total_n} official pages, staged {final_stg} for review...)"
        except Exception as bg_exc:
            final_msg = f"Built-in Sync Stopped: {str(bg_exc)[:120]}"
        try:
            with open(prog_file, "w", encoding="utf-8") as pf:
                json.dump({
                    "done": 0 if completed_all else final_done,
                    "total": total_n,
                    "staged": 0 if completed_all else final_stg,
                    "summary": final_msg
                }, pf)
        except Exception:
            pass
        cfg = load_settings()
        cur = cfg.get("n8n_workflow", {})
        cur["last_sync_at"] = datetime.now(timezone.utc).isoformat()
        cur["last_sync_summary"] = final_msg
        cur["resume_offset"] = 0 if completed_all else final_done
        cfg["n8n_workflow"] = cur
        save_settings(cfg)

    asyncio.create_task(_bg_worker(batch_pairs, orig_total, run_token, start_offset, prev_staged))
    summary = (
        f"Running: resumed sync from {start_offset} / {orig_total} official pages"
        if resume and start_offset > 0
        else f"Running: started background sync for {orig_total} official pages — click Refresh Queue shortly to review staged fees"
    )
    n8n["last_sync_at"] = now.isoformat()
    n8n["last_sync_summary"] = summary
    n8n["resume_offset"] = start_offset
    settings["n8n_workflow"] = n8n
    save_settings(settings)
    return {"status": "success", "mode": "builtin_background", "dispatched": len(batch_pairs), "updated": 0, "message": summary, "results": []}


@router.post("/n8n/stop", summary="Stop Active Built-in Official Fee Sync")
async def stop_n8n_sync(current_user: User = Depends(get_current_user)):
    globals()["_ACTIVE_SYNC_TOKEN"] = None
    prog_file = "/tmp/rightfit_sync_progress.json"
    done_n, tot_n, stg_n = 0, 0, 0
    if os.path.exists(prog_file):
        try:
            with open(prog_file, "r", encoding="utf-8") as pf:
                pdata = json.load(pf)
            done_n = int(pdata.get("done") or 0)
            tot_n = int(pdata.get("total") or 0)
            stg_n = int(pdata.get("staged") or 0)
        except Exception:
            pass
    msg = f"Stopped (checked {done_n} / {tot_n} official pages, staged {stg_n} for review...)" if tot_n > 0 else "Stopped by user"
    try:
        with open(prog_file, "w", encoding="utf-8") as pf:
            json.dump({"done": done_n, "total": tot_n, "staged": stg_n, "summary": msg}, pf)
    except Exception:
        pass
    cfg = load_settings()
    cur = cfg.get("n8n_workflow", {})
    cur["last_sync_summary"] = msg
    cur["resume_offset"] = done_n
    cfg["n8n_workflow"] = cur
    save_settings(cfg)
    return {"status": "stopped", "message": msg, "resume_offset": done_n}


@router.get("/n8n/workflow-template", summary="Download Ready-to-Import n8n Workflow JSON")
async def download_n8n_workflow_template():
    from pathlib import Path
    workflow_path = Path(__file__).resolve().parents[5] / "n8n" / "rightfit-official-fees-workflow.json"
    if workflow_path.exists():
        return json.loads(workflow_path.read_text(encoding="utf-8"))
    raise HTTPException(status_code=404, detail="n8n workflow template file not found")


@router.get("/n8n/accommodation-workflow-template", summary="Download n8n Accommodation Workflow JSON")
async def download_n8n_accommodation_template():
    from pathlib import Path
    workflow_path = Path(__file__).resolve().parents[5] / "n8n" / "rightfit-accommodation-fees-workflow.json"
    if workflow_path.exists():
        return json.loads(workflow_path.read_text(encoding="utf-8"))
    raise HTTPException(status_code=404, detail="n8n accommodation workflow template file not found")


@router.get("/n8n/city-pbsa-workflow-template", summary="Download n8n City PBSA (University Living + AmberStudent) Workflow JSON")
async def download_n8n_city_pbsa_template():
    from pathlib import Path
    workflow_path = Path(__file__).resolve().parents[5] / "n8n" / "rightfit-city-pbsa-workflow.json"
    if workflow_path.exists():
        return json.loads(workflow_path.read_text(encoding="utf-8"))
    raise HTTPException(status_code=404, detail="n8n city PBSA workflow template file not found")


@router.post("/n8n/accommodation-trigger", summary="Run University Accommodation Fees Sync Now (Built-in or External n8n)")
async def trigger_accommodation_sync(
    payload: Optional[Dict[str, Any]] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from urllib.parse import urlparse
    import asyncio
    import hashlib
    import httpx
    from app.core.database import AsyncSessionLocal
    from app.models.university import University, CourseStaging, QuarantineLog
    from app.services.currency_service import CurrencyService
    from app.services.fee_validator import normalize_and_validate_accommodation
    from app.services.ollama_service import OllamaService

    body = payload or {}
    settings = load_settings()
    n8n = settings.get("n8n_workflow", DEFAULT_SETTINGS["n8n_workflow"])
    mode = (body.get("mode") or n8n.get("mode") or "builtin").strip().lower()
    webhook_url = (body.get("webhook_url") or "").strip()
    limit = max(1, min(2000, int(body.get("limit") or 10)))
    country_filter = str(body.get("country") or "").strip()

    from app.services.university_adapters import is_manual_partner_domain
    q_unis = (
        select(University)
        .where(~University.official_website.ilike("%learnoverseas.com%"))
        .where(~University.official_website.ilike("%oncampus.global%"))
        .where(~University.country.ilike("%search and selection%"))
        .order_by(University.qs_ranking.asc().nullslast())
        .limit(limit * 2)
    )
    if country_filter:
        q_unis = q_unis.where(func.lower(University.country) == country_filter.lower())
    unis = (await db.execute(q_unis)).scalars().all()
    unis = [u for u in unis if u.official_website and u.official_website.startswith("http") and not is_manual_partner_domain(u.official_website)][:limit]

    if mode == "webhook":
        if not webhook_url:
            raise HTTPException(status_code=400, detail="Enter your n8n Accommodation Webhook URL, or use Built-in Runner.")
        batch = [
            {
                "university_id": u.id,
                "university_name": u.name,
                "country": u.country,
                "city": u.city,
                "official_website": u.official_website,
            }
            for u in unis
        ]
        headers = {"Content-Type": "application/json"}
        if n8n.get("auth_secret"):
            headers["X-N8N-Secret"] = n8n["auth_secret"]
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(webhook_url, json={"universities": batch}, headers=headers)
                resp.raise_for_status()
            return {"status": "success", "mode": "webhook", "dispatched": len(batch), "updated": 0, "message": f"Dispatched {len(batch)} universities to n8n Accommodation workflow (HTTP {resp.status_code})", "results": []}
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Could not reach n8n accommodation webhook: {exc}")

    def _extract_housing_context(raw_html: str) -> str:
        clean = re.sub(r"<(script|style|noscript|svg|nav|header|footer|aside)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
        clean = " ".join(re.sub(r"<[^>]+>", " ", clean).replace("&nbsp;", " ").replace("&amp;", "&").replace("&ast;", "*").replace("&#163;", "GBP ").split())
        if len(clean) <= 3500:
            return clean
        pat_pri = re.compile(r"((?:£|\$|€|GBP|USD|EUR|AUD|CAD|AED)\s*[\d,]{2,}\s*(?:per\s*week|pw|p/w|per\s*month|pm|per\s*year|p\.a\.|annual|semester))", re.I)
        pat_sec = re.compile(r"(accommodation|student hall|residence|dormitory|room rate|weekly rent|housing cost|catered|self-catered)", re.I)
        windows, seen, total_len = [], [], 0
        for pat in (pat_pri, pat_sec):
            for m in pat.finditer(clean):
                start = max(0, m.start() - 180)
                if any(abs(s - start) < 220 for s in seen):
                    continue
                chunk = clean[start:min(len(clean), m.end() + 360)]
                seen.append(start)
                windows.append(chunk)
                total_len += len(chunk) + 5
                if total_len >= 3500:
                    break
            if total_len >= 3500:
                break
        return (" ... ".join(windows) if windows else clean)[:3500]

    async def _process_acc_batch(uni_ids, sync_db: AsyncSession, progress_cb=None, run_token: str = ""):
        staged_cnt = 0
        res_list = []
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers=headers) as client:
            for idx_u, u_id in enumerate(uni_ids, start=1):
                if run_token and globals().get("_ACTIVE_ACC_TOKEN") != run_token:
                    break
                try:
                    u = (await sync_db.execute(select(University).where(University.id == u_id))).scalars().first()
                    if not u or not u.official_website:
                        continue
                    from urllib.parse import urljoin
                    parsed_url = urlparse(u.official_website)
                    origin = f"{parsed_url.scheme}://{parsed_url.netloc}"
                    candidates = (
                        [u.official_website]
                        if any(k in parsed_url.path.lower() for k in ("accommodation", "housing", "residence", "halls"))
                        else [
                            f"{origin}/accommodation/fees",
                            f"{origin}/accommodation/prices",
                            f"{origin}/study/accommodation",
                            f"{origin}/accommodation",
                            f"{origin}/housing/rates",
                            f"{origin}/housing",
                            f"{origin}/student-accommodation",
                            f"{origin}/student-life/housing",
                            f"{origin}/student-life/accommodation",
                            f"{origin}/residences",
                        ]
                    )
                    rent_hint_re = re.compile(
                        r"(?:£|\$|€|GBP|USD|EUR|AUD|CAD|CHF|NZD|SGD|AED)\s*[\d,]{2,5}(?:\.\d+)?\s*(?:per\s*week|pw|p/w|/\s*week|a\s*week|per\s*month|pm|p/m|/\s*month|per\s*year|p\.a\.|annual|/\s*year|per\s*semester)",
                        re.I,
                    )
                    target_url = candidates[0]
                    item_res = {"university": u.name, "url": target_url, "status": "FETCHED"}
                    try:
                        resp = None
                        best_overview = None
                        best_overview_url = None
                        for cand_url in candidates:
                            try:
                                r_try = await client.get(cand_url)
                            except Exception:
                                continue
                            if r_try.status_code < 400:
                                if best_overview is None:
                                    best_overview = r_try
                                    best_overview_url = cand_url
                                if rent_hint_re.search(re.sub(r"<[^>]+>", " ", r_try.text)):
                                    resp = r_try
                                    target_url = cand_url
                                    break
                        # If landing pages lacked actual rent figures, follow up to 4 internal fees/prices/rooms sub-links
                        if resp is None and best_overview is not None:
                            base_netloc = urlparse(best_overview_url).netloc.lower()
                            seen_sub = set()
                            sub_links = []
                            for m_href in re.finditer(r'href=["\']([^"\']+)["\']', best_overview.text, re.I):
                                hv = m_href.group(1).strip()
                                hvl = hv.lower()
                                if any(k in hvl for k in ("fee", "price", "cost", "rate", "room", "hall", "tariff", "option")) and any(
                                    k in hvl for k in ("accomm", "hous", "resid", "hall", "room", "fee", "price", "cost", "rate", "tariff")
                                ):
                                    du = urljoin(best_overview_url, hv).split("#")[0]
                                    if du.startswith("http") and du not in seen_sub and urlparse(du).netloc.lower() == base_netloc:
                                        if not any(du.lower().endswith(ext) for ext in (".pdf", ".jpg", ".png", ".zip", ".docx")):
                                            seen_sub.add(du)
                                            sub_links.append(du)
                            for du in sub_links[:4]:
                                try:
                                    d_resp = await client.get(du)
                                except Exception:
                                    continue
                                if d_resp.status_code < 400 and rent_hint_re.search(re.sub(r"<[^>]+>", " ", d_resp.text)):
                                    resp = d_resp
                                    target_url = du
                                    break
                            if resp is None:
                                resp = best_overview
                                target_url = best_overview_url
                        if (resp is None or resp.status_code >= 400) and u.official_website != target_url:
                            try:
                                home_resp = await client.get(u.official_website)
                            except Exception:
                                home_resp = None
                            if home_resp is not None and home_resp.status_code < 400:
                                resp = home_resp
                                target_url = u.official_website
                                for m_href in re.finditer(r'href=["\']([^"\']+)["\']', home_resp.text, re.I):
                                    href_val = m_href.group(1).strip()
                                    if any(k in href_val.lower() for k in ("accommodation", "housing", "hostel", "residence", "halls")):
                                        disc_url = urljoin(u.official_website, href_val).split("#")[0]
                                        if disc_url.startswith("http"):
                                            try:
                                                d_resp = await client.get(disc_url)
                                            except Exception:
                                                continue
                                            if d_resp.status_code < 400:
                                                resp = d_resp
                                                target_url = disc_url
                                                break
                        item_res["url"] = target_url
                        if resp is None or resp.status_code >= 400:
                            item_res["status"] = f"HTTP_{resp.status_code if resp is not None else 0}"
                            res_list.append(item_res)
                            continue
                        clean = _extract_housing_context(resp.text)
                        if not rent_hint_re.search(clean):
                            item_res["status"] = "NO_RENT_PRICES_ON_PAGE"
                            res_list.append(item_res)
                            continue
                        prompt = (
                            f"Extract ONLY explicitly stated university student ACCOMMODATION / HALL / DORM rent as JSON for '{u.name}'. "
                            f"NEVER extract tuition fees, application fees, or booking deposits. "
                            f"Keys: raw_rent (number or null), billing_unit ('per_week'|'per_month'|'per_semester'|'per_year'|null), "
                            f"currency (3-letter code or null), quote_snippet (verbatim rent sentence).\nText: {clean}"
                        )
                        await OllamaService.wait_if_interactive_busy()
                        ai_out = await OllamaService.generate(prompt=prompt, format_json=True, temperature=0.0, max_tokens=200, num_ctx=2048, timeout=35.0)
                        raw_json = ai_out.get("response", "{}") if isinstance(ai_out, dict) else "{}"
                        parsed = OllamaService._parse_json_safe(raw_json) if isinstance(raw_json, str) else (raw_json or {})
                        rent = parsed.get("raw_rent")
                        quote = str(parsed.get("quote_snippet") or "").strip()
                        if isinstance(rent, (int, float)) and rent > 0 and str(int(round(float(rent)))) in re.sub(r"[,\s]", "", clean):
                            from app.services.fee_validator import COUNTRY_DEFAULT_CURRENCY
                            default_curr = COUNTRY_DEFAULT_CURRENCY.get(u.country, "USD")
                            curr = str(parsed.get("currency") or default_curr).upper()[:10]
                            chk = normalize_and_validate_accommodation(float(rent), str(parsed.get("billing_unit") or "per_year"), curr, quote)
                            if chk["status"] == "verified":
                                staged_acc = float(chk["annual_accommodation_local"])
                                old_acc = float(getattr(u, "annual_accommodation_local", None) or 0.0)
                                if old_acc > 0 and abs(staged_acc - old_acc) < 1.0:
                                    item_res["status"] = "NO_CHANGE_SKIPPED"
                                else:
                                    r_hash = hashlib.sha256(f"ACC:{u.id}:{staged_acc}:{curr}:{quote}".encode()).hexdigest()
                                    existing_stg = (
                                        await sync_db.execute(
                                            select(CourseStaging)
                                            .where(CourseStaging.program_id == u.id)
                                            .where(CourseStaging.intake_status == "PENDING_ACC_REVIEW")
                                        )
                                    ).scalars().first()
                                    if existing_stg:
                                        existing_stg.annual_tuition_fee = staged_acc
                                        existing_stg.tuition_fee_currency = curr
                                        existing_stg.annual_tuition_fee_inr = CurrencyService.convert(staged_acc, curr, "INR")
                                        existing_stg.specialisation = (quote or "Verified from official housing page")[:200]
                                        existing_stg.source_url = target_url[:500]
                                        existing_stg.row_hash = r_hash
                                    else:
                                        sync_db.add(CourseStaging(
                                            program_id=u.id,
                                            source_file="OFFICIAL_ACC_DIFF",
                                            university_name=u.name,
                                            country=u.country,
                                            city=u.city or "Central",
                                            qs_ranking=u.qs_ranking,
                                            official_website=u.official_website or target_url,
                                            course_name="University Student Accommodation (Annual)",
                                            degree_level="HOUSING",
                                            specialisation=(quote or "Verified from official housing page")[:200],
                                            duration_months=12,
                                            tuition_fee_currency=curr,
                                            annual_tuition_fee=staged_acc,
                                            annual_tuition_fee_inr=CurrencyService.convert(staged_acc, curr, "INR"),
                                            intake_status="PENDING_ACC_REVIEW",
                                            source_url=target_url[:500],
                                            row_hash=r_hash,
                                        ))
                                    staged_cnt += 1
                                    item_res["status"] = f"STAGED ({curr} {staged_acc:,.0f}/yr)"
                            else:
                                sync_db.add(QuarantineLog(
                                    source_file="OFFICIAL_ACC_SCRAPE",
                                    row_number=0,
                                    program_id=u.id,
                                    error_code="ERR_ACCOMMODATION",
                                    error_reason=f"ERR_ACCOMMODATION: {chk['reason']}",
                                    raw_payload={"url": target_url, "extracted": parsed},
                                ))
                                item_res["status"] = f"QUARANTINED ({chk['reason'][:50]})"
                        else:
                            item_res["status"] = "NO_RENT_FOUND"
                    except Exception as ex:
                        item_res["status"] = f"SKIPPED ({str(ex)[:50]})"
                    res_list.append(item_res)
                finally:
                    if idx_u % 5 == 0:
                        try:
                            await sync_db.commit()
                        except Exception:
                            await sync_db.rollback()
                    if progress_cb:
                        progress_cb(idx_u, len(uni_ids), staged_cnt)
        await sync_db.commit()
        return staged_cnt, res_list

    uni_ids = [u.id for u in unis]
    if len(uni_ids) <= 15:
        staged, results = await _process_acc_batch(uni_ids, db)
        summary = f"Accommodation Sync: checked {len(results)} universities, staged {staged} housing updates for review"
        return {"status": "success", "mode": "builtin", "dispatched": len(results), "updated": staged, "message": summary, "results": results}

    run_token = datetime.now(timezone.utc).isoformat()
    globals()["_ACTIVE_ACC_TOKEN"] = run_token

    async def _acc_bg_worker(ids, tot_n, token):
        prog_file = "/tmp/rightfit_acc_progress.json"
        def _upd(done_n, t_n, stg_n):
            try:
                with open(prog_file, "w", encoding="utf-8") as pf:
                    json.dump({"summary": f"Running: checked {done_n} / {t_n} universities, staged {stg_n} for review..."}, pf)
            except Exception:
                pass
        _upd(0, tot_n, 0)
        try:
            async with AsyncSessionLocal() as bg_db:
                stg_t, bg_res = await _process_acc_batch(ids, bg_db, progress_cb=_upd, run_token=token)
                final_msg = f"Accommodation Sync Complete: checked {len(bg_res)} / {tot_n} universities, staged {stg_t} for review"
        except Exception as exc:
            final_msg = f"Accommodation Sync Stopped: {str(exc)[:100]}"
        try:
            with open(prog_file, "w", encoding="utf-8") as pf:
                json.dump({"summary": final_msg}, pf)
        except Exception:
            pass

    asyncio.create_task(_acc_bg_worker(uni_ids, len(uni_ids), run_token))
    return {"status": "success", "mode": "builtin_background", "dispatched": len(uni_ids), "updated": 0, "message": f"Running: started background accommodation sync for {len(uni_ids)} universities", "results": []}


@router.post("/n8n/accommodation-stop", summary="Stop Active Built-in Accommodation Sync")
async def stop_accommodation_sync(current_user: User = Depends(get_current_user)):
    globals()["_ACTIVE_ACC_TOKEN"] = None
    msg = "Stopped by user"
    try:
        with open("/tmp/rightfit_acc_progress.json", "w", encoding="utf-8") as pf:
            json.dump({"summary": msg}, pf)
    except Exception:
        pass
    return {"status": "stopped", "message": msg}


@router.get("/staging-accommodation", summary="List Pending University Accommodation Updates for Review")
async def list_staging_accommodation(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.university import CourseStaging, University

    stg_rows = (
        await db.execute(
            select(CourseStaging)
            .where(CourseStaging.intake_status == "PENDING_ACC_REVIEW")
            .order_by(CourseStaging.created_at.desc())
            .limit(100)
        )
    ).scalars().all()
    uni_ids = [r.program_id for r in stg_rows if r.program_id]
    uni_map = {}
    if uni_ids:
        uni_rows = (await db.execute(select(University).where(University.id.in_(uni_ids)))).scalars().all()
        uni_map = {u.id: u for u in uni_rows}
    items = []
    for r in stg_rows:
        u = uni_map.get(r.program_id)
        items.append({
            "id": r.id,
            "university_id": r.program_id,
            "university_name": r.university_name,
            "country": r.country,
            "old_acc": float(getattr(u, "annual_accommodation_local", None) or 0.0) if u else 0.0,
            "old_currency": (getattr(u, "accommodation_currency", None) or r.tuition_fee_currency) if u else r.tuition_fee_currency,
            "new_acc": float(r.annual_tuition_fee or 0.0),
            "new_currency": r.tuition_fee_currency,
            "quote_snippet": r.specialisation or "",
            "source_url": r.source_url,
        })
    sync_summary = None
    prog_file = "/tmp/rightfit_acc_progress.json"
    if os.path.exists(prog_file):
        try:
            with open(prog_file, "r", encoding="utf-8") as pf:
                sync_summary = json.load(pf).get("summary")
            if sync_summary and sync_summary.startswith("Running:") and not globals().get("_ACTIVE_ACC_TOKEN"):
                sync_summary = f"Stopped ({sync_summary.replace('Running: ', '')})"
        except Exception:
            pass
    return {"status": "success", "count": len(items), "items": items, "sync_summary": sync_summary}


@router.post("/staging-accommodation/reject-all", summary="Reject All Pending Accommodation Updates")
async def reject_all_staging_accommodation(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from sqlalchemy import delete
    from app.models.university import CourseStaging

    res = await db.execute(delete(CourseStaging).where(CourseStaging.intake_status == "PENDING_ACC_REVIEW"))
    await db.commit()
    return {"status": "rejected_all", "deleted": int(res.rowcount or 0)}


@router.post("/staging-accommodation/{staging_id}/approve", summary="Approve & Promote Staged Accommodation Fee")
async def approve_staging_accommodation(
    staging_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.university import CourseStaging, University

    stg = (await db.execute(select(CourseStaging).where(CourseStaging.id == staging_id))).scalars().first()
    if not stg:
        raise HTTPException(status_code=404, detail="Staged accommodation update not found.")
    if stg.source_file == "CITY_LIVING_DIFF":
        cfg = load_settings()
        overrides = cfg.get("city_living_benchmarks", {})
        ov_key = f"{(stg.country or '').strip().lower()}::{(stg.city or '').strip().lower()}"
        overrides[ov_key] = {
            "country": stg.country,
            "city": stg.city,
            "monthly_rent_local": round(float(stg.annual_tuition_fee or 0.0) / 12.0, 2),
            "currency": (stg.tuition_fee_currency or "GBP").strip().upper(),
            "source": "UNIVERSITY_LIVING" if "UNIVERSITY_LIVING" in str(stg.specialisation or "").upper() else "LIVE_PBSA",
            "source_url": stg.source_url,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        cfg["city_living_benchmarks"] = overrides
        save_settings(cfg)
        await db.delete(stg)
        await db.commit()
        return {"status": "promoted", "city_key": ov_key}

    uni = (await db.execute(select(University).where(University.id == stg.program_id))).scalars().first()
    if not uni:
        raise HTTPException(status_code=404, detail="Target university not found.")
    if stg.annual_tuition_fee and float(stg.annual_tuition_fee) > 0:
        uni.annual_accommodation_local = float(stg.annual_tuition_fee)
        uni.accommodation_currency = (stg.tuition_fee_currency or "GBP").strip().upper()
    if stg.source_url:
        uni.accommodation_source_url = stg.source_url[:500]
    uni.accommodation_verified_at = datetime.now(timezone.utc)
    await db.delete(stg)
    await db.commit()
    return {"status": "promoted", "university_id": uni.id}


@router.post("/staging-accommodation/{staging_id}/reject", summary="Reject Staged Accommodation Update")
async def reject_staging_accommodation(
    staging_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.university import CourseStaging

    stg = (await db.execute(select(CourseStaging).where(CourseStaging.id == staging_id))).scalars().first()
    if not stg:
        raise HTTPException(status_code=404, detail="Staged accommodation update not found.")
    await db.delete(stg)
    await db.commit()
    return {"status": "rejected", "staging_id": staging_id}


@router.get("/staging-fees", summary="List Pending Official Fee Updates for Admin Review")
async def list_staging_fees(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.models.university import Course, CourseStaging

    stg_rows = (
        await db.execute(
            select(CourseStaging)
            .where(CourseStaging.intake_status == "PENDING_REVIEW")
            .order_by(CourseStaging.created_at.desc())
            .limit(100)
        )
    ).scalars().all()

    course_ids = [r.program_id for r in stg_rows if r.program_id]
    live_map = {}
    if course_ids:
        live_rows = (await db.execute(select(Course).where(Course.id.in_(course_ids)))).scalars().all()
        live_map = {c.id: c for c in live_rows}

    items = []
    for r in stg_rows:
        live = live_map.get(r.program_id)
        items.append({
            "id": r.id,
            "course_id": r.program_id,
            "university_name": r.university_name,
            "course_name": r.course_name,
            "country": r.country,
            "old_fee": float(live.annual_tuition_fee) if live and live.annual_tuition_fee is not None else 0.0,
            "old_spring_fee": float(getattr(live, "spring_tuition_fee", None) or 0.0) if live else 0.0,
            "old_currency": live.tuition_fee_currency if live else r.tuition_fee_currency,
            "old_app_fee": float(live.application_fee_amount) if live and live.application_fee_amount is not None else 0.0,
            "new_fee": float(r.annual_tuition_fee or 0.0),
            "new_spring_fee": float(getattr(r, "spring_tuition_fee", None) or 0.0),
            "new_currency": r.tuition_fee_currency,
            "new_app_fee": float(r.application_fee_amount or 0.0),
            "new_app_currency": r.application_fee_currency or r.tuition_fee_currency,
            "quote_snippet": r.specialisation or "",
            "source_url": r.source_url,
            "source_file": r.source_file,
            "partner_locked": bool(live and live.confidence_level == "VERIFIED_PARTNER"),
            "fetched_at": r.created_at.isoformat() if r.created_at else None,
        })
    sync_summary = None
    prog_file = "/tmp/rightfit_sync_progress.json"
    if os.path.exists(prog_file):
        try:
            with open(prog_file, "r", encoding="utf-8") as pf:
                sync_summary = json.load(pf).get("summary")
            if sync_summary and sync_summary.startswith("Running:") and not globals().get("_ACTIVE_SYNC_TOKEN"):
                sync_summary = f"Stopped ({sync_summary.replace('Running: ', '')})"
        except Exception:
            pass
    return {"status": "success", "count": len(items), "items": items, "sync_summary": sync_summary}


@router.post("/staging-fees/{staging_id}/approve", summary="Approve & Promote Staged Fee Diff to Live Catalog")
async def approve_staging_fee(
    staging_id: str,
    force: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from datetime import datetime, timezone
    from app.models.university import Course, CourseStaging
    from app.services.currency_service import CurrencyService

    stg = (await db.execute(select(CourseStaging).where(CourseStaging.id == staging_id))).scalars().first()
    if not stg:
        raise HTTPException(status_code=404, detail="Staged fee update not found.")
    course = (await db.execute(select(Course).where(Course.id == stg.program_id))).scalars().first()
    if not course:
        raise HTTPException(status_code=404, detail="Target course not found.")
    if course.confidence_level == "VERIFIED_PARTNER" and not force:
        raise HTTPException(status_code=409, detail="Course is Partner-Locked (VERIFIED_PARTNER). Pass force=true to override.")

    now = datetime.now(timezone.utc)
    if stg.annual_tuition_fee and float(stg.annual_tuition_fee) > 0:
        curr = (stg.tuition_fee_currency or course.tuition_fee_currency or "GBP").strip().upper()
        course.annual_tuition_fee = float(stg.annual_tuition_fee)
        course.tuition_fee_currency = curr
        course.annual_tuition_fee_inr = CurrencyService.convert(float(stg.annual_tuition_fee), curr, "INR")
        course.tuition_tbd = False
    if getattr(stg, "spring_tuition_fee", None) and float(stg.spring_tuition_fee) > 0:
        course.spring_tuition_fee = float(stg.spring_tuition_fee)
    if stg.application_fee_amount is not None and float(stg.application_fee_amount) > 0:
        course.application_fee_amount = float(stg.application_fee_amount)
        if stg.application_fee_currency:
            course.application_fee_currency = stg.application_fee_currency
    if stg.application_deadline_fall:
        course.application_deadline_fall = stg.application_deadline_fall
    if getattr(stg, "application_deadline_spring", None):
        course.application_deadline_spring = stg.application_deadline_spring
    if stg.source_url:
        course.source_url = stg.source_url
    if course.confidence_level != "VERIFIED_PARTNER":
        course.confidence_level = "VERIFIED_OFFICIAL"
    course.last_verified_at = now
    course.updated_at = now
    await db.delete(stg)
    await db.commit()
    return {"status": "promoted", "course_id": course.id}


@router.post("/staging-fees/reject-all", summary="Reject & Clear All Pending Staged Fee Diffs")
async def reject_all_staging_fees(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from sqlalchemy import delete
    from app.models.university import CourseStaging

    res = await db.execute(delete(CourseStaging).where(CourseStaging.intake_status == "PENDING_REVIEW"))
    await db.commit()
    return {"status": "rejected_all", "deleted": int(res.rowcount or 0)}


@router.post("/staging-fees/{staging_id}/reject", summary="Reject & Discard Staged Fee Diff")
async def reject_staging_fee(
    staging_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.models.university import CourseStaging

    stg = (await db.execute(select(CourseStaging).where(CourseStaging.id == staging_id))).scalars().first()
    if not stg:
        raise HTTPException(status_code=404, detail="Staged fee update not found.")
    await db.delete(stg)
    await db.commit()
    return {"status": "rejected", "staging_id": staging_id}


@router.get("/city-living-benchmarks", summary="List Place (City/Country) Living Cost Benchmarks")
async def list_city_living_benchmarks(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.university import University
    from app.services.accommodation_service import AccommodationService

    rows = (
        await db.execute(
            select(University.country, University.city, func.count(University.id).label("uni_count"))
            .where(~University.country.ilike("%search and selection%"))
            .group_by(University.country, University.city)
            .order_by(func.count(University.id).desc())
            .limit(500)
        )
    ).all()
    grouped: Dict[tuple, int] = {}
    for country, city, uni_count in rows:
        if not country or not city:
            continue
        clean_city = re.sub(r",\s*(england|scotland|wales|ireland|uk)$", "", city.strip(), flags=re.I).strip()
        clean_city = clean_city.replace("İstanbul", "Istanbul").replace("Ras Al-Khaimah", "Ras Al Khaimah")
        if clean_city.lower() == "newcastle upon tyne":
            clean_city = "Newcastle"
        if clean_city.lower() in ("online", "remote", "distance", "united kingdom", "uk", "england", "various", "various, uk") or clean_city.count(",") >= 2:
            continue
        gk = (country.strip(), clean_city)
        grouped[gk] = grouped.get(gk, 0) + int(uni_count or 0)

    _REGION_ONLY_LABELS = frozenset({
        "île-de-france", "ile-de-france", "new south wales", "victoria",
        "queensland", "western australia", "australian capital territory",
        "south australia", "leinster", "munster", "lombardy", "surrey",
        "brandenburg", "selangor", "malta", "uusimaa",
        "auvergne-rhône-alpes", "bavaria", "bremen", "johor",
        "bedfordshire", "essex",
    })
    items = []
    for (country, city), uni_count in sorted(grouped.items(), key=lambda x: x[1], reverse=True):
        b = AccommodationService.get_live_accommodation_benchmark(country=country, city=city)
        is_region = city.lower() in _REGION_ONLY_LABELS and not (city.lower() == "victoria" and country.lower() == "canada")
        items.append({
            "country": b["country"],
            "city": city,
            "granularity": "region" if is_region else "city",
            "uni_count": uni_count,
            "currency": b["currency"],
            "monthly_rent_local": b["monthly_accommodation_local"],
            "annual_living_local": b["total_living_annual_local"],
            "annual_living_inr": b["total_living_annual_inr"],
            "living_source": b.get("living_source", "City Tier Benchmark"),
            "source_url": b.get("source_url"),
            "visa_floor_note": b.get("visa_housing_requirement", ""),
        })
    return {"status": "success", "count": len(items), "items": items}


@router.put("/city-living-benchmarks", summary="Save Place (City/Country) Monthly Rent Override")
async def save_city_living_benchmark(
    payload: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
):
    country = str(payload.get("country") or "").strip()
    city = str(payload.get("city") or "").strip()
    monthly_rent = float(payload.get("monthly_rent_local") or 0.0)
    if not country or not city or monthly_rent <= 0:
        raise HTTPException(status_code=400, detail="Valid country, city, and monthly_rent_local > 0 are required.")
    cfg = load_settings()
    overrides = cfg.get("city_living_benchmarks", {})
    ov_key = f"{country.lower()}::{city.lower()}"
    overrides[ov_key] = {
        "country": country,
        "city": city,
        "monthly_rent_local": round(monthly_rent, 2),
        "updated_by": current_user.full_name if current_user else "Admin",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    cfg["city_living_benchmarks"] = overrides
    save_settings(cfg)
    return {"status": "saved", "city_key": ov_key, "monthly_rent_local": round(monthly_rent, 2)}


_LIVINGCOST_FLAT_COUNTRIES = frozenset({"australia", "ireland", "united-arab-emirates"})
_LIVINGCOST_CITY_ALIASES = {
    "new-york-city": "new-york",
    "nyc": "new-york",
    "washington-d-c": "washington-dc",
    "st-andrews": "saint-andrews",
    "muenchen": "munich",
}


def _extract_livingcost_rent_usd(full_clean: str):
    """Extract USD monthly 1-bed apartment rent from livingcost.org cleaned text."""
    if not full_clean:
        return None, ""
    m_idx = re.search(r"(?:1\s+bedroom\s+apartment|cheap\s+1\s+bedroom|rent\s*&\s*utilities)", full_clean, re.I)
    window = full_clean[max(0, m_idx.start() - 120):m_idx.start() + 3500] if m_idx else full_clean[:4000]
    patterns = (
        r"Cheap\s+1\s+bedroom\s+apartment[^$]{0,80}\$\s*([\d,]+(?:\.\d+)?)",
        r"1\s+bedroom\s+apartment\s+outside[^$]{0,80}\$\s*([\d,]+(?:\.\d+)?)",
        r"1\s+bedroom\s+apartment\s+in\s+city\s+center[^$]{0,80}\$\s*([\d,]+(?:\.\d+)?)",
    )
    for pat in patterns:
        m = re.search(pat, window, re.I)
        if m:
            try:
                val = float(m.group(1).replace(",", ""))
                if val > 0:
                    return val, m.group(0).strip()
            except ValueError:
                continue
    return None, ""


async def _resolve_livingcost_url(client, c_slug: str, city_slug: str, index_cache: Dict[str, Dict[str, str]]) -> str:
    """Resolve livingcost.org city URL, supporting regional paths (/cost/{country}/{region}/{city})."""
    alias_slug = _LIVINGCOST_CITY_ALIASES.get(city_slug, city_slug)
    if c_slug in _LIVINGCOST_FLAT_COUNTRIES:
        return f"https://livingcost.org/cost/{c_slug}/{alias_slug}"

    if c_slug not in index_cache:
        city_map: Dict[str, str] = {}
        try:
            idx_resp = await client.get(f"https://livingcost.org/cost/{c_slug}")
            if idx_resp.status_code < 400:
                html = idx_resp.text or ""
                # Match regional city URLs first: /cost/{c_slug}/{region}/{city}
                for reg, city in re.findall(
                    rf"https://livingcost\.org/cost/{re.escape(c_slug)}/([a-z0-9-]{{2,8}})/([a-z0-9-]+)",
                    html,
                    re.I,
                ):
                    key = city.lower()
                    if key not in city_map:
                        city_map[key] = f"https://livingcost.org/cost/{c_slug}/{reg.lower()}/{key}"
                # Also match flat 2-segment URLs: /cost/{c_slug}/{city}
                for seg in re.findall(
                    rf"https://livingcost\.org/cost/{re.escape(c_slug)}/([a-z0-9-]+)(?=[\"'/\s])",
                    html,
                    re.I,
                ):
                    key = seg.lower()
                    if key not in city_map and len(key) > 3:
                        city_map[key] = f"https://livingcost.org/cost/{c_slug}/{key}"
        except Exception:
            city_map = {}
        index_cache[c_slug] = city_map

    c_map = index_cache[c_slug]
    return (
        c_map.get(city_slug)
        or c_map.get(alias_slug)
        or f"https://livingcost.org/cost/{c_slug}/{alias_slug}"
    )


@router.post("/city-living-benchmarks/sync", summary="Fetch & Stage Place Living Costs by City via LivingCost + Ollama")
async def sync_city_living_benchmarks(
    payload: Optional[Dict[str, Any]] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import hashlib
    import httpx
    from app.models.university import University, CourseStaging
    from app.services.accommodation_service import AccommodationService, should_stage_living_diff
    from app.services.currency_service import CurrencyService
    from app.services.fee_validator import normalize_and_validate_accommodation
    from app.services.ollama_service import OllamaService

    body = payload or {}
    limit = max(1, min(150, int(body.get("limit") or 10)))
    country_filter = str(body.get("country") or "").strip()
    allow_livingcost = bool(body.get("allow_livingcost") or str(body.get("source") or "").strip().lower() == "livingcost")
    use_webhook = bool(body.get("use_webhook"))
    pbsa_webhook_url = (load_settings().get("n8n_workflow", {}).get("pbsa_webhook_url") or "").strip()

    # Default trusted source: University Living PBSA SSR JSON (country-wise + city/area-wise).
    # Crowdsourced livingcost.org 1-bedroom private flats stay disabled unless explicitly opted in.
    if not allow_livingcost:
        from app.services.pbsa_parser import (
            parse_university_living_city_index,
            parse_university_living_html,
            resolve_university_living_url,
        )

        q = (
            select(University.country, University.city, func.count(University.id).label("cnt"))
            .group_by(University.country, University.city)
            .order_by(func.count(University.id).desc())
        )
        if country_filter:
            q = q.where(func.lower(University.country) == country_filter.lower())
        rows_meta = (await db.execute(q)).all()

        cities_payload = [
            {"city": (c or "").split(",")[0].strip(), "country": (co or "").strip(), "uni_count": int(cnt)}
            for co, c, cnt in rows_meta
            if co and c
            and (c or "").split(",")[0].strip().lower() not in ("central", "online", "remote")
            and (
                (c or "").split(",")[0].strip().lower() != (co or "").strip().lower()
                or (co or "").strip().lower() in ("singapore", "monaco", "hong kong", "luxembourg")
            )
        ]
        # Prioritize cities that do NOT already have a live University Living override so every sync covers fresh cities
        saved_ov = load_settings().get("city_living_benchmarks", {})
        cities_payload.sort(
            key=lambda x: (
                1 if "universityliving.com" in str((saved_ov.get(f"{x['country'].lower()}::{x['city'].lower()}") or {}).get("source_url") or "") else 0,
                -x["uni_count"],
            )
        )
        if use_webhook and pbsa_webhook_url.startswith("http"):
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    wh_resp = await client.post(pbsa_webhook_url, json={"country": country_filter or None, "cities": cities_payload[:limit]})
                return {
                    "status": "dispatched" if wh_resp.status_code < 400 else "error",
                    "dispatched": len(cities_payload[:limit]),
                    "updated": 0,
                    "source": "PBSA_WEBHOOK",
                    "message": f"Dispatched {len(cities_payload[:limit])} cities to PBSA webhook (HTTP {wh_resp.status_code}).",
                    "results": [{"place": f"{x['city']}, {x['country']}", "status": f"DISPATCHED_PBSA ({wh_resp.status_code})"} for x in cities_payload[:limit]],
                }
            except Exception as ex:
                return {
                    "status": "error",
                    "dispatched": 0,
                    "updated": 0,
                    "source": "PBSA_WEBHOOK",
                    "message": f"PBSA webhook dispatch failed: {str(ex)[:100]}",
                    "results": [],
                }

        ul_headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
        staged_ul = 0
        skipped_ul = 0
        quarantined_ul = 0
        seen_ul = set()
        results_ul = []
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers=ul_headers) as client:
            city_index = {}
            try:
                hp = await client.get("https://www.universityliving.com/")
                if hp.status_code < 400:
                    city_index = parse_university_living_city_index(hp.text)
            except Exception:
                city_index = {}

            for item_meta in cities_payload:
                if len(results_ul) >= limit:
                    break
                co = item_meta["country"]
                bc = item_meta["city"]
                dedup_key = (co.lower(), bc.lower())
                if dedup_key in seen_ul:
                    continue
                ul_url = resolve_university_living_url(co, bc, city_index)
                if not ul_url:
                    continue
                seen_ul.add(dedup_key)
                item_res = {"place": f"{bc}, {co}", "url": ul_url, "provider": "UNIVERSITY_LIVING", "status": "FETCHED"}
                try:
                    resp = await client.get(ul_url)
                    if resp.status_code >= 400:
                        item_res["status"] = f"HTTP_{resp.status_code}"
                        results_ul.append(item_res)
                        continue
                    parsed_ul = parse_university_living_html(resp.text, co, bc, ul_url)
                    if not parsed_ul:
                        item_res["status"] = "NO_PBSA_LISTINGS"
                        results_ul.append(item_res)
                        continue

                    bench = AccommodationService.get_live_accommodation_benchmark(country=co, city=bc)
                    target_curr = bench["currency"]
                    src_curr = parsed_ul["currency"]
                    mo_rent = float(parsed_ul["monthly_rent_local"])
                    if src_curr != target_curr:
                        mo_rent = float(CurrencyService.convert(mo_rent, src_curr, target_curr))

                    chk = normalize_and_validate_accommodation(
                        raw_amount=mo_rent,
                        billing_unit="per_month",
                        currency=target_curr,
                        quote_snippet=parsed_ul["quote_snippet"],
                    )
                    if chk["status"] == "quarantined":
                        quarantined_ul += 1
                        item_res["status"] = f"QUARANTINED ({chk['reason'][:45]})"
                        results_ul.append(item_res)
                        continue

                    annual_rent = float(chk["annual_accommodation_local"])
                    old_annual = float(bench.get("annual_accommodation_local") or 0.0)
                    decision, staged_rent = should_stage_living_diff(
                        existing_annual_local=old_annual,
                        living_source=bench.get("living_source") or "",
                        new_annual_local=annual_rent,
                        source_type="PBSA_API",
                        visa_floor_local=0.0,
                    )
                    if decision != "PENDING_ACC_REVIEW":
                        if decision.startswith("QUARANTINED"):
                            quarantined_ul += 1
                        else:
                            skipped_ul += 1
                        item_res["status"] = f"{decision} ({target_curr} {round(annual_rent / 12):,}/mo)"
                        item_res["areas"] = parsed_ul["areas"]
                        results_ul.append(item_res)
                        continue

                    non_rent_annual = float(bench.get("non_rent_annual_local") if bench.get("non_rent_annual_local") is not None else max(0.0, float(bench["total_living_annual_local"]) - old_annual))
                    visa_floor = float(bench.get("visa_floor_local") or 0.0)
                    total_annual = round(max(staged_rent + non_rent_annual, visa_floor), 2)
                    total_inr = CurrencyService.convert(total_annual, target_curr, "INR")
                    ov_key = f"{co.lower()}::{bc.lower()}"
                    quote_val = f"[UNIVERSITY_LIVING, n={parsed_ul['sample_size']}] {parsed_ul['quote_snippet']}"[:200]
                    r_hash = hashlib.sha256(f"CITY:{ov_key}:UNIVERSITY_LIVING:{staged_rent}".encode()).hexdigest()

                    existing_stg = (
                        await db.execute(
                            select(CourseStaging)
                            .where(CourseStaging.program_id == ov_key[:120])
                            .where(CourseStaging.source_file == "CITY_LIVING_DIFF")
                            .where(CourseStaging.intake_status == "PENDING_ACC_REVIEW")
                        )
                    ).scalars().first()
                    if existing_stg:
                        existing_stg.annual_tuition_fee = staged_rent
                        existing_stg.spring_tuition_fee = total_annual
                        existing_stg.tuition_fee_currency = target_curr
                        existing_stg.annual_tuition_fee_inr = total_inr
                        existing_stg.specialisation = quote_val
                        existing_stg.source_url = ul_url[:500]
                        existing_stg.row_hash = r_hash
                    else:
                        db.add(CourseStaging(
                            program_id=ov_key[:120],
                            source_file="CITY_LIVING_DIFF",
                            university_name=f"{bc}, {co}",
                            country=co,
                            city=bc,
                            official_website=ul_url,
                            course_name=f"Place Living Cost — {bc} (PBSA Median Rent)",
                            degree_level="PLACE_LIVING",
                            specialisation=quote_val,
                            duration_months=12,
                            tuition_fee_currency=target_curr,
                            annual_tuition_fee=staged_rent,
                            spring_tuition_fee=total_annual,
                            annual_tuition_fee_inr=total_inr,
                            intake_status="PENDING_ACC_REVIEW",
                            source_url=ul_url[:500],
                            row_hash=r_hash,
                        ))
                    staged_ul += 1
                    item_res["status"] = f"STAGED ({target_curr} {round(staged_rent / 12):,}/mo | n={parsed_ul['sample_size']})"
                    item_res["areas"] = parsed_ul["areas"]
                except Exception as ex:
                    item_res["status"] = f"SKIPPED ({str(ex)[:45]})"
                results_ul.append(item_res)

        await db.commit()
        scope_note = f" in {country_filter}" if country_filter else ""
        return {
            "status": "success",
            "source": "UNIVERSITY_LIVING",
            "amberstudent_status": "PARTNER_API_REQUIRED (HTTP 202 bot gate — push via POST /api/v1/settings/city-living-benchmarks/ingest)",
            "dispatched": len(results_ul),
            "updated": staged_ul,
            "skipped": skipped_ul,
            "quarantined": quarantined_ul,
            "message": f"University Living PBSA Sync{scope_note}: checked {len(results_ul)} cities, staged {staged_ul} updates for review (skipped {skipped_ul})",
            "results": results_ul,
        }

    rows = (
        await db.execute(
            select(University.country, University.city, func.count(University.id).label("cnt"))
            .group_by(University.country, University.city)
            .order_by(func.count(University.id).desc())
        )
    ).all()

    slug_country = {
        "united kingdom": "united-kingdom",
        "united states": "united-states",
        "germany": "germany",
        "ireland": "ireland",
        "canada": "canada",
        "australia": "australia",
        "united arab emirates": "united-arab-emirates",
    }
    staged = 0
    skipped_verified = 0
    results = []
    seen_city_slugs = set()
    index_cache: Dict[str, Dict[str, str]] = {}
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=headers) as client:
        for country, city, _ in rows:
            if len(results) >= limit:
                break
            if not country or not city:
                continue
            c_slug = slug_country.get(country.strip().lower())
            base_city = city.split(",")[0].strip()
            city_slug = re.sub(r"[^a-z0-9]+", "-", base_city.lower()).strip("-")
            if not c_slug or not city_slug or city_slug in ("central", "online", "remote") or (c_slug, city_slug) in seen_city_slugs:
                continue
            seen_city_slugs.add((c_slug, city_slug))
            bench = AccommodationService.get_live_accommodation_benchmark(country=country, city=base_city)
            if bench.get("living_source") == "Verified Place Override":
                pre_dec, _ = should_stage_living_diff(
                    existing_annual_local=float(bench.get("annual_accommodation_local") or 0.0),
                    living_source=bench.get("living_source") or "",
                    new_annual_local=max(float(bench.get("annual_accommodation_local") or 0.0), 1.0),
                    source_type="LIVINGCOST",
                    visa_floor_local=0.0,
                )
                if pre_dec == "SKIPPED_VERIFIED_OVERRIDE":
                    skipped_verified += 1
                    continue
            url = await _resolve_livingcost_url(client, c_slug, city_slug, index_cache)
            item_res = {"place": f"{base_city}, {country}", "url": url, "status": "FETCHED"}
            try:
                resp = await client.get(url)
                if resp.status_code >= 400:
                    item_res["status"] = f"HTTP_{resp.status_code}"
                    results.append(item_res)
                    continue
                full_clean = re.sub(r"<(script|style|noscript|svg|nav|header|footer|aside)[^>]*>.*?</\1>", " ", resp.text, flags=re.S | re.I)
                full_clean = " ".join(re.sub(r"<[^>]+>", " ", full_clean).replace("&nbsp;", " ").split())
                m_rent_idx = re.search(r"(?:1\s+bedroom\s+apartment|cheap\s+1\s+bedroom|rent\s*&\s*utilities)", full_clean, re.I)
                if m_rent_idx:
                    start_i = max(0, m_rent_idx.start() - 120)
                    clean = full_clean[start_i:start_i + 3500]
                else:
                    clean = full_clean[:3500]

                curr = bench["currency"]
                # Deterministic regex extraction matching livingcost.org's live rent table
                rent, quote_txt = _extract_livingcost_rent_usd(full_clean)
                ex_curr = "USD"
                if rent is None:
                    prompt = (
                        f"Extract ONLY the monthly rent for a shared student flat or room outside center (if shown, else 1-bedroom) in {base_city}, {country} from the text below. "
                        f"NOTE: '$' on livingcost.org is USD unless AUD/CAD/NZD/SGD is explicitly written. "
                        f"Keys: monthly_rent (number or null), currency (3-letter code e.g. 'USD' for '$', or null), quote_snippet (verbatim sentence).\nText: {clean}"
                    )
                    await OllamaService.wait_if_interactive_busy()
                    ai_out = await OllamaService.generate(prompt=prompt, format_json=True, temperature=0.0, max_tokens=160, num_ctx=2048, timeout=30.0)
                    parsed = OllamaService._parse_json_safe(ai_out.get("response", "{}") if isinstance(ai_out, dict) else "{}")
                    rent = parsed.get("monthly_rent")
                    quote_txt = str(parsed.get("quote_snippet") or "")
                    ex_curr = str(parsed.get("currency") or "").upper()[:10]
                    if not ex_curr or ("$" in quote_txt and not re.search(r"\b(AUD|CAD|NZD|SGD|A\$|C\$|S\$)\b", quote_txt, re.I)):
                        ex_curr = "USD"

                if isinstance(rent, (int, float)) and rent > 0 and str(int(round(float(rent)))) in re.sub(r"[,\s]", "", full_clean):
                    if ex_curr != curr:
                        rent = CurrencyService.convert(float(rent), ex_curr, curr)
                    chk = normalize_and_validate_accommodation(float(rent), "per_month", curr, quote_txt)
                    if chk["status"] == "verified":
                        annual_rent = float(chk["annual_accommodation_local"])
                        old_annual = float(bench.get("annual_accommodation_local") or 0.0)
                        decision, staged_rent = should_stage_living_diff(
                            existing_annual_local=old_annual,
                            living_source=bench.get("living_source") or "",
                            new_annual_local=annual_rent,
                            source_type="LIVINGCOST",
                            visa_floor_local=0.0,
                        )
                        if decision == "SKIPPED_VERIFIED_OVERRIDE":
                            item_res["status"] = "SKIPPED_VERIFIED_OVERRIDE"
                            results.append(item_res)
                            continue
                        if decision == "SKIPPED_NO_SIGNIFICANT_CHANGE":
                            item_res["status"] = f"NO_CHANGE_SKIPPED ({curr} {round(annual_rent/12):,}/mo)"
                            results.append(item_res)
                            continue
                        if decision != "PENDING_ACC_REVIEW":
                            item_res["status"] = "QUARANTINED (Invalid annual rent)"
                            results.append(item_res)
                            continue
                        non_rent_annual = float(bench.get("non_rent_annual_local") if bench.get("non_rent_annual_local") is not None else max(0.0, float(bench["total_living_annual_local"]) - float(bench["annual_accommodation_local"])))
                        visa_floor = float(bench.get("visa_floor_local") or 0.0)
                        total_annual = max(staged_rent + non_rent_annual, visa_floor)
                        ov_key = f"{country.strip().lower()}::{base_city.lower()}"
                        r_hash = hashlib.sha256(f"CITY:{ov_key}:{staged_rent}".encode()).hexdigest()
                        existing_stg = (
                            await db.execute(
                                select(CourseStaging)
                                .where(CourseStaging.program_id == ov_key[:120])
                                .where(CourseStaging.source_file == "CITY_LIVING_DIFF")
                                .where(CourseStaging.intake_status == "PENDING_ACC_REVIEW")
                            )
                        ).scalars().first()
                        quote_val = str(quote_txt or f"{base_city} monthly rent")[:200]
                        if existing_stg:
                            existing_stg.annual_tuition_fee = staged_rent
                            existing_stg.spring_tuition_fee = total_annual
                            existing_stg.tuition_fee_currency = curr
                            existing_stg.annual_tuition_fee_inr = CurrencyService.convert(total_annual, curr, "INR")
                            existing_stg.specialisation = quote_val
                            existing_stg.source_url = url[:500]
                            existing_stg.row_hash = r_hash
                        else:
                            db.add(CourseStaging(
                                program_id=ov_key[:120],
                                source_file="CITY_LIVING_DIFF",
                                university_name=f"{base_city}, {country}",
                                country=country,
                                city=base_city,
                                official_website=url,
                                course_name=f"Place Living Cost — {base_city} (Annual Rent)",
                                degree_level="PLACE_LIVING",
                                specialisation=quote_val,
                                duration_months=12,
                                tuition_fee_currency=curr,
                                annual_tuition_fee=staged_rent,
                                spring_tuition_fee=total_annual,
                                annual_tuition_fee_inr=CurrencyService.convert(total_annual, curr, "INR"),
                                intake_status="PENDING_ACC_REVIEW",
                                source_url=url[:500],
                                row_hash=r_hash,
                            ))
                        staged += 1
                        item_res["status"] = f"STAGED ({curr} {round(staged_rent/12):,}/mo | {curr} {round(total_annual):,}/yr)"
                    else:
                        item_res["status"] = f"QUARANTINED ({chk['reason'][:45]})"
                else:
                    item_res["status"] = "NO_RENT_FOUND"
            except Exception as ex:
                item_res["status"] = f"SKIPPED ({str(ex)[:45]})"
            results.append(item_res)
    await db.commit()
    skip_note = f" (bypassed {skipped_verified} verified overrides)" if skipped_verified else ""
    return {
        "status": "success",
        "dispatched": len(results),
        "updated": staged,
        "skipped_verified": skipped_verified,
        "message": f"Place Living Sync: checked {len(results)} cities{skip_note}, staged {staged} updates for review",
        "results": results,
    }


class CityLivingIngestItem(BaseModel):
    city: str
    country: str
    currency: Optional[str] = None
    monthly_rent_local: Optional[float] = None
    annual_rent_local: Optional[float] = None
    raw_rent: Optional[float] = None
    billing_unit: Optional[str] = None
    source_type: str = "PBSA_API"
    provider: Optional[str] = None
    source_url: Optional[str] = None
    quote_snippet: Optional[str] = None
    sample_size: Optional[int] = None
    areas: Optional[List[Dict[str, Any]]] = None


class CityLivingIngestPayload(BaseModel):
    items: List[CityLivingIngestItem]


@router.post("/city-living-benchmarks/ingest", summary="Ingest Trusted City PBSA / Partner Rent Feeds from n8n")
async def ingest_city_living_benchmarks(
    payload: CityLivingIngestPayload,
    x_n8n_secret: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
):
    import hashlib
    from app.models.university import CourseStaging, QuarantineLog
    from app.services.accommodation_service import AccommodationService, should_stage_living_diff
    from app.services.currency_service import CurrencyService
    from app.services.fee_validator import normalize_and_validate_accommodation

    cfg = load_settings()
    expected_secret = (cfg.get("n8n_workflow", {}).get("auth_secret") or "").strip()
    if expected_secret and (x_n8n_secret or "").strip() != expected_secret:
        raise HTTPException(status_code=401, detail="Invalid X-N8N-Secret header")

    staged = 0
    skipped = 0
    quarantined = 0
    results = []

    for item in payload.items:
        country = (item.country or "").strip()
        base_city = (item.city or "").split(",")[0].strip()
        source_type = (item.source_type or "PBSA_API").strip().upper()
        if not country or not base_city or base_city.lower() in ("central", "online", "remote"):
            skipped += 1
            results.append({"place": f"{base_city}, {country}", "status": "SKIPPED_INVALID_PLACE"})
            continue

        bench = AccommodationService.get_live_accommodation_benchmark(country=country, city=base_city)
        target_curr = bench["currency"]
        input_curr = (item.currency or target_curr).strip().upper()[:10]

        if item.annual_rent_local is not None:
            raw_amt = item.annual_rent_local
            unit = "per_year"
        elif item.monthly_rent_local is not None:
            raw_amt = item.monthly_rent_local
            unit = "per_month"
        else:
            raw_amt = item.raw_rent
            unit = item.billing_unit or "per_month"

        if raw_amt is None:
            quarantined += 1
            results.append({"place": f"{base_city}, {country}", "status": "QUARANTINED (Missing rent amount)"})
            continue

        converted_amt = float(raw_amt)
        if input_curr != target_curr and converted_amt > 0:
            try:
                converted_amt = float(CurrencyService.convert(converted_amt, input_curr, target_curr))
            except Exception as ex:
                quarantined += 1
                results.append({"place": f"{base_city}, {country}", "status": f"QUARANTINED (FX failed: {str(ex)[:40]})"})
                continue

        chk = normalize_and_validate_accommodation(
            raw_amount=converted_amt,
            billing_unit=unit,
            currency=target_curr,
            quote_snippet=item.quote_snippet or "",
        )
        if chk["status"] == "quarantined":
            db.add(QuarantineLog(
                source_file=f"CITY_INGEST_{source_type}"[:100],
                row_number=0,
                program_id=f"{country.lower()}::{base_city.lower()}"[:120],
                error_code="ERR_CITY_LIVING",
                error_reason=f"ERR_CITY_LIVING: {chk['reason']}",
                raw_payload=item.model_dump(),
            ))
            quarantined += 1
            results.append({"place": f"{base_city}, {country}", "status": f"QUARANTINED ({chk['reason'][:60]})"})
            continue

        annual_rent = float(chk["annual_accommodation_local"])
        old_annual = float(bench.get("annual_accommodation_local") or 0.0)
        decision, staged_rent = should_stage_living_diff(
            existing_annual_local=old_annual,
            living_source=bench.get("living_source") or "",
            new_annual_local=annual_rent,
            source_type=source_type,
            visa_floor_local=0.0,
        )
        if decision != "PENDING_ACC_REVIEW":
            if decision.startswith("QUARANTINED"):
                quarantined += 1
            else:
                skipped += 1
            results.append({"place": f"{base_city}, {country}", "status": decision, "source_type": source_type})
            continue

        non_rent_annual = float(bench.get("non_rent_annual_local") if bench.get("non_rent_annual_local") is not None else max(0.0, float(bench["total_living_annual_local"]) - old_annual))
        visa_floor = float(bench.get("visa_floor_local") or 0.0)
        total_annual = round(max(staged_rent + non_rent_annual, visa_floor), 2)
        total_inr = CurrencyService.convert(total_annual, target_curr, "INR")

        ov_key = f"{country.lower()}::{base_city.lower()}"
        src_url = (item.source_url or "").strip()[:500]
        prov_label = (item.provider or source_type).strip().upper()
        n_tag = f", n={item.sample_size}" if item.sample_size else ""
        area_preview = ""
        if item.areas:
            top_a = [
                f"{a.get('area')} ({target_curr} {round(float(a.get('monthly_rent_local') or 0)):,}/mo)"
                for a in item.areas[:3]
                if isinstance(a, dict) and a.get("area") and float(a.get("monthly_rent_local") or 0) > 0
            ]
            if top_a:
                area_preview = " | Areas: " + ", ".join(top_a)
        base_quote = (item.quote_snippet or f"Median student rent ({prov_label})").strip()
        if area_preview and "Areas:" not in base_quote:
            base_quote = base_quote + area_preview
        quote_val = f"[{prov_label}{n_tag}] {base_quote}"[:200]
        r_hash = hashlib.sha256(f"CITY:{ov_key}:{prov_label}:{staged_rent}".encode()).hexdigest()

        existing_stg = (
            await db.execute(
                select(CourseStaging)
                .where(CourseStaging.program_id == ov_key[:120])
                .where(CourseStaging.source_file == "CITY_LIVING_DIFF")
                .where(CourseStaging.intake_status == "PENDING_ACC_REVIEW")
            )
        ).scalars().first()
        if existing_stg:
            existing_stg.annual_tuition_fee = staged_rent
            existing_stg.spring_tuition_fee = total_annual
            existing_stg.tuition_fee_currency = target_curr
            existing_stg.annual_tuition_fee_inr = total_inr
            existing_stg.specialisation = quote_val
            if src_url:
                existing_stg.source_url = src_url
            existing_stg.row_hash = r_hash
        else:
            db.add(CourseStaging(
                program_id=ov_key[:120],
                source_file="CITY_LIVING_DIFF",
                university_name=f"{base_city}, {country}",
                country=country,
                city=base_city,
                official_website=src_url or f"https://pbsa-feed/{ov_key}",
                course_name=f"Place Living Cost — {base_city} (Annual Rent)",
                degree_level="PLACE_LIVING",
                specialisation=quote_val,
                duration_months=12,
                tuition_fee_currency=target_curr,
                annual_tuition_fee=staged_rent,
                spring_tuition_fee=total_annual,
                annual_tuition_fee_inr=total_inr,
                intake_status="PENDING_ACC_REVIEW",
                source_url=src_url or None,
                row_hash=r_hash,
            ))
        staged += 1
        results.append({
            "place": f"{base_city}, {country}",
            "status": "PENDING_ACC_REVIEW",
            "source_type": source_type,
            "provider": prov_label,
            "monthly_rent_local": round(staged_rent / 12.0, 2),
            "annual_living_local": total_annual,
            "currency": target_curr,
            "areas": item.areas or [],
        })

    await db.commit()
    return {
        "status": "success",
        "received": len(payload.items),
        "staged": staged,
        "skipped": skipped,
        "quarantined": quarantined,
        "results": results,
    }


@router.get("/staging-fees/export-csv", summary="Download CSV of Tuition & Application Fee Staging / Catalog")
async def export_staging_fees_csv(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import csv
    import io
    from fastapi.responses import StreamingResponse
    from app.models.university import Course, CourseStaging, University

    stg_rows = (
        await db.execute(
            select(CourseStaging)
            .where(CourseStaging.intake_status == "PENDING_REVIEW")
            .order_by(CourseStaging.created_at.desc())
            .limit(2000)
        )
    ).scalars().all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Status", "University", "Country", "Course", "Old_Fall_Tuition", "New_Fall_Tuition",
        "New_Spring_Tuition", "Currency", "Old_App_Fee", "New_App_Fee", "App_Fee_Currency",
        "Fall_Deadline", "Spring_Deadline", "Official_Page_URL", "Quote_Evidence",
    ])

    if stg_rows:
        c_ids = [r.program_id for r in stg_rows if r.program_id]
        live_map = {}
        if c_ids:
            live_rows = (await db.execute(select(Course).where(Course.id.in_(c_ids)))).scalars().all()
            live_map = {c.id: c for c in live_rows}
        for r in stg_rows:
            live = live_map.get(r.program_id)
            writer.writerow([
                "PENDING_REVIEW",
                r.university_name,
                r.country,
                r.course_name,
                live.annual_tuition_fee if live else "",
                r.annual_tuition_fee,
                getattr(r, "spring_tuition_fee", "") or "",
                r.tuition_fee_currency,
                live.application_fee_amount if live else "",
                r.application_fee_amount,
                r.application_fee_currency or r.tuition_fee_currency,
                r.application_deadline_fall or "",
                getattr(r, "application_deadline_spring", "") or "",
                r.source_url or "",
                r.specialisation or "",
            ])
    else:
        live_pairs = (
            await db.execute(
                select(Course, University)
                .join(University, Course.university_id == University.id)
                .order_by(University.qs_ranking.asc().nullslast())
                .limit(500)
            )
        ).all()
        for c, u in live_pairs:
            writer.writerow([
                c.confidence_level or "LIVE_CATALOG",
                u.name,
                u.country,
                c.course_name,
                c.annual_tuition_fee,
                c.annual_tuition_fee,
                getattr(c, "spring_tuition_fee", "") or "",
                c.tuition_fee_currency,
                c.application_fee_amount,
                c.application_fee_amount,
                c.application_fee_currency or c.tuition_fee_currency,
                c.application_deadline_fall or "",
                getattr(c, "application_deadline_spring", "") or "",
                c.source_url or u.official_website or "",
                "Live catalog record (no pending queue items)",
            ])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="rightfit_tuition_fee_verification.csv"'},
    )


@router.get("/city-living-benchmarks/export-csv", summary="Download CSV of Place (City) Living Cost Benchmarks & Pending Queue")
async def export_city_living_csv(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import csv
    import io
    from fastapi.responses import StreamingResponse
    from app.models.university import CourseStaging, University
    from app.services.accommodation_service import AccommodationService

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Status", "City", "Country", "Universities_Count", "Currency",
        "Monthly_Rent_Local", "Annual_Living_Local", "Annual_Living_INR",
        "Source", "Source_URL", "Quote_or_Visa_Floor",
    ])

    stg_rows = (
        await db.execute(
            select(CourseStaging)
            .where(CourseStaging.intake_status == "PENDING_ACC_REVIEW")
            .order_by(CourseStaging.created_at.desc())
            .limit(500)
        )
    ).scalars().all()
    for r in stg_rows:
        m_rent = round(float(r.annual_tuition_fee or 0.0) / 12.0, 2)
        b_ref = AccommodationService.get_live_accommodation_benchmark(country=r.country, city=r.city)
        non_rent = max(0.0, float(b_ref["total_living_annual_local"]) - float(b_ref["annual_accommodation_local"]))
        tot_local = float(getattr(r, "spring_tuition_fee", None) or max(float(r.annual_tuition_fee or 0.0) + non_rent, float(b_ref.get("visa_floor_local") or 0.0)))
        from app.services.currency_service import CurrencyService
        tot_inr = CurrencyService.convert(tot_local, r.tuition_fee_currency, "INR")
        writer.writerow([
            "PENDING_REVIEW",
            r.city,
            r.country,
            "",
            r.tuition_fee_currency,
            m_rent,
            round(tot_local, 2),
            tot_inr,
            r.source_file,
            r.source_url or "",
            r.specialisation or "",
        ])

    rows = (
        await db.execute(
            select(University.country, University.city, func.count(University.id).label("uni_count"))
            .group_by(University.country, University.city)
            .order_by(func.count(University.id).desc())
            .limit(200)
        )
    ).all()
    grouped: Dict[tuple, int] = {}
    for country, city, uni_count in rows:
        if not country or not city:
            continue
        clean_city = re.sub(r",\s*(england|scotland|wales|ireland|uk)$", "", city.strip(), flags=re.I).strip()
        clean_city = clean_city.replace("İstanbul", "Istanbul").replace("Ras Al-Khaimah", "Ras Al Khaimah")
        if clean_city.lower() == "newcastle upon tyne":
            clean_city = "Newcastle"
        if clean_city.lower() in ("online", "remote", "distance", "united kingdom", "uk", "england", "various", "various, uk") or clean_city.count(",") >= 2:
            continue
        gk = (country.strip(), clean_city)
        grouped[gk] = grouped.get(gk, 0) + int(uni_count or 0)

    for (country, city), uni_count in sorted(grouped.items(), key=lambda x: x[1], reverse=True):
        b = AccommodationService.get_live_accommodation_benchmark(country=country, city=city)
        writer.writerow([
            "ACTIVE_BENCHMARK",
            city,
            b["country"],
            uni_count,
            b["currency"],
            b["monthly_accommodation_local"],
            b["total_living_annual_local"],
            b["total_living_annual_inr"],
            b.get("living_source", "City Tier Benchmark"),
            b.get("source_url") or "",
            b.get("visa_housing_requirement", ""),
        ])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="rightfit_place_living_costs.csv"'},
    )
