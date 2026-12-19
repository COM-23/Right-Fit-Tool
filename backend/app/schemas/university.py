from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


class UniversityBase(BaseModel):
    id: str
    name: str
    country: str
    city: str
    qs_ranking: Optional[int] = None
    official_website: str
    public_or_private: Literal["PUBLIC", "PRIVATE"] = "PUBLIC"
    accreditations: List[str] = Field(default_factory=list)


class CourseBase(BaseModel):
    id: str
    university_id: str
    university_name: str
    country: str
    city: str
    qs_ranking: Optional[int] = None
    course_name: str
    degree_level: str
    specialisation: Optional[str] = None
    duration_months: int
    tuition_fee_currency: str
    annual_tuition_fee: float
    annual_tuition_fee_inr: float
    initial_deposit_required: float = 0.0
    
    # Admission cutoffs
    min_ug_percentage: float
    min_ielts_overall: Optional[float] = None
    min_ielts_subscore: Optional[float] = None
    min_toefl_overall: Optional[float] = None
    min_pte_overall: Optional[float] = None
    gre_required: bool = False
    min_gre_quant: Optional[int] = None
    gmat_required: bool = False
    max_backlogs_allowed: int = 10
    max_academic_gap_years: float = 5.0
    work_experience_min_months: int = 0
    
    application_deadline_fall: Optional[str] = None
    application_deadline_spring: Optional[str] = None
    intake_availability: List[str] = Field(default_factory=list)
    
    source_url: str
    last_verified_at: datetime
    confidence_level: Literal["VERIFIED_OFFICIAL", "VERIFIED_PARTNER", "CATALOG_IMPORTED", "ESTIMATED_PARTNER_FEE", "UNVERIFIED_FEE_CHECK_OFFICIAL", "AGGREGATED"]
