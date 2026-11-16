from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import get_current_user, require_roles
from app.models.user import User
from app.models.recommendation import Recommendation
from app.models.university import Course, University
from app.services.recommendation_service import RecommendationService
from app.schemas.recommendation import RecommendationResponse, RecommendationOverrideRequest

router = APIRouter()


@router.post(
    "/generate/{student_id}",
    response_model=List[RecommendationResponse],
    summary="Trigger AI / Deterministic Recommendation Engine"
)
async def generate_recommendations(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
    try:
        recs = await RecommendationService.generate_recommendations_for_student(student_id, db)
        return recs
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/student/{student_id}",
    response_model=List[RecommendationResponse],
    summary="Get Recommendations for Student"
)
async def get_student_recommendations(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = await db.execute(
        select(Recommendation)
        .options(
            selectinload(Recommendation.course).selectinload(Course.university),
            selectinload(Recommendation.improvements)
        )
        .where(Recommendation.student_id == student_id)
    )
    records = query.scalars().all()
    
    # If student is viewing, filter only counsellor approved recommendations
    if current_user.role == "STUDENT":
        records = [r for r in records if r.is_counsellor_approved]

    living_map_inr = {
        "United Kingdom": 1400000.0 if "London" in uni.city else 1150000.0,
        "United States": 1450000.0,
        "Germany": 1080000.0,
        "Ireland": 1250000.0,
        "Canada": 1300000.0,
        "Australia": 1650000.0
    }
    living_map_local = {
        "United Kingdom": 12006.0 if "London" in uni.city else 9207.0,
        "United States": 17000.0,
        "Germany": 11904.0,
        "Ireland": 10000.0,
        "Canada": 20635.0,
        "Australia": 29710.0
    }
    visa_map = {
        "United Kingdom": "2-Year Graduate Route (Unsponsored Post-Study Work)",
        "Germany": "18-Month Jobseeker Residence Permit (§20 AufenthG)",
        "United States": "3-Year STEM OPT Extension (F-1 Post-Graduation)",
        "Ireland": "2-Year Third Level Graduate Scheme (Stamp 1G)",
        "Canada": "Up to 3-Year Post-Graduation Work Permit (PGWP)",
        "Australia": "2 to 4-Year Temporary Graduate Visa (Subclass 485)"
    }

    response = []
    for r in records:
        course = r.course
        uni = course.university
        response.append(RecommendationResponse(
            id=r.id,
            student_id=r.student_id,
            course_id=r.course_id,
            university_name=uni.name,
            course_name=course.course_name,
            country=uni.country,
            city=uni.city,
            qs_ranking=uni.qs_ranking,
            annual_tuition_fee_inr=course.annual_tuition_fee_inr,
            annual_tuition_fee_local=course.annual_tuition_fee,
            currency=course.tuition_fee_currency,
            category=r.category,
            matching_score=r.matching_score,
            academic_match_status=r.academic_match_status,
            exam_match_status=r.exam_match_status,
            financial_match_status=r.financial_match_status,
            eligibility_explanation=r.eligibility_explanation,
            improvements_needed=[
                {
                    "parameter_name": imp.parameter_name,
                    "current_value": imp.current_value,
                    "required_value": imp.required_value,
                    "gap_description": imp.gap_description,
                    "is_achievable": imp.is_achievable,
                    "recommended_action": imp.recommended_action,
                    "estimated_time_weeks": imp.estimated_time_weeks,
                    "expected_outcome": imp.expected_outcome
                }
                for imp in (r.improvements or [])
            ],
            missing_requirements=r.missing_requirements or [],
            application_deadline=course.application_deadline_fall or course.application_deadline_spring or "Rolling Admissions",
            intake="FALL",
            source_url=course.source_url,
            confidence_level=course.confidence_level,
            duration_months=course.duration_months or 12,
            estimated_living_cost_inr=living_map_inr.get(uni.country, 1200000.0),
            estimated_living_cost_local=living_map_local.get(uni.country, 12000.0),
            initial_deposit_required=course.initial_deposit_required or 0.0,
            min_ug_percentage=course.min_ug_percentage or 65.0,
            min_ielts_overall=course.min_ielts_overall or 6.5,
            min_ielts_subscore=course.min_ielts_subscore or 6.0,
            min_toefl_overall=course.min_toefl_overall or 90,
            min_pte_overall=course.min_pte_overall or 65,
            gre_required=course.gre_required or False,
            min_gre_quant=course.min_gre_quant,
            max_backlogs_allowed=course.max_backlogs_allowed or 10,
            work_experience_min_months=course.work_experience_min_months or 0,
            accreditations=uni.accreditations or [],
            campus_setting=uni.campus_setting or "URBAN",
            official_website=uni.official_website or "",
            post_study_work_visa=visa_map.get(uni.country, "Post-Study Work Permit Available"),
            is_counsellor_approved=r.is_counsellor_approved,
            counsellor_override_reason=r.counsellor_override_reason,
            created_at=r.created_at
        ))
    return response


@router.post(
    "/override",
    summary="Counsellor Override or Approval of Recommendation"
)
async def override_recommendation(
    payload: RecommendationOverrideRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN"))
):
    try:
        updated = await RecommendationService.override_recommendation(
            recommendation_id=payload.recommendation_id,
            action=payload.action,
            counsellor_reason=payload.counsellor_reason,
            new_category=payload.new_category,
            actor_id=current_user.id,
            db=db
        )
        return {
            "status": "SUCCESS",
            "recommendation_id": updated.id,
            "category": updated.category,
            "is_approved": updated.is_counsellor_approved,
            "audit_reason": updated.counsellor_override_reason
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
