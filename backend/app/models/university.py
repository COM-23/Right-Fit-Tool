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
    initial_deposit_required = Column(Float, default=0.0)

    # Admission Requirements & Cutoffs
    min_ug_percentage = Column(Float, nullable=False)
    min_ielts_overall = Column(Float, nullable=True)
    min_ielts_subscore = Column(Float, nullable=True)
    min_toefl_overall = Column(Integer, nullable=True)
    min_pte_overall = Column(Integer, nullable=True)
    gre_required = Column(Boolean, default=False)
    min_gre_quant = Column(Integer, nullable=True)
    gmat_required = Column(Boolean, default=False)
    max_backlogs_allowed = Column(Integer, default=10)
    max_academic_gap_years = Column(Float, default=5.0)
    work_experience_min_months = Column(Integer, default=0)

    # Deadlines & Intakes
    application_deadline_fall = Column(String(50), nullable=True)
    application_deadline_spring = Column(String(50), nullable=True)
    intake_availability = Column(JSON, default=list)

    # Provenance Tracking
    source_url = Column(String(500), nullable=False)
    last_verified_at = Column(DateTime, default=utc_now)
    confidence_level = Column(String(30), default="VERIFIED_OFFICIAL")  # VERIFIED_OFFICIAL, VERIFIED_PARTNER, AGGREGATED

    university = relationship("University", back_populates="courses")
    recommendations = relationship("Recommendation", back_populates="course")
