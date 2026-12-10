from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.student import Student
from app.models.university import Course, University
from app.services.financial_engine import FinancialEngine
from app.services.additional_intelligence import AdditionalIntelligenceService
from app.services.currency_service import CurrencyService
from app.services.accommodation_service import AccommodationService
from app.schemas.financial import FinancialFeasibilityReport

router = APIRouter()


@router.get("/currency/rates", summary="Get Live Real-Time Forex Exchange Rates Table")
async def get_live_currency_rates():
    """
    Returns live real-time currency conversion rates for all international destinations
    (USD, GBP, EUR, CAD, AUD, AED, INR, SGD, NZD, CHF, SEK, MYR, KRW).
    """
    try:
        await CurrencyService.fetch_live_rates()
    except Exception:
        pass
    return CurrencyService.get_live_rates_table()


@router.get("/currency/convert", summary="Convert Amount Between Currencies in Real-Time")
async def convert_currency(
    amount: float = Query(..., gt=0),
    from_currency: str = Query("USD"),
    to_currency: str = Query("INR")
):
    """
    Converts any amount between currencies using live exchange rates.
    """
    try:
        await CurrencyService.fetch_live_rates()
    except Exception:
        pass
    return CurrencyService.convert_details(amount, from_currency, to_currency)


@router.get("/accommodation/live", summary="Get Live Real-Time Accommodation & Living Benchmarks")
async def get_live_accommodation(
    country: str = Query("United Kingdom"),
    city: Optional[str] = Query(None),
    university_name: Optional[str] = Query(None)
):
    """
    Calculates live accommodation and student living expenses for any university hub,
    converted to INR using live real-time forex rates.
    """
    try:
        await CurrencyService.fetch_live_rates()
    except Exception:
        pass
    return AccommodationService.get_live_accommodation_benchmark(country, city, university_name)


@router.get(
    "/feasibility/{student_id}/{course_id}",
    response_model=FinancialFeasibilityReport,
    summary="Calculate Course Financial Feasibility & Cost of Attendance"
)
async def get_financial_feasibility(
    student_id: str,
    course_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    # Fetch student
    sq = await db.execute(
        select(Student)
        .options(selectinload(Student.financials))
        .where(Student.id == student_id)
    )
    student = sq.scalars().first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    # Fetch course and university
    cq = await db.execute(
        select(Course)
        .options(selectinload(Course.university))
        .where(Course.id == course_id)
    )
    course = cq.scalars().first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")

    report = FinancialEngine.calculate_financial_feasibility(
        student=student,
        course=course,
        university=course.university
    )
    return report


@router.get(
    "/intelligence/country/{country_name}",
    summary="Get Immigration, Stay-Back & Part-Time Employment Intelligence"
)
async def get_country_intelligence(
    country_name: str,
    current_user=Depends(get_current_user)
):
    immigration = AdditionalIntelligenceService.get_immigration_intelligence(country_name)
    part_time = AdditionalIntelligenceService.get_part_time_employment_intelligence(country_name)
    living_bench = FinancialEngine.COUNTRY_LIVING_BENCHMARKS.get(country_name, {})
    return {
        "country": country_name,
        "immigration_intelligence": immigration,
        "part_time_employment_intelligence": part_time,
        "living_cost_benchmarks": living_bench
    }


@router.get(
    "/government-schemes/{student_id}",
    summary="Get Applicable Central and State Education Schemes"
)
async def get_government_schemes(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    sq = await db.execute(select(Student).where(Student.id == student_id))
    student = sq.scalars().first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    schemes = AdditionalIntelligenceService.get_applicable_government_schemes(student)
    return schemes


@router.get(
    "/student/{student_id}",
    summary="Get Consolidated Financial Feasibility & Intelligence for Student"
)
async def get_student_financial_overview(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    sq = await db.execute(
        select(Student)
        .options(
            selectinload(Student.financials),
            selectinload(Student.recommendations),
            selectinload(Student.preferences)
        )
        .where(Student.id == student_id)
    )
    student = sq.scalars().first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    target_course = None
    if student.recommendations:
        cq = await db.execute(
            select(Course)
            .options(selectinload(Course.university))
            .where(Course.id == student.recommendations[0].course_id)
        )
        target_course = cq.scalars().first()

    if not target_course:
        cq = await db.execute(select(Course).options(selectinload(Course.university)))
        target_course = cq.scalars().first()

    report = None
    if target_course:
        report = FinancialEngine.calculate_financial_feasibility(
            student=student,
            course=target_course,
            university=target_course.university
        )

    schemes = AdditionalIntelligenceService.get_applicable_government_schemes(student)
    country_name = student.preferences.preferred_countries[0] if (student.preferences and student.preferences.preferred_countries) else (target_course.university.country if target_course else "United Kingdom")
    immigration = AdditionalIntelligenceService.get_immigration_intelligence(country_name)
    part_time = AdditionalIntelligenceService.get_part_time_employment_intelligence(country_name)

    return {
        "student_id": student.id,
        "country": country_name,
        "feasibility_report": report,
        "government_schemes": schemes,
        "immigration_intelligence": immigration,
        "part_time_employment_intelligence": part_time,
        "partner_banks": FinancialEngine.BANKING_PARTNERS
    }
