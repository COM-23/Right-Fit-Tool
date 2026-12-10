import os
import json
import time
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, status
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
    save_settings(settings)
    OllamaService.save_config(endpoint, model)

    health = await OllamaService.check_health()
    return {
        "status": "success",
        "mode": mode,
        "endpoint": endpoint,
        "model": model,
        "label": label,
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
