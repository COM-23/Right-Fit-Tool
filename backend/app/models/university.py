import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class University(Base):
    __tablename__ = "universities"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), unique=True, nullable=False, index=True)
    country = Column(String(100), nullable=False, index=True)
    city = Column(String(100), nullable=False)
    qs_ranking = Column(Integer, nullable=True)
    official_website = Column(String(500), nullable=False)
    public_or_private = Column(String(30), default="PUBLIC")
    accreditations = Column(JSON, default=list)
    campus_setting = Column(String(50), default="URBAN")
    annual_accommodation_local = Column(Float, nullable=True)
    accommodation_currency = Column(String(10), nullable=True)
    accommodation_source_url = Column(String(500), nullable=True)
    accommodation_verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime, default=utc_now)

    courses = relationship("Course", back_populates="university", cascade="all, delete-orphan")


class Course(Base):
    __tablename__ = "courses"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    university_id = Column(String(36), ForeignKey("universities.id"), nullable=False)
    course_name = Column(String(255), nullable=False, index=True)
    degree_level = Column(String(50), nullable=False)  # POSTGRADUATE, UNDERGRADUATE
    specialisation = Column(String(200), nullable=True)
    duration_months = Column(Integer, nullable=False)
    tuition_fee_currency = Column(String(10), nullable=False)
    annual_tuition_fee = Column(Float, nullable=False)
    annual_tuition_fee_inr = Column(Float, nullable=False)
    spring_tuition_fee = Column(Float, nullable=True)
    initial_deposit_required = Column(Float, default=0.0)

    # Admission Requirements & Cutoffs
    program_id = Column(String(120), nullable=True, index=True)
    min_10th_pct = Column(Float, nullable=True)
    min_12th_pct = Column(Float, nullable=True)
    min_ug_percentage = Column(Float, nullable=False)
    min_pg_pct = Column(Float, nullable=True)
    min_ielts_overall = Column(Float, nullable=True)
    min_ielts_subscore = Column(Float, nullable=True)
    min_toefl_overall = Column(Float, nullable=True)
    min_pte_overall = Column(Float, nullable=True)
    min_duolingo_overall = Column(Integer, nullable=True)
    accepts_det = Column(Boolean, default=False)
    is_moi_waiver = Column(Boolean, default=False)
    gre_required = Column(Boolean, default=False)
    min_gre_quant = Column(Integer, nullable=True)
    gmat_required = Column(Boolean, default=False)
    max_backlogs_allowed = Column(Integer, default=10)
    max_academic_gap_years = Column(Float, default=5.0)
    work_experience_min_months = Column(Integer, default=0)
    accepts_any_background = Column(Boolean, default=False)
    is_pathway_program = Column(Boolean, default=False)
    tuition_tbd = Column(Boolean, default=False)

    # Deadlines, Fees & Intakes
    application_deadline_fall = Column(String(50), nullable=True)
    application_deadline_spring = Column(String(50), nullable=True)
    intake_availability = Column(JSON, default=list)
    intake_status = Column(String(20), default="OPEN")
    application_fee_amount = Column(Float, default=0.0)
    application_fee_currency = Column(String(10), nullable=True)
    app_fee_waiver_available = Column(Boolean, default=False)

    # Provenance & Delta Sync Tracking
    source_url = Column(String(500), nullable=False)
    last_verified_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    confidence_level = Column(String(30), default="VERIFIED_OFFICIAL")  # VERIFIED_OFFICIAL, VERIFIED_PARTNER, AGGREGATED
    row_hash = Column(String(64), nullable=True, index=True)
    needs_ai_remediation = Column(Boolean, default=False)

    # Deterministic Right-Fit Guardrail Columns
    verification_status = Column(String(40), nullable=False, default="NEEDS_MANUAL_REVIEW")
    is_conversion = Column(Integer, nullable=False, default=0)
    awarding_body_type = Column(String(30), default="DEGREE_GRANTING")
    subfield_tags = Column(JSON, default=list)
    admission_pathways_json = Column(JSON, nullable=True)
    max_cleared_backlogs = Column(Integer, nullable=True)
    core_cs_backlog_cap = Column(Integer, nullable=True)
    min_last_2yr_pct = Column(Float, nullable=True)
    min_ug_gpa_4 = Column(Float, nullable=True)
    gre_policy = Column(String(30), default="UNKNOWN")
    gre_quant_min = Column(Integer, nullable=True)
    gre_verbal_min = Column(Integer, nullable=True)
    gre_awa_min = Column(Float, nullable=True)
    fee_academic_year = Column(String(20), nullable=True)
    fee_basis = Column(String(20), nullable=True)
    priority_deadline = Column(String(20), nullable=True)
    final_deadline = Column(String(20), nullable=True)
    fee_lock_deadline = Column(String(20), nullable=True)
    delivery_mode = Column(String(20), default="ON_CAMPUS")
    visa_eligible = Column(Integer, default=1)
    required_prereqs_json = Column(JSON, nullable=True)
    gre_admitted_q_avg = Column(Integer, nullable=True)
    gre_advisory_note = Column(String(255), nullable=True)
    selectivity_band = Column(String(20), nullable=True)

    university = relationship("University", back_populates="courses")
    recommendations = relationship("Recommendation", back_populates="course")


