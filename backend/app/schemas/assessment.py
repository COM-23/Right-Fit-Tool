from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class SWOTAnalysis(BaseModel):
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    opportunities: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)


class CounsellorAssessmentResponse(BaseModel):
    id: str
    student_id: str
    counsellor_id: Optional[str] = None
    student_overview: str
    swot: SWOTAnalysis
    prioritized_next_steps: List[str] = Field(default_factory=list)
    university_matches_analysis: Optional[Dict[str, Any]] = None
    financial_analysis: Optional[Dict[str, Any]] = None
    roadmap_analysis: Optional[Dict[str, Any]] = None
    ai_model: Optional[str] = None
    engine_version: Optional[str] = None
    evaluation_snapshot: Optional[Dict[str, Any]] = None
    latency_ms: Optional[int] = None
    approval_status: str  # PENDING_REVIEW, APPROVED, REVISION_REQUESTED
    counsellor_notes: Optional[str] = None
    signed_off_at: Optional[datetime] = None
    created_at: datetime


class CounsellorSignOffRequest(BaseModel):
    student_id: str
    action: str = Field(..., description="APPROVE or REQUEST_REVISION")
    counsellor_notes: Optional[str] = None
    confirmed_recommendation_ids: List[str] = Field(default_factory=list, description="Approved course list")
