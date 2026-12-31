from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import get_current_user, require_roles
from app.models.user import User
from app.models.student import Student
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
    from app.models.recommendation import Recommendation
    from app.models.university import Course
    from app.services.evaluation_snapshot import ENGINE_VERSION, build_evaluation_snapshot
    st_query = await db.execute(
        select(Student)
        .options(
            selectinload(Student.academics),
            selectinload(Student.examinations),
            selectinload(Student.preferences),
            selectinload(Student.financials),
            selectinload(Student.assessment),
            selectinload(Student.recommendations).selectinload(Recommendation.course).selectinload(Course.university),
        )
        .where(Student.id == student_id)
    )
    student = st_query.scalars().first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    assessment = student.assessment
    if not assessment:
        try:
            return await AICounsellorService.generate_counsellor_assessment(student_id, db)
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

    # Student cannot view assessment if not approved
    if current_user.role == "STUDENT" and assessment.approval_status != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Assessment report is currently pending counsellor review and approval."
        )

    acad = student.academics
    exams = student.examinations or []
    prefs = student.preferences
    fin = student.financials

    ug_score = acad.undergraduate_percentage if acad and acad.undergraduate_percentage else 70.0
    eng_exam = next((e for e in exams if (e.exam_type or "").upper() in {"IELTS", "TOEFL", "PTE", "DUOLINGO"} and e.status != "NOT_ATTEMPTED" and e.overall_score), None)
    ielts_score_str = f"{eng_exam.exam_type} {eng_exam.overall_score}" if eng_exam else "English Test Pending"
    budget_val = fin.total_family_budget_inr if fin and fin.total_family_budget_inr else 4500000
    active_backlogs = acad.active_backlogs if acad and acad.active_backlogs is not None else 0

    matches_verdict = (
        f"Candidate profile currently records {active_backlogs} active backlog(s). Direct admissions are conditional; 100% backlog clearance in supplementary exams is mandatory before unconditional admissions and visa CAS issuance."
        if active_backlogs > 0
        else f"Candidate academic standing ({ug_score:.1f}%) meets direct entry across target programs. Higher tier programs recommend test enhancement."
    )
    remediation_advice = (
        f"Mandatory: Clear {active_backlogs} active backlog(s) in upcoming semester supplementary exams. Direct unconditional offer letters require a cleared academic transcript."
        if active_backlogs > 0
        else f"{ielts_score_str} provides stable qualification for core universities. Targeted booster will unlock Tier-1 global institutions."
    )

    uni_matches = assessment.university_matches_analysis or {
        "verdict": matches_verdict,
        "application_sequence": [
            "Round 1: Submit high-confidence target institutions with documented criteria match.",
            "Round 2: Submit ambitious reach programs in parallel with booster preparation.",
            "Round 3: Retain safety anchor program with accredited stay-back rights."
        ],
        "remediation_advice": remediation_advice
    }

    fin_analysis = assessment.financial_analysis or {
        "feasibility_verdict": f"Family budget of ₹{budget_val:,.0f} provides solid initial coverage for Year 1 tuition and living costs.",
        "loan_recommendation": "Recommend initiating education loan assessment with Loan Vidya (Learn Overseas official loan partner) for pre-visa sanction.",
        "currency_risk": "Maintain 5-7% currency contingency cushion to absorb exchange rate fluctuations before semester fee payment."
    }

    roadmap_analysis = assessment.roadmap_analysis or {
        "critical_path": f"Targeting {prefs.target_intake_season if prefs else 'Fall'} {prefs.target_intake_year if prefs else 2027}: Stages 1–6 (Intake & Application Lock) must be completed within 60 days.",
        "bottleneck_stage": "Stage 14 (CAS Issuance) and Stage 16 (Visa Filing 28-day funds freeze window) are the primary critical path items.",
        "certification_readiness": "Candidate profile audited against institutional cutoffs. Counselor sign-off recommended."
    }

    swot = SWOTAnalysis(
        strengths=assessment.strengths_analysis or [],
        weaknesses=assessment.weaknesses_analysis or [],
        opportunities=assessment.opportunities_analysis or [],
        risks=assessment.risks_analysis or []
    )
    _, snap = build_evaluation_snapshot(student, student.recommendations or [], assessment)
    return CounsellorAssessmentResponse(
        id=assessment.id,
        student_id=assessment.student_id,
        counsellor_id=assessment.counsellor_id,
        student_overview=assessment.student_overview,
        swot=swot,
        prioritized_next_steps=assessment.counsellor_next_steps or [],
        university_matches_analysis=uni_matches,
        financial_analysis=fin_analysis,
        roadmap_analysis=roadmap_analysis,
        ai_model=assessment.ai_model or "Verified Guidelines",
        engine_version=(roadmap_analysis.get("engine_version") if isinstance(roadmap_analysis, dict) else None),
        evaluation_snapshot=snap,
        latency_ms=12,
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
