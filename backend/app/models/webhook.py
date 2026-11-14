import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, JSON, Text, Boolean
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source = Column(String(50), default="SUPERLEAP_CRM")
    event_type = Column(String(100), default="STUDENT_PROFILE_SUBMITTED")
    crm_lead_id = Column(String(100), nullable=False, index=True)
    payload_hash = Column(String(64), nullable=False, index=True)
    headers = Column(JSON, nullable=True)
    raw_payload = Column(Text, nullable=False)
    signature_valid = Column(Boolean, default=False)
    processing_status = Column(String(30), default="RECEIVED")  # RECEIVED, PROCESSING, COMPLETED, FAILED, DUPLICATE
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)
    processed_at = Column(DateTime, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    actor_id = Column(String(36), nullable=True)  # User ID or SYSTEM
    actor_role = Column(String(50), nullable=True)
    action = Column(String(100), nullable=False)  # RECOMMENDATION_OVERRIDE, ROADMAP_APPROVED, etc.
    target_entity = Column(String(50), nullable=False)  # Student, Recommendation, Roadmap
    target_id = Column(String(36), nullable=False)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utc_now)
