from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import get_current_user, require_roles
from app.models.user import User
from app.models.student import Student
from app.models.roadmap import Roadmap, RoadmapTask
from app.models.assessment import CounsellorAssessment
from app.models.recommendation import Recommendation
from app.models.university import Course, University
from app.services.roadmap_engine import RoadmapEngine
from app.services.pdf_service import PDFService
from app.schemas.roadmap import (
    RoadmapResponse,
    RoadmapTaskResponse,
    TaskStatusUpdateRequest
)

router = APIRouter()


@router.post(
    "/generate/{student_id}",
    response_model=RoadmapResponse,
    summary="Generate 20-Stage Dynamic Roadmap (Requires Counsellor Approval)"
)
async def generate_roadmap(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN"))
):
    try:
        roadmap = await RoadmapEngine.generate_student_roadmap(student_id, db)
        return roadmap
    except PermissionError as pe:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(pe))
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.get(
    "/student/{student_id}",
    response_model=RoadmapResponse,
    summary="Get Interactive Student Roadmap"
)
async def get_student_roadmap(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = await db.execute(
        select(Roadmap)
        .options(selectinload(Roadmap.tasks))
        .where(Roadmap.student_id == student_id)
    )
    roadmap = query.scalars().first()
    if not roadmap:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roadmap has not been generated for this student yet."
        )

    task_responses = [
        RoadmapTaskResponse(
            id=t.id,
            stage_name=t.stage_name,
            task_title=t.task_title,
            description=t.description,
            owner_type=t.owner_type,
            priority=t.priority,
            start_date=t.start_date,
            due_date=t.due_date,
            status=t.status,
            required_documents=t.required_documents or [],
            supporting_instructions=t.supporting_instructions,
            completed_at=t.completed_at
        )
        for t in roadmap.tasks
    ]

    return RoadmapResponse(
        id=roadmap.id,
        student_id=roadmap.student_id,
        target_intake=roadmap.target_intake,
        target_departure_date=roadmap.target_departure_date,
        overall_progress_percent=roadmap.overall_progress_percent,
        is_active=roadmap.is_active,
        tasks=task_responses,
        created_at=roadmap.created_at
    )


@router.patch(
    "/tasks/{task_id}/status",
    summary="Update Roadmap Task Status & Progress"
)
async def update_task_status(
    task_id: str,
    payload: TaskStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        updated = await RoadmapEngine.update_task_status(
            task_id=task_id,
            new_status=payload.status,
            actor_id=current_user.id,
            db=db
        )
        return {
            "status": "SUCCESS",
            "task_id": updated.id,
            "task_status": updated.status,
            "completed_at": updated.completed_at
        }
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.get(
    "/export/pdf/{student_id}",
    summary="Download Official Study Abroad Execution Roadmap PDF"
)
async def export_roadmap_pdf(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Fetch student with relations
    sq = await db.execute(
        select(Student)
        .options(
            selectinload(Student.academics),
            selectinload(Student.preferences),
            selectinload(Student.financials),
            selectinload(Student.assessment),
            selectinload(Student.roadmap).selectinload(Roadmap.tasks),
            selectinload(Student.recommendations).selectinload(Recommendation.course).selectinload(Course.university)
        )
        .where(Student.id == student_id)
    )
    student = sq.scalars().first()
    if not student or not student.roadmap or not student.assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student roadmap or assessment report not available for export."
        )

    # Filter approved recommendations
    approved_recs = [r for r in (student.recommendations or []) if r.is_counsellor_approved]
    if not approved_recs:
        # Fallback to all recommendations if none explicitly flagged
        approved_recs = student.recommendations[:4] if student.recommendations else []

    pdf_bytes = PDFService.generate_roadmap_pdf(
        student=student,
        roadmap=student.roadmap,
        assessment=student.assessment,
        approved_recommendations=approved_recs
    )

    filename = f"LearnOverseas_Roadmap_{student.crm_lead_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