class CourseStaging(Base):
    """Temporary staging table for atomic CSV ingestion before upserting to courses."""
    __tablename__ = "courses_staging"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    program_id = Column(String(120), nullable=False, index=True)
    source_file = Column(String(120), nullable=False)
    university_name = Column(String(255), nullable=False)
    country = Column(String(100), nullable=False)
    city = Column(String(100), nullable=False)
    qs_ranking = Column(Integer, nullable=True)
    official_website = Column(String(500), nullable=False)
    course_name = Column(String(255), nullable=False)
    degree_level = Column(String(50), nullable=False)
    specialisation = Column(String(200), nullable=True)
    duration_months = Column(Integer, default=12)
    tuition_fee_currency = Column(String(10), default="GBP")
    annual_tuition_fee = Column(Float, default=0.0)
    annual_tuition_fee_inr = Column(Float, default=0.0)
    spring_tuition_fee = Column(Float, nullable=True)
    initial_deposit_required = Column(Float, default=0.0)
    tuition_tbd = Column(Boolean, default=False)
    min_10th_pct = Column(Float, nullable=True)
    min_12th_pct = Column(Float, nullable=True)
    min_ug_percentage = Column(Float, default=60.0)
    min_pg_pct = Column(Float, nullable=True)
    min_ielts_overall = Column(Float, nullable=True)
    min_ielts_subscore = Column(Float, nullable=True)
    min_toefl_overall = Column(Float, nullable=True)
    min_pte_overall = Column(Float, nullable=True)
    min_duolingo_overall = Column(Integer, nullable=True)
    accepts_det = Column(Boolean, default=False)
    is_moi_waiver = Column(Boolean, default=False)
    gre_required = Column(Boolean, default=False)
    gmat_required = Column(Boolean, default=False)
    max_backlogs_allowed = Column(Integer, default=10)
    max_academic_gap_years = Column(Float, default=5.0)
    work_experience_min_months = Column(Integer, default=0)
    accepts_any_background = Column(Boolean, default=False)
    is_pathway_program = Column(Boolean, default=False)
    application_deadline_fall = Column(String(50), nullable=True)
    application_deadline_spring = Column(String(50), nullable=True)
    intake_availability = Column(JSON, default=list)
    intake_status = Column(String(20), default="OPEN")
    application_fee_amount = Column(Float, default=0.0)
    application_fee_currency = Column(String(10), nullable=True)
    app_fee_waiver_available = Column(Boolean, default=False)
    source_url = Column(String(500), nullable=False)
    fee_academic_year = Column(String(20), nullable=True)
    fee_basis = Column(String(30), nullable=True)
    includes_fees = Column(Boolean, nullable=True)
    quote_snippet = Column(Text, nullable=True)
    checked_at = Column(DateTime, nullable=True)
    review_status = Column(String(30), nullable=True)
    row_hash = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime, default=utc_now)


class CountryVisaFloor(Base):
    """Versioned mandatory visa financial floors and milestone templates."""
    __tablename__ = "country_visa_floors"

    country = Column(String(100), primary_key=True)
    currency = Column(String(10), nullable=False)
    annual_living_floor_outer = Column(Float, nullable=False)
    annual_living_floor_metro = Column(Float, nullable=False)
    monthly_living_outer = Column(Float, nullable=False)
    monthly_living_metro = Column(Float, nullable=False)
    upfront_tuition_min_local = Column(Float, default=0.0)
    travel_buffer_local = Column(Float, default=0.0)
    visa_fee_local = Column(Float, default=0.0)
    effective_date = Column(String(20), nullable=False)
    mandate_summary = Column(Text, nullable=False)
    psw_summary = Column(Text, nullable=True)
    milestones_json = Column(Text, nullable=True)


class QuarantineLog(Base):
    """Stores rejected or malformed CSV rows with exact error code and reason."""
    __tablename__ = "quarantine_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_file = Column(String(200), nullable=False, index=True)
    row_number = Column(Integer, nullable=False)
    program_id = Column(String(120), nullable=True)
    error_code = Column(String(60), nullable=False, index=True)
    error_reason = Column(Text, nullable=False)
    raw_payload = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utc_now)
