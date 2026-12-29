import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Date, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Student(Base):
    __tablename__ = "students"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    crm_lead_id = Column(String(100), unique=True, nullable=False, index=True)
    assigned_counsellor_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    phone = Column(String(50), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    nationality = Column(String(100), default="Indian")
    current_city = Column(String(100), nullable=True)
    marital_status = Column(String(30), default="SINGLE")      # SINGLE, MARRIED, OTHER
    passport_status = Column(String(30), default="UNKNOWN")  # VALID, EXPIRED_RENEWING, NOT_AVAILABLE, UNKNOWN
    passport_validity = Column(String(40), nullable=True)    # VALID_5_10Y, VALID_2_4Y, VALID_1_2Y, VALID_6_12M, UNDER_6M, MINOR_5Y_OR_18, NOT_SURE_VALID
    passport_expiry = Column(Date, nullable=True)
    status = Column(String(50), default="INTAKE_RECEIVED")  # INTAKE_RECEIVED, ANALYZING, PENDING_REVIEW, APPROVED, ACTIVE_ROADMAP
    consent_recorded = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    # Relationships
    academics = relationship("StudentAcademics", back_populates="student", uselist=False, cascade="all, delete-orphan")
    examinations = relationship("StudentExamination", back_populates="student", cascade="all, delete-orphan")
    preferences = relationship("StudentPreferences", back_populates="student", uselist=False, cascade="all, delete-orphan")
    financials = relationship("StudentFinancials", back_populates="student", uselist=False, cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="student", cascade="all, delete-orphan")
    assessment = relationship("CounsellorAssessment", back_populates="student", uselist=False, cascade="all, delete-orphan")
    roadmap = relationship("Roadmap", back_populates="student", uselist=False, cascade="all, delete-orphan")


class StudentAcademics(Base):
    __tablename__ = "student_academics"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id = Column(String(36), ForeignKey("students.id"), unique=True, nullable=False)
    highest_qualification = Column(String(100), nullable=False)
    completion_year = Column(Integer, nullable=False)
    stream_specialisation = Column(String(150), nullable=False)
    tenth_percentage = Column(Float, nullable=True)
    twelfth_percentage = Column(Float, nullable=True)
    undergraduate_gpa = Column(Float, nullable=True)
    undergraduate_scale = Column(Float, default=10.0)
    undergraduate_percentage = Column(Float, nullable=True)
    postgraduate_gpa = Column(Float, nullable=True)
    postgraduate_percentage = Column(Float, nullable=True)
    active_backlogs = Column(Integer, default=0)
    total_backlogs_history = Column(Integer, default=0)
    core_cs_backlogs = Column(Integer, default=0)
    last_2yr_pct = Column(Float, nullable=True)
    academic_status = Column(String(20), nullable=True)  # 'PURSUING' | 'COMPLETED'
    academic_gap_years = Column(Float, default=0.0)
    gap_explanation = Column(Text, nullable=True)
    work_experience_months = Column(Integer, default=0)
    work_experience_details = Column(Text, nullable=True)

    student = relationship("Student", back_populates="academics")


class StudentExamination(Base):
    __tablename__ = "student_examinations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id = Column(String(36), ForeignKey("students.id"), nullable=False)
    exam_type = Column(String(30), nullable=False)  # IELTS, TOEFL, PTE, GRE, GMAT, SAT, ACT
    status = Column(String(30), nullable=False)     # COMPLETED, BOOKED, NOT_ATTEMPTED, EXEMPTED
    exam_date = Column(Date, nullable=True)
    overall_score = Column(Float, nullable=True)
    score_sub_reading = Column(Float, nullable=True)
    score_sub_writing = Column(Float, nullable=True)
    score_sub_listening = Column(Float, nullable=True)
    score_sub_speaking = Column(Float, nullable=True)
    score_sub_quant = Column(Float, nullable=True)
    score_sub_verbal = Column(Float, nullable=True)
    score_sub_awa = Column(Float, nullable=True)

    student = relationship("Student", back_populates="examinations")


class StudentPreferences(Base):
    __tablename__ = "student_preferences"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id = Column(String(36), ForeignKey("students.id"), unique=True, nullable=False)
    preferred_course = Column(String(200), nullable=False)
    preferred_specialisation = Column(String(200), nullable=True)
    career_objectives = Column(Text, nullable=True)
    target_intake_season = Column(String(30), default="FALL")
    target_intake_year = Column(Integer, nullable=False)
    preferred_countries = Column(JSON, default=list)
    preferred_cities = Column(JSON, default=list)
    preferred_university_type = Column(String(50), default="ANY")
    preferred_course_duration = Column(String(50), default="ANY")
    part_time_work_required = Column(Boolean, default=True)
    post_study_work_priority = Column(String(30), default="HIGH")

    student = relationship("Student", back_populates="preferences")


class StudentFinancials(Base):
    __tablename__ = "student_financials"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id = Column(String(36), ForeignKey("students.id"), unique=True, nullable=False)
    total_family_budget_inr = Column(Float, nullable=False)
    annual_budget_inr = Column(Float, nullable=False)
    loan_required = Column(Boolean, default=False)
    loan_amount_needed_inr = Column(Float, default=0.0)
    loan_eligibility_status = Column(String(50), default="UNKNOWN")
    financial_sponsor = Column(String(100), default="PARENTS")
    sponsorship_capacity_inr = Column(Float, default=0.0)
    has_property_collateral = Column(Boolean, default=False)
    is_orphan_applicant = Column(Boolean, default=False)
    student_co_applicant_status = Column(String(40), default="PARENTS_AVAILABLE")
    is_currently_salaried = Column(Boolean, default=False)
    monthly_salary_inr = Column(Float, default=0.0)
    loan_plan_details = Column(JSON, nullable=True)

    student = relationship("Student", back_populates="financials")
