from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import get_current_user, require_roles
from app.models.user import User
from app.models.student import Student
from app.models.recommendation import Recommendation
from app.models.university import Course, University
from app.services.recommendation_service import RecommendationService
from app.services.eligibility_engine import EligibilityEngine
from app.services.application_fee_service import ApplicationFeeService
from app.services.accommodation_service import AccommodationService
from app.schemas.recommendation import RecommendationResponse, RecommendationOverrideRequest
from app.schemas.student import StudentProfilePatch

router = APIRouter()


@router.get(
    "/destinations/{student_id}",
    summary="Get Autonomous AI Destination Suitability Ranking for Student"
)
async def get_student_destinations(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = await db.execute(
        select(Student)
        .options(
            selectinload(Student.academics),
            selectinload(Student.examinations),
            selectinload(Student.preferences),
            selectinload(Student.financials)
        )
        .where(Student.id == student_id)
    )
    student = query.scalars().first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    
    suitability = EligibilityEngine.evaluate_country_suitability(student)
    return {
        "student_id": student.id,
        "lead_id": student.crm_lead_id,
        "destinations": suitability
    }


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
    summary="Get Recommendations for Student with AI Ranking & Top-K Pagination"
)
async def get_student_recommendations(
    student_id: str,
    country: Optional[str] = None,
    tier: Optional[str] = None,
    limit: Optional[int] = None,
    offset: int = 0,
    top_k_per_country: Optional[int] = None,
    search: Optional[str] = None,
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
    records = list(query.scalars().all())

    if not records:
        try:
            await RecommendationService.generate_recommendations_for_student(student_id, db)
            query = await db.execute(
                select(Recommendation)
                .options(
                    selectinload(Recommendation.course).selectinload(Course.university),
                    selectinload(Recommendation.improvements)
                )
                .where(Recommendation.student_id == student_id)
            )
            records = list(query.scalars().all())
        except Exception:
            pass
    
    # If student is viewing, filter only counsellor approved recommendations
    if current_user.role == "STUDENT":
        records = [r for r in records if r.is_counsellor_approved]

    # Country filter
    if country and country.lower() != "all":
        records = [r for r in records if r.course.university.country.lower() == country.lower()]

    # Tier filter
    if tier and tier.upper() != "ALL":
        t_up = tier.upper()
        if t_up == "REACH":
            records = [r for r in records if r.category in {"REACH", "COMPETITIVE"}]
        else:
            records = [r for r in records if r.category == t_up]

    # Keyword Search filter
    if search:
        s = search.lower().strip()
        records = [
            r for r in records
            if s in r.course.course_name.lower() or s in r.course.university.name.lower() or s in (r.course.university.city or "").lower() or s in r.course.university.country.lower()
        ]

    from app.models.student import Student
    student_obj = (
        await db.execute(
            select(Student)
            .options(
                selectinload(Student.academics),
                selectinload(Student.preferences),
                selectinload(Student.financials),
                selectinload(Student.examinations),
            )
            .where(Student.id == student_id)
        )
    ).scalars().first()

    # Deduplicate: Strictly 1 distinct best course per university (Zero Course Duplication)
    unique_records = []
    seen_unis = set()
    for r in records:
        u_name = r.course.university.name.lower().strip()
        if u_name not in seen_unis:
            seen_unis.add(u_name)
            unique_records.append(r)
    records = unique_records

    visa_map = {
        "United Kingdom": "UK Graduate Route (2 Yrs until Dec 2026 / 18 Mos from Jan 2027)",
        "Germany": "18-Month Jobseeker Residence Permit (§20 AufenthG)",
        "United States": "3-Year STEM OPT Extension (F-1 Post-Graduation)",
        "Ireland": "2-Year Third Level Graduate Scheme (Stamp 1G)",
        "Canada": "Up to 3-Year Post-Graduation Work Permit (PGWP)",
        "Australia": "2 to 4-Year Temporary Graduate Visa (Subclass 485)",
        "United Arab Emirates": "2 to 5-Year UAE Golden / Student Residence Visa"
    }

    response = []
    for r in records:
        course = r.course
        uni = course.university
        app_fee_info = ApplicationFeeService.get_fee_for_university(
            uni.name,
            uni.country,
            course.course_name,
            db_fee=getattr(course, "application_fee_amount", None),
            db_currency=getattr(course, "application_fee_currency", None),
            db_waiver=bool(getattr(course, "app_fee_waiver_available", False)),
        )
        acc_info = AccommodationService.get_live_accommodation_benchmark(
            country=uni.country,
            city=uni.city or "Central",
            university_name=uni.name
        )

        est_living_inr = float(acc_info.get("total_living_annual_inr") or 1200000.0)
        est_living_local = float(acc_info.get("total_living_annual_local") or 12000.0)

        clean_source_url = course.source_url if (course.source_url and "learnoverseas.com" not in course.source_url.lower()) else ""
        clean_uni_site = uni.official_website if (uni.official_website and "learnoverseas.com" not in uni.official_website.lower()) else ""
        if not clean_source_url:
            clean_source_url = clean_uni_site
        if not clean_uni_site and clean_source_url:
            clean_uni_site = clean_source_url

        from app.services.currency_service import CurrencyService
        from app.services.eligibility_engine import EligibilityEngine
        live_tuition_inr = (
            CurrencyService.convert(float(course.annual_tuition_fee), course.tuition_fee_currency, "INR")
            if (course.annual_tuition_fee and float(course.annual_tuition_fee) > 0 and course.tuition_fee_currency)
            else course.annual_tuition_fee_inr
        )
        fresh_eval = EligibilityEngine.evaluate_course_match(student_obj, course, uni) if student_obj else {}
        live_explanation = fresh_eval.get("eligibility_explanation") or r.eligibility_explanation

        response.append(RecommendationResponse(
            id=r.id,
            student_id=r.student_id,
            course_id=r.course_id,
            university_name=uni.name,
            course_name=course.course_name,
            country=uni.country,
            city=uni.city,
            qs_ranking=uni.qs_ranking,
            annual_tuition_fee_inr=live_tuition_inr,
            annual_tuition_fee_local=course.annual_tuition_fee,
            currency=course.tuition_fee_currency,
            category=r.category,
            matching_score=r.matching_score,
            academic_match_status=r.academic_match_status,
            exam_match_status=r.exam_match_status,
            financial_match_status=r.financial_match_status,
            eligibility_explanation=live_explanation,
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
            missing_requirements=[
                EligibilityEngine.humanize_gap_message(m) for m in (r.missing_requirements or [])
            ],
            application_deadline=course.application_deadline_fall or course.application_deadline_spring or "Rolling Admissions",
            intake="FALL",
            source_url=clean_source_url,
            confidence_level=course.confidence_level,
            duration_months=course.duration_months or 12,
            estimated_living_cost_inr=est_living_inr,
            estimated_living_cost_local=est_living_local,
            initial_deposit_required=course.initial_deposit_required or 0.0,
            housing_model=acc_info.get("housing_model"),
            monthly_accommodation_inr=acc_info.get("monthly_range_inr"),
            annual_accommodation_fee_inr=acc_info.get("annual_accommodation_inr"),
            annual_accommodation_fee_local=acc_info.get("annual_accommodation_local"),
            visa_housing_requirement=acc_info.get("visa_housing_requirement"),
            live_exchange_rate=acc_info.get("live_fx_rate_to_inr"),
            min_ug_percentage=course.min_ug_percentage or 65.0,
            min_ielts_overall=course.min_ielts_overall or 6.5,
            min_ielts_subscore=course.min_ielts_subscore or 6.0,
            min_toefl_overall=course.min_toefl_overall or 90,
            min_pte_overall=course.min_pte_overall or 59.5,
            min_duolingo_overall=course.min_duolingo_overall if (course.accepts_det and (uni.country or "").strip().lower() != "australia") else None,
            accepts_det=bool(course.accepts_det) and ((uni.country or "").strip().lower() != "australia" or course.confidence_level == "VERIFIED_OFFICIAL"),
            accepts_any_background=course.accepts_any_background,
            gre_required=course.gre_required or False,
            min_gre_quant=course.min_gre_quant,
            max_backlogs_allowed=course.max_backlogs_allowed,
            work_experience_min_months=course.work_experience_min_months or 0,
            accreditations=uni.accreditations or [],
            campus_setting=uni.campus_setting or "URBAN",
            official_website=clean_uni_site,
            post_study_work_visa=visa_map.get(uni.country, "Post-Study Work Permit Available"),
            application_fee_local=app_fee_info["amount_local"],
            application_fee_inr=app_fee_info["amount_inr"],
            application_fee_currency=app_fee_info["currency"],
            application_fee_display=app_fee_info["display"],
            application_fee_waiver=app_fee_info["waiver_status"],
            application_fee_source=app_fee_info["source"],
            application_fee_google_url=app_fee_info["google_search_url"],
            is_counsellor_approved=r.is_counsellor_approved,
            counsellor_override_reason=r.counsellor_override_reason,
            created_at=r.created_at
        ))

    category_order = {
        "SAFE": 1,
        "MODERATE": 2,
        "REACH": 3,
        "COMPETITIVE": 3,
        "AMBITIOUS": 4,
        "POTENTIALLY_ELIGIBLE": 5,
        "INELIGIBLE": 6
    }
    response.sort(key=lambda x: (category_order.get(x.category, 99), -x.matching_score))

    # Top-K per country
    if top_k_per_country and top_k_per_country > 0:
        by_country = {}
        for rec in response:
            by_country.setdefault(rec.country, []).append(rec)
        grouped_response = []
        for c, recs_list in by_country.items():
            grouped_response.extend(recs_list[:top_k_per_country])
        response = grouped_response

    # Limit and Offset pagination
    if limit is not None:
        response = response[offset : offset + limit]

    return response


@router.post(
    "/simulate/{student_id}",
    summary="Simulate Full Catalog Matching without Saving to DB"
)
async def simulate_recommendations(
    student_id: str,
    payload: StudentProfilePatch,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
    try:
        return await RecommendationService.simulate_recommendations_for_student(student_id, payload, db)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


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


@router.get(
    "/audit-log/{student_id}",
    summary="Counsellor/Admin Audit Log of Rejected Courses & Gate Reasons"
)
async def get_recommendation_audit_log(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN"))
):
    try:
        return await RecommendationService.get_rejected_audit_log(student_id, db)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/application-fee/live",
    summary="Live Application Fee Lookup Grounded via Google Search"
)
async def get_live_application_fee(
    university: str,
    country: Optional[str] = "United Kingdom",
    course: Optional[str] = ""
):
    """
    Returns live application fee data for a university course grounded on official admissions policies and Google search.
    """
    return ApplicationFeeService.get_fee_for_university(university, country, course)
