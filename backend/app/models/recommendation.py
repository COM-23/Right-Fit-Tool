import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Boolean, DateTime, ForeignKey, JSON, Text, Integer
from sqlalchemy.orm import relationship
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id = Column(String(36), ForeignKey("students.id"), nullable=False)
    course_id = Column(String(36), ForeignKey("courses.id"), nullable=False)
    category = Column(String(50), nullable=False)  # SAFE, MODERATE, COMPETITIVE, POTENTIALLY_ELIGIBLE
    matching_score = Column(Float, nullable=False)  # 0 - 100
    academic_match_status = Column(String(50), nullable=False)  # EXCEEDS, MEETS, DEFICIT
    exam_match_status = Column(String(50), nullable=False)      # EXCEEDS, MEETS, DEFICIT, NOT_ATTEMPTED
    financial_match_status = Column(String(50), nullable=False) # FEASIBLE, STRETCH, INSUFFICIENT
    eligibility_explanation = Column(Text, nullable=False)
    missing_requirements = Column(JSON, default=list)
    is_counsellor_approved = Column(Boolean, default=False)
    counsellor_override_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    student = relationship("Student", back_populates="recommendations")
    course = relationship("Course", back_populates="recommendations")
    improvements = relationship("ProfileImprovement", back_populates="recommendation", cascade="all, delete-orphan")


class ProfileImprovement(Base):
    __tablename__ = "profile_improvements"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    recommendation_id = Column(String(36), ForeignKey("recommendations.id"), nullable=False)
    parameter_name = Column(String(100), nullable=False)
    current_value = Column(String(100), nullable=False)
    required_value = Column(String(100), nullable=False)
    gap_description = Column(Text, nullable=False)
    is_achievable = Column(Boolean, nullable=False)  # True for exams, funds; False for past marks
    recommended_action = Column(Text, nullable=False)
    estimated_time_weeks = Column(Integer, nullable=False)
    expected_outcome = Column(Text, nullable=False)

    recommendation = relationship("Recommendation", back_populates="improvements")
