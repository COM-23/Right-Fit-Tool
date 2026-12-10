import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class CounsellorAssessment(Base):
    __tablename__ = "counsellor_assessments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id = Column(String(36), ForeignKey("students.id"), unique=True, nullable=False)
    counsellor_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    student_overview = Column(Text, nullable=False)
    strengths_analysis = Column(JSON, default=list)
    weaknesses_analysis = Column(JSON, default=list)
    opportunities_analysis = Column(JSON, default=list)
    risks_analysis = Column(JSON, default=list)
    counsellor_next_steps = Column(JSON, default=list)
    university_matches_analysis = Column(JSON, nullable=True)
    financial_analysis = Column(JSON, nullable=True)
    roadmap_analysis = Column(JSON, nullable=True)
    ai_model = Column(String(100), nullable=True)
    approval_status = Column(String(50), default="PENDING_REVIEW")  # PENDING_REVIEW, APPROVED, REVISION_REQUESTED
    counsellor_notes = Column(Text, nullable=True)
    signed_off_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    student = relationship("Student", back_populates="assessment")
    counsellor = relationship("User")
