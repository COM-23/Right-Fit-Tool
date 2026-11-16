import os
import json
import time
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.models.user import User
from app.models.student import Student
from app.models.university import Course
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
        "branch_name": "Bangalore Central (BLR-01)",
        "branch_code": "BLR-01",
        "state_jurisdiction": "Karnataka, India",
        "lead_compliance_officer": "Priya Sharma (Senior Advisor)",
        "official_email": "blr.central@learnoverseas.com",
        "phone": "+91 80 4567 8900",
        "dpdp_status": "Fully Enforced",
        "ukvi_status": "Verified",
        "fiduciary_gate_status": "Active HITL"
    }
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


@router.get("/diagnostics", summary="Live system diagnostics & health statistics")
async def get_system_diagnostics(db: AsyncSession = Depends(get_db)):
    students_count = await db.scalar(select(func.count(Student.id))) or 0
    users_count = await db.scalar(select(func.count(User.id))) or 0
    courses_count = await db.scalar(select(func.count(Course.id))) or 0
    uptime = round(time.time() - START_TIME, 1)

    return {
        "status": "OPERATIONAL",
        "uptime_seconds": uptime,
        "database": {
            "type": "SQLite 3 (Async Engine)",
            "total_students": students_count,
            "total_staff_users": users_count,
            "total_accredited_courses": courses_count
        },
        "support_portal": {
            "url": "https://it.learnoverseas.co.in",
            "sla": "< 2 Hours Resolution",
            "helpline": "+91 80 4567 8900 (Ext. 404)",
            "status": "ONLINE"
        },
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
