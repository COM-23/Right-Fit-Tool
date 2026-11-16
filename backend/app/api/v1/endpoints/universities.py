from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.university import University, Course
from app.services.catalog_service import CatalogService

router = APIRouter()


@router.get("", summary="List Universities")
async def list_universities(
    country: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    query = select(University).options(selectinload(University.courses))
    if country:
        query = query.where(University.country == country)
    result = await db.execute(query)
    universities = result.scalars().all()
    return universities


@router.post("/seed", summary="Seed Verified University & Course Catalog")
async def seed_catalog(db: AsyncSession = Depends(get_db)):
    count = await CatalogService.seed_university_catalog(db)
    return {"status": "SUCCESS", "courses_seeded": count}


@router.get("/courses", summary="List All Verified Syllabus Courses")
async def list_courses(
    country: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    query = select(Course).options(selectinload(Course.university))
    result = await db.execute(query)
    courses = result.scalars().all()
    
    output = []
    for c in courses:
        uni = c.university
        if country and uni and uni.country.lower() != country.lower():
            continue
        output.append({
            "id": c.id,
            "course_name": c.course_name,
            "university_name": uni.name if uni else "Accredited University",
            "country": uni.country if uni else "International",
            "city": uni.city if uni else "",
            "annual_tuition_fee_inr": c.annual_tuition_fee_inr,
            "annual_tuition_fee": c.annual_tuition_fee,
            "tuition_fee_currency": c.tuition_fee_currency,
            "min_ug_percentage": c.min_ug_percentage,
            "min_ielts_overall": c.min_ielts_overall,
            "gre_required": c.gre_required,
            "duration_months": c.duration_months
        })
    return output
