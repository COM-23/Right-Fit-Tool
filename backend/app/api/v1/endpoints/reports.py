from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.api.deps import get_current_user, require_roles
from app.models.user import User
from app.models.assessment import CounsellorAssessment
from app.services.ai_counsellor_service import AICounsellorService
from app.schemas.assessment import (
    CounsellorAssessmentResponse,
    CounsellorSignOffRequest,
    SWOTAnalysis
)

router = APIRouter()


@router.post(
    "/assessment/generate/{student_id}",
    response_model=CounsellorAssessmentResponse,
    summary="Generate AI Counsellor Assessment (SWOT & Risk Analysis)"
)
async def generate_assessment(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
    try:
        assessment = await AICounsellorService.generate_counsellor_assessment(student_id, db)
        return assessment
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/assessment/{student_id}",
    response_model=CounsellorAssessmentResponse,
    summary="Get Counsellor Assessment for Student"
)
async def get_assessment(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = await db.execute(
        select(CounsellorAssessment).where(CounsellorAssessment.student_id == student_id)
    )
    assessment = query.scalars().first()
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    # Student cannot view assessment if not approved
    if current_user.role == "STUDENT" and assessment.approval_status != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Assessment report is currently pending counsellor review and approval."
        )

    swot = SWOTAnalysis(
        strengths=assessment.strengths_analysis or [],
        weaknesses=assessment.weaknesses_analysis or [],
        opportunities=assessment.opportunities_analysis or [],
        risks=assessment.risks_analysis or []
    )
    return CounsellorAssessmentResponse(
        id=assessment.id,
        student_id=assessment.student_id,
        counsellor_id=assessment.counsellor_id,
        student_overview=assessment.student_overview,
        swot=swot,
        prioritized_next_steps=assessment.counsellor_next_steps or [],
        approval_status=assessment.approval_status,
        counsellor_notes=assessment.counsellor_notes,
        signed_off_at=assessment.signed_off_at,
        created_at=assessment.created_at
    )


@router.post(
    "/assessment/sign-off",
    response_model=CounsellorAssessmentResponse,
    summary="Counsellor Formal Review Sign-Off (HITL Gate)"
)
async def sign_off_assessment(
    payload: CounsellorSignOffRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN"))
):
    try:
        signed = await AICounsellorService.sign_off_assessment(
            student_id=payload.student_id,
            action=payload.action,
            counsellor_notes=payload.counsellor_notes,
            confirmed_recommendation_ids=payload.confirmed_recommendation_ids,
            counsellor_id=current_user.id,
            db=db
        )
        return signed
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
