from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from datetime import date, datetime


class RoadmapTaskResponse(BaseModel):
    id: str
    stage_name: str
    task_title: str
    description: str
    owner_type: Literal["COUNSELLOR", "STUDENT", "SHARED"]
    priority: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    start_date: date
    due_date: date
    status: Literal["PENDING", "IN_PROGRESS", "COMPLETED", "DELAYED", "BLOCKED"]
    required_documents: List[str] = Field(default_factory=list)
    supporting_instructions: Optional[str] = None
    completed_at: Optional[datetime] = None


class RoadmapResponse(BaseModel):
    id: str
    student_id: str
    target_intake: str
    target_departure_date: date
    overall_progress_percent: float
    is_active: bool
    tasks: List[RoadmapTaskResponse] = Field(default_factory=list)
    created_at: datetime


class TaskStatusUpdateRequest(BaseModel):
    status: Literal["PENDING", "IN_PROGRESS", "COMPLETED", "DELAYED", "BLOCKED"]
    notes: Optional[str] = None
