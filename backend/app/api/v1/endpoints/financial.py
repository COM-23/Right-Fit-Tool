from typing import Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.student import Student
from app.models.university import Course, University
from app.services.financial_engine import FinancialEngine
from app.services.additional_intelligence import AdditionalIntelligenceService
from app.schemas.financial import FinancialFeasibilityReport

router = APIRouter()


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
