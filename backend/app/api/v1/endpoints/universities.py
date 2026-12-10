from typing import List, Optional, Dict, Any
import time
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, distinct
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.university import University, Course
from app.services.catalog_service import CatalogService
from app.services.eligibility_engine import EligibilityEngine

router = APIRouter()

_COUNTRIES_CACHE: Dict[str, Any] = {"data": None, "ts": 0.0}
_COUNTRIES_CACHE_TTL_S = 60.0


@router.get("/countries", summary="List All Verified Countries in Catalog")
async def list_countries(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """
    Returns all verified destination countries present in the university & course catalog,
    along with institutional and syllabus density metrics.
    """
    now = time.monotonic()
    if _COUNTRIES_CACHE["data"] is not None and (now - _COUNTRIES_CACHE["ts"]) < _COUNTRIES_CACHE_TTL_S:
        return _COUNTRIES_CACHE["data"]

    stmt = (
        select(
            University.country,
            func.count(distinct(University.id)).label("uni_count"),
            func.count(Course.id).label("course_count")
        )
        .outerjoin(Course, Course.university_id == University.id)
        .group_by(University.country)
        .order_by(University.country.asc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    countries = []
    total_unis = 0
    total_courses = 0
    for r in rows:
        c_name = r[0]
        u_count = r[1] or 0
        c_count = r[2] or 0
        total_unis += u_count
        total_courses += c_count
        countries.append({
            "country": c_name,
            "universities_count": u_count,
            "courses_count": c_count
        })

    payload = {
        "status": "SUCCESS",
        "total_countries": len(countries),
        "total_universities": total_unis,
        "total_courses": total_courses,
        "countries": countries
    }
    _COUNTRIES_CACHE["data"] = payload
    _COUNTRIES_CACHE["ts"] = time.monotonic()
    return payload


@router.get("", summary="List Universities")
async def list_universities(
    country: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: Optional[int] = Query(None, ge=1, le=10000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    query = select(University).options(selectinload(University.courses))
    if country and country.upper() not in ["ALL", "GLOBAL"]:
        query = query.where(func.lower(University.country) == country.lower())
    if search:
        query = query.where(University.name.ilike(f"%{search}%"))
    query = query.order_by(
        University.qs_ranking.asc().nullslast(),
        University.name.asc()
    )
    if offset:
        query = query.offset(offset)
    if limit is not None:
        query = query.limit(limit)
    result = await db.execute(query)
    universities = result.scalars().all()
    return universities


@router.post("/seed", summary="Seed Verified University & Course Catalog")
async def seed_catalog(db: AsyncSession = Depends(get_db)):
    count = await CatalogService.seed_university_catalog(db)
    _COUNTRIES_CACHE["data"] = None
    _COUNTRIES_CACHE["ts"] = 0.0
    if count == 0:
        count = await db.scalar(select(func.count(Course.id))) or 0
    return {"status": "SUCCESS", "courses_seeded": count}


@router.get("/courses", summary="List All Verified Syllabus Courses")
async def list_courses(
    country: Optional[str] = Query(None),
    degree_level: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: Optional[int] = Query(None, ge=1, le=100000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    base_query = select(Course).join(University).options(selectinload(Course.university))
    if country and country.upper() not in ["ALL", "GLOBAL"]:
        base_query = base_query.where(func.lower(University.country) == country.lower())
    if degree_level and degree_level.upper() not in ["ALL", "ANY"]:
        dl = degree_level.upper().strip()
        if dl == "FOUNDATION":
            base_query = base_query.where(
                Course.course_name.ilike("%foundation%")
                | Course.course_name.ilike("%diploma%")
                | Course.course_name.ilike("%pathway%")
            )
        elif dl == "DOCTORATE":
            base_query = base_query.where(
                (func.upper(Course.degree_level) == "DOCTORATE")
                | Course.course_name.ilike("%phd%")
                | Course.course_name.ilike("%ph.d%")
                | Course.course_name.ilike("%doctor of%")
                | Course.course_name.ilike("%dphil%")
            )
        else:
            base_query = base_query.where(func.upper(Course.degree_level) == dl)

    query = base_query
    or_fallback_cond = None
    if search:
        import re as _re
        s_clean = " ".join(search.strip().split())
        s_low = s_clean.lower()
        alias_map = {
            "bcom": ["bachelor of commerce", "commerce", "b.com", "bcom"],
            "b.com": ["bachelor of commerce", "commerce", "b.com", "bcom"],
            "bba": ["business administration", "business management", "bachelor of business"],
            "btech": ["bachelor of engineering", "bachelor of technology", "engineering"],
            "b.tech": ["bachelor of engineering", "bachelor of technology", "engineering"],
            "phd": ["doctor of philosophy", "phd", "doctor of", "dphil"],
            "mcom": ["master of commerce", "commerce", "accounting"],
            "mca": ["computer science", "computing", "software"],
            "llb": ["bachelor of laws", "llb", "laws", "law"],
            "barch": ["architecture"],
            "mim": ["master in management", "management", "international management"],
            "mba": ["mba", "master of business administration", "executive mba"],
        }
        if s_low in alias_map:
            cond = Course.course_name.ilike(f"%{s_clean}%") | Course.specialisation.ilike(f"%{s_clean}%")
            for term in alias_map[s_low]:
                cond = cond | Course.course_name.ilike(f"%{term}%") | Course.specialisation.ilike(f"%{term}%")
            query = query.where(cond)
        else:
            s_no_parens = _re.sub(r"\([^)]*\)", " ", s_clean).strip()
            s_and = s_clean.replace("&", "and")
            s_amp = _re.sub(r"\band\b", "&", s_clean, flags=_re.IGNORECASE)
            stop_toks = {"in", "of", "and", "the", "for", "with", "to", "a", "an", "degree", "program", "course", "hons", "honours", "aiming", "fresher"}
            raw_tokens = [t for t in _re.findall(r"[a-z0-9]+", (s_no_parens or s_clean).lower()) if t not in stop_toks and len(t) >= 2]
            phrase_cond = (
                Course.course_name.ilike(f"%{s_clean}%")
                | Course.specialisation.ilike(f"%{s_clean}%")
                | Course.course_name.ilike(f"%{s_and}%")
                | Course.course_name.ilike(f"%{s_amp}%")
            )
            if len(raw_tokens) >= 2:
                tok_and_cond = None
                for tok in raw_tokens[:5]:
                    c_tok = Course.course_name.ilike(f"%{tok}%") | Course.specialisation.ilike(f"%{tok}%")
                    tok_and_cond = c_tok if tok_and_cond is None else (tok_and_cond & c_tok)
                    or_fallback_cond = c_tok if or_fallback_cond is None else (or_fallback_cond | c_tok)
                if tok_and_cond is not None:
                    phrase_cond = phrase_cond | tok_and_cond
            query = query.where(phrase_cond)

    order_cols = (University.qs_ranking.asc().nullslast(), Course.course_name.asc())
    query = query.order_by(*order_cols)
    if offset:
        query = query.offset(offset)
    fetch_cap = min(100000, max(limit * 4, 250)) if limit is not None else None
    if fetch_cap is not None:
        query = query.limit(fetch_cap)

    result = await db.execute(query)
    courses = result.scalars().all()
    if not courses and or_fallback_cond is not None:
        fb_q = base_query.where(or_fallback_cond).order_by(*order_cols)
        if fetch_cap is not None:
            fb_q = fb_q.limit(fetch_cap)
        courses = (await db.execute(fb_q)).scalars().all()

    dl_filter = degree_level.upper().strip() if (degree_level and degree_level.upper() not in ["ALL", "ANY"]) else None
    output = []
    for c in courses:
        classified = EligibilityEngine.classify_course_level(c.course_name, c.degree_level)
        if dl_filter == "UNDERGRADUATE" and classified in {"POSTGRADUATE", "DOCTORATE"}:
            continue
        if dl_filter == "POSTGRADUATE" and classified in {"UNDERGRADUATE", "FOUNDATION", "DOCTORATE"}:
            continue
        if dl_filter == "DOCTORATE" and classified != "DOCTORATE":
            continue
        if dl_filter == "FOUNDATION" and classified != "FOUNDATION":
            continue
        uni = c.university
        output.append({
            "id": c.id,
            "course_name": c.course_name,
            "degree_level": classified,
            "specialisation": c.specialisation,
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
        if limit is not None and len(output) >= limit:
            break
    return output
