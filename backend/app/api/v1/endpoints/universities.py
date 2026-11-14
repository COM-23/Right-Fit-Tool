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
