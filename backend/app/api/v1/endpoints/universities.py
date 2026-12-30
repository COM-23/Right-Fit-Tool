from typing import List, Optional, Dict, Any
import time
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, distinct
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.university import University, Course
from app.services.catalog_service import CatalogService
from app.services.eligibility_engine import EligibilityEngine
from app.services.domain_taxonomy import DomainTaxonomy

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
    response: Response,
    country: Optional[str] = Query(None),
    degree_level: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    domain: Optional[str] = Query(None),
    unique_names: bool = Query(False),
    limit: Optional[int] = Query(None, ge=1, le=100000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    base_query = select(Course).join(University).options(selectinload(Course.university)).where(
        (Course.intake_status.is_(None)) | (Course.intake_status != "CLOSED")
    )
    if country and country.upper() not in ["ALL", "GLOBAL"]:
        base_query = base_query.where(func.lower(University.country) == country.lower())
    if degree_level and degree_level.upper() not in ["ALL", "ANY"]:
        dl = degree_level.upper().strip()
        if dl in {"FOUNDATION", "DIPLOMA"}:
            base_query = base_query.where(
                func.upper(Course.degree_level).in_(["DIPLOMA", "FOUNDATION"])
                | Course.course_name.ilike("%foundation%")
                | Course.course_name.ilike("%diploma%")
                | Course.course_name.ilike("%pathway%")
            )
        elif dl in {"DOCTORATE", "PHD"}:
            base_query = base_query.where(
                func.upper(Course.degree_level).in_(["DOCTORATE", "PHD"])
                | Course.course_name.ilike("%phd%")
                | Course.course_name.ilike("%ph.d%")
                | Course.course_name.ilike("%doctor of%")
                | Course.course_name.ilike("%dphil%")
            )
        elif dl in {"POSTGRADUATE", "PG"}:
            base_query = base_query.where(func.upper(Course.degree_level).in_(["POSTGRADUATE", "PG"]))
        elif dl in {"UNDERGRADUATE", "UG"}:
            base_query = base_query.where(func.upper(Course.degree_level).in_(["UNDERGRADUATE", "UG", "DIPLOMA"]))
        else:
            base_query = base_query.where(func.upper(Course.degree_level) == dl)

    if domain and domain.strip():
        dom_keys = [d.strip().upper() for d in domain.split(",") if d.strip()]
        sql_pats = []
        seen_pats = set()
        for dk in dom_keys:
            for pat in DomainTaxonomy.sql_terms_for_domain(dk):
                if pat not in seen_pats:
                    seen_pats.add(pat)
                    sql_pats.append(pat)
        if sql_pats:
            dom_cond = Course.course_name.ilike(sql_pats[0]) | Course.specialisation.ilike(sql_pats[0])
            for pat in sql_pats[1:]:
                dom_cond = dom_cond | Course.course_name.ilike(pat) | Course.specialisation.ilike(pat)
            base_query = base_query.where(dom_cond)

    query = base_query
    or_fallback_cond = None
    if search:
        import re as _re
        s_clean = " ".join(search.strip().split())
        s_low = s_clean.lower()
        alias_map = {
            "master of science": ["msc", "m.sc", "master of science", "ms ", "m.s"],
            "msc": ["msc", "m.sc", "master of science", "ms "],
            "bachelor of science": ["bsc", "b.sc", "bachelor of science", "bs "],
            "bsc": ["bsc", "b.sc", "bachelor of science"],
            "master of arts": ["ma ", "m.a", "master of arts"],
            "bachelor of arts": ["ba ", "b.a", "bachelor of arts"],
            "master of business administration": ["mba", "master of business administration", "executive mba"],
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
            "cybersecurity": ["cybersecurity", "cyber security", "information security", "infosec"],
            "biotechnology": ["biotechnology", "biotech"],
            "supply chain": ["supply chain", "logistics", "procurement"],
            "human resources": ["human resource", "hrm", "people management"],
            "aviation": ["aviation", "airline", "airport", "air transport"],
            "hospitality": ["hospitality", "hotel management", "tourism", "culinary"],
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
    count_subq = query.with_only_columns(Course.id.label("cid"), Course.course_name.label("cname")).subquery()
    count_stmt = select(
        func.count(count_subq.c.cid),
        func.count(distinct(func.lower(func.trim(count_subq.c.cname)))),
    )
    total_matching, unique_matching = (await db.execute(count_stmt)).one()

    query = query.order_by(*order_cols)
    if offset:
        query = query.offset(offset)
    fetch_cap = min(100000, max(limit * (10 if unique_names else 4), 5000 if unique_names else 250)) if limit is not None else None
    if fetch_cap is not None:
        query = query.limit(fetch_cap)

    result = await db.execute(query)
    courses = result.scalars().all()
    if not courses and or_fallback_cond is not None:
        fb_base = base_query.where(or_fallback_cond)
        fb_subq = fb_base.with_only_columns(Course.id.label("cid"), Course.course_name.label("cname")).subquery()
        fb_count_stmt = select(
            func.count(fb_subq.c.cid),
            func.count(distinct(func.lower(func.trim(fb_subq.c.cname)))),
        )
        total_matching, unique_matching = (await db.execute(fb_count_stmt)).one()
        fb_q = fb_base.order_by(*order_cols)
        if fetch_cap is not None:
            fb_q = fb_q.limit(fetch_cap)
        courses = (await db.execute(fb_q)).scalars().all()

    dl_filter = degree_level.upper().strip() if (degree_level and degree_level.upper() not in ["ALL", "ANY"]) else None
    output = []
    seen_titles = set()
    for c in courses:
        classified = EligibilityEngine.classify_course_level(c.course_name, c.degree_level)
        if dl_filter == "UNDERGRADUATE" and classified in {"POSTGRADUATE", "DOCTORATE"}:
            continue
        if dl_filter == "POSTGRADUATE" and classified in {"UNDERGRADUATE", "FOUNDATION", "DOCTORATE"}:
            continue
        if dl_filter == "DOCTORATE" and classified != "DOCTORATE":
            continue
        if dl_filter in {"FOUNDATION", "DIPLOMA"}:
            raw_dl = (c.degree_level or "").upper()
            cname_l = (c.course_name or "").lower()
            if classified != "FOUNDATION" and raw_dl not in {"DIPLOMA", "FOUNDATION"} and not any(k in cname_l for k in ("diploma", "foundation", "pathway", "certificate")):
                continue
        if unique_names:
            key = (c.course_name or "").strip().lower()
            if not key or key in seen_titles:
                continue
            seen_titles.add(key)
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
    response.headers["X-Total-Count"] = str(int(total_matching or 0))
    response.headers["X-Unique-Count"] = str(int(unique_matching or 0))
    return output


@router.post("/ingest-portal-data", summary="Run Live Staging & Quarantine Ingestion from portal-data-2026-12-11")
async def ingest_portal_data(
    folder_path: Optional[str] = None,
    max_rows_per_source: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    from app.services.portal_ingestion_service import PortalIngestionService
    return await PortalIngestionService.ingest_portal_folder(
        db=db,
        folder_path=folder_path,
        max_rows_per_source=max_rows_per_source,
    )


@router.get("/quarantine-logs", summary="Inspect Quarantined CSV Rows")
async def get_quarantine_logs(
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    from app.models.university import QuarantineLog
    total = (await db.execute(select(func.count(QuarantineLog.id)))).scalar() or 0
    rows = (
        await db.execute(select(QuarantineLog).order_by(QuarantineLog.created_at.desc()).limit(limit))
    ).scalars().all()
    return {
        "total_quarantined": total,
        "items": [
            {
                "id": r.id,
                "source_file": r.source_file,
                "row_number": r.row_number,
                "program_id": r.program_id,
                "error_code": r.error_code,
                "error_reason": r.error_reason,
                "raw_payload": r.raw_payload,
            }
            for r in rows
        ],
    }


class N8nIngestItem(BaseModel):
    program_id: Optional[str] = None
    university_name: Optional[str] = None
    course_name: Optional[str] = None
    annual_tuition_fee: Optional[float] = None
    spring_tuition_fee: Optional[float] = None
    tuition_fee_currency: Optional[str] = None
    application_fee_amount: Optional[float] = None
    application_fee_currency: Optional[str] = None
    app_fee_waiver_available: Optional[bool] = None
    application_deadline_fall: Optional[str] = None
    application_deadline_spring: Optional[str] = None
    source_url: Optional[str] = None
    billing_unit: Optional[str] = "per_year"
    fee_academic_year: Optional[str] = None
    includes_fees: Optional[bool] = None
    quote_snippet: Optional[str] = None


class N8nIngestPayload(BaseModel):
    items: List[N8nIngestItem]


@router.post("/n8n-ingest", summary="Receive Official Webpage Scraped Fees & Deadlines from n8n")
async def ingest_from_n8n(
    payload: N8nIngestPayload,
    x_n8n_secret: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
):
    from datetime import datetime, timezone
    from app.api.v1.endpoints.settings import load_settings, save_settings
    from app.services.currency_service import CurrencyService

    settings = load_settings()
    expected_secret = (settings.get("n8n_workflow", {}).get("auth_secret") or "").strip()
    if expected_secret and (x_n8n_secret or "").strip() != expected_secret:
        raise HTTPException(status_code=401, detail="Invalid X-N8N-Secret header")

    import re as _re
    from urllib.parse import urlparse as _urlparse

    def _detect_source_year(explicit_yr: Optional[str], quote_txt: str) -> Optional[str]:
        if explicit_yr and _re.search(r"202[5-9]\s*[-/]\s*(?:20)?2[6-9]", explicit_yr):
            m_e = _re.search(r"(202[5-9])\s*[-/]\s*(?:20)?(2[6-9])", explicit_yr)
            return f"{m_e.group(1)}-{m_e.group(2)}" if m_e else explicit_yr.strip()[:20]
        m_q = _re.search(r"(202[5-9])\s*[-/]\s*(?:20)?(2[6-9])", quote_txt or "")
        if m_q:
            return f"{m_q.group(1)}-{m_q.group(2)}"
        return None

    def _domain_matches_uni(src_url: str, uni_site: str) -> bool:
        try:
            sh = (_urlparse(src_url).hostname or "").lower().removeprefix("www.")
            uh = (_urlparse(uni_site).hostname or "").lower().removeprefix("www.")
            if not sh or not uh:
                return False
            s_parts = sh.split(".")
            u_parts = uh.split(".")
            s_root = ".".join(s_parts[-3:]) if len(s_parts) >= 3 and s_parts[-2] in {"ac", "edu", "gov", "org", "co"} else ".".join(s_parts[-2:])
            u_root = ".".join(u_parts[-3:]) if len(u_parts) >= 3 and u_parts[-2] in {"ac", "edu", "gov", "org", "co"} else ".".join(u_parts[-2:])
            return s_root == u_root
        except Exception:
            return False

    updated = 0
    staged_cnt = 0
    auto_approved_cnt = 0
    unchanged_cnt = 0
    not_found_cnt = 0
    locked_partner_cnt = 0
    quarantined_cnt = 0
    now = datetime.now(timezone.utc)
    for item in payload.items:
        course = None
        if item.program_id:
            course = (await db.execute(select(Course).where((Course.program_id == item.program_id) | (Course.id == item.program_id)))).scalars().first()
        if not course and item.university_name and item.course_name:
            course = (
                await db.execute(
                    select(Course)
                    .join(University)
                    .where(func.lower(University.name) == item.university_name.strip().lower())
                    .where(func.lower(Course.course_name) == item.course_name.strip().lower())
                )
            ).scalars().first()
        if not course:
            not_found_cnt += 1
            continue
        if course.confidence_level == "VERIFIED_PARTNER":
            locked_partner_cnt += 1
            continue

        from app.models.university import CourseStaging, QuarantineLog
        from app.services.fee_validator import (
            COUNTRY_DEFAULT_CURRENCY,
            normalize_and_validate_fee,
            normalize_deadline,
            validate_application_fee,
        )
        import hashlib

        uni_row = (await db.execute(select(University).where(University.id == course.university_id))).scalars().first()
        default_curr = COUNTRY_DEFAULT_CURRENCY.get(uni_row.country if uni_row else "", "USD")
        curr = (item.tuition_fee_currency or course.tuition_fee_currency or default_curr).strip().upper()
        quote_str = (item.quote_snippet or "").strip()
        b_unit = (item.billing_unit or "per_year").strip().lower()
        src_year = _detect_source_year(item.fee_academic_year, quote_str)
        prior_year_labelled = False
        staged_fee = float(course.annual_tuition_fee or 0.0)
        if item.annual_tuition_fee is not None and item.annual_tuition_fee > 0:
            chk = normalize_and_validate_fee(
                raw_fee_native=float(item.annual_tuition_fee),
                billing_unit=b_unit,
                duration_years=max(0.5, (course.duration_months or 12) / 12.0),
                currency=curr,
                course_name=course.course_name,
                quote_snippet=quote_str,
            )
            if chk["status"] == "quarantined":
                # Keep valid explicitly-dated prior-year fees (e.g. 2026-27) labelled accurately instead of discarding
                if "STALE_YEAR" in str(chk.get("reason", "")) and src_year in {"2025-26", "2026-27"}:
                    prior_year_labelled = True
                    staged_fee = float(item.annual_tuition_fee)
                else:
                    quarantined_cnt += 1
                    db.add(QuarantineLog(
                        source_file="N8N_INGEST",
                        row_number=0,
                        program_id=course.program_id or course.id,
                        error_code="ERR_FEE_SANITY_CAP",
                        error_reason=f"ERR_FEE_SANITY_CAP: {chk['reason']}",
                        raw_payload=item.model_dump(),
                    ))
                    continue
            else:
                staged_fee = float(chk["yr1_tuition_native"])

        old_fee = float(course.annual_tuition_fee or 0.0)
        if old_fee > 0 and staged_fee > 0 and staged_fee < old_fee * 0.75:
            quarantined_cnt += 1
            db.add(QuarantineLog(
                source_file="N8N_INGEST",
                row_number=0,
                program_id=course.program_id or course.id,
                error_code="ERR_SEVERE_DROP",
                error_reason=f"ERR_SEVERE_DROP: {curr} {staged_fee:,.0f} is >25% below existing {old_fee:,.0f}",
                raw_payload=item.model_dump(),
            ))
            continue

        staged_spring_fee = getattr(course, "spring_tuition_fee", None)
        if item.spring_tuition_fee is not None and item.spring_tuition_fee > 0:
            sf_chk = normalize_and_validate_fee(
                raw_fee_native=float(item.spring_tuition_fee),
                billing_unit=b_unit,
                duration_years=max(0.5, (course.duration_months or 12) / 12.0),
                currency=curr,
                course_name=course.course_name,
                quote_snippet=quote_str,
            )
            if sf_chk["status"] == "verified":
                staged_spring_fee = float(sf_chk["yr1_tuition_native"])

        old_af = float(course.application_fee_amount or 0.0)
        staged_af = old_af
        staged_af_curr = (item.application_fee_currency or course.application_fee_currency or curr).strip().upper()[:10]
        if item.application_fee_amount is not None:
            af_chk = validate_application_fee(
                amount=float(item.application_fee_amount),
                quote_snippet=quote_str,
                compact_source=quote_str,
                currency=staged_af_curr,
            )
            if af_chk["status"] == "verified" and (float(af_chk["amount"]) > 0 or old_af <= 0):
                staged_af = float(af_chk["amount"])

        norm_dl_fall = normalize_deadline(item.application_deadline_fall) if item.application_deadline_fall else None
        norm_dl_spring = normalize_deadline(item.application_deadline_spring) if item.application_deadline_spring else None
        staged_dl = norm_dl_fall[:50] if norm_dl_fall else course.application_deadline_fall
        staged_dl_spring = norm_dl_spring[:50] if norm_dl_spring else course.application_deadline_spring
        old_spring = float(getattr(course, "spring_tuition_fee", None) or 0.0)
        if abs(staged_fee - old_fee) < 1.0 and abs(float(staged_spring_fee or 0.0) - old_spring) < 1.0 and abs(staged_af - old_af) < 1.0 and staged_dl == course.application_deadline_fall and staged_dl_spring == course.application_deadline_spring:
            unchanged_cnt += 1
            continue

        # Evidence-based auto-approval gate: only approve crystal-clear official-domain, quoted, <=20% changes
        eff_src_url = (item.source_url or course.source_url or "https://official.edu").strip()[:500]
        uni_site = (uni_row.official_website if uni_row else "") or ""
        fee_digits = str(int(round(staged_fee)))
        quote_compact = _re.sub(r"[,\s]", "", quote_str)
        quote_has_amt = bool(staged_fee > 0 and fee_digits in quote_compact)
        pct_change = (abs(staged_fee - old_fee) / old_fee) if (old_fee > 0 and staged_fee > 0) else 1.0
        auto_ok = (
            not prior_year_labelled
            and src_year == "2027-28"
            and _domain_matches_uni(eff_src_url, uni_site)
            and quote_has_amt
            and pct_change <= 0.20
        )
        row_review_status = "AUTO_APPROVED" if auto_ok else "PENDING_REVIEW"

        u_name = uni_row.name if uni_row else (item.university_name or "University")
        r_hash = hashlib.sha256(f"{course.id}:{staged_fee}:{staged_spring_fee}:{staged_af}:{src_year}:{quote_str}".encode()).hexdigest()
        existing_stg = (
            await db.execute(
                select(CourseStaging)
                .where(CourseStaging.program_id == course.id)
                .where(CourseStaging.intake_status == "PENDING_REVIEW")
            )
        ).scalars().first()
        stg_spec = (quote_str or "Submitted via n8n official page sync")[:200]
        if existing_stg:
            existing_stg.annual_tuition_fee = staged_fee
            existing_stg.spring_tuition_fee = staged_spring_fee
            existing_stg.tuition_fee_currency = curr
            existing_stg.annual_tuition_fee_inr = CurrencyService.convert(staged_fee, curr, "INR") if staged_fee > 0 else 0.0
            existing_stg.application_fee_amount = staged_af
            existing_stg.application_fee_currency = staged_af_curr
            existing_stg.application_deadline_fall = staged_dl
            existing_stg.application_deadline_spring = staged_dl_spring
            existing_stg.specialisation = stg_spec
            existing_stg.source_url = eff_src_url
            existing_stg.fee_academic_year = src_year
            existing_stg.fee_basis = b_unit
            existing_stg.includes_fees = item.includes_fees
            existing_stg.quote_snippet = quote_str or None
            existing_stg.checked_at = now
            existing_stg.review_status = row_review_status
            existing_stg.row_hash = r_hash
        else:
            db.add(CourseStaging(
                program_id=course.id,
                source_file="N8N_SCRAPE_DIFF",
                university_name=u_name,
                country=uni_row.country if uni_row else "Global",
                city=(uni_row.city if uni_row else None) or "Central",
                qs_ranking=uni_row.qs_ranking if uni_row else None,
                official_website=uni_site or eff_src_url,
                course_name=course.course_name,
                degree_level=course.degree_level or "PG",
                specialisation=stg_spec,
                duration_months=course.duration_months or 12,
                tuition_fee_currency=curr,
                annual_tuition_fee=staged_fee,
                spring_tuition_fee=staged_spring_fee,
                annual_tuition_fee_inr=CurrencyService.convert(staged_fee, curr, "INR") if staged_fee > 0 else 0.0,
                application_fee_amount=staged_af,
                application_fee_currency=staged_af_curr,
                app_fee_waiver_available=bool(item.app_fee_waiver_available) if item.app_fee_waiver_available is not None else bool(course.app_fee_waiver_available),
                application_deadline_fall=staged_dl,
                application_deadline_spring=staged_dl_spring,
                intake_status="PENDING_REVIEW",
                source_url=eff_src_url,
                fee_academic_year=src_year,
                fee_basis=b_unit,
                includes_fees=item.includes_fees,
                quote_snippet=quote_str or None,
                checked_at=now,
                review_status=row_review_status,
                row_hash=r_hash,
            ))
        if auto_ok:
            auto_approved_cnt += 1
        else:
            staged_cnt += 1
        updated += 1

    await db.commit()
    n8n = settings.get("n8n_workflow", {})
    n8n["last_sync_at"] = now.isoformat()
    n8n["last_sync_summary"] = (
        f"Staged {updated} diffs ({auto_approved_cnt} auto-approved, {staged_cnt} pending review, "
        f"{unchanged_cnt} unchanged, {quarantined_cnt} quarantined, {not_found_cnt} not found)"
    )
    settings["n8n_workflow"] = n8n
    save_settings(settings)
    return {
        "status": "SUCCESS",
        "updated": updated,
        "staged_pending_review": staged_cnt,
        "auto_approved": auto_approved_cnt,
        "unchanged": unchanged_cnt,
        "not_found": not_found_cnt,
        "locked_partner": locked_partner_cnt,
        "quarantined": quarantined_cnt,
    }


class N8nAccommodationItem(BaseModel):
    university_id: Optional[str] = None
    university_name: Optional[str] = None
    raw_rent: Optional[float] = None
    billing_unit: Optional[str] = "per_year"
    currency: Optional[str] = None
    source_type: Optional[str] = "UNI_HALLS"
    source_url: Optional[str] = None
    quote_snippet: Optional[str] = None


class N8nAccommodationPayload(BaseModel):
    items: List[N8nAccommodationItem]


@router.get("/n8n-accommodation-batch", summary="List Universities for n8n Accommodation Sync")
async def get_n8n_accommodation_batch(
    limit: int = 100,
    country: Optional[str] = None,
    x_n8n_secret: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
):
    from app.api.v1.endpoints.settings import load_settings
    from app.services.university_adapters import is_manual_partner_domain
    settings = load_settings()
    expected_secret = (settings.get("n8n_workflow", {}).get("auth_secret") or "").strip()
    if expected_secret and (x_n8n_secret or "").strip() != expected_secret:
        raise HTTPException(status_code=401, detail="Invalid X-N8N-Secret header")

    safe_limit = max(1, min(2000, int(limit or 100)))
    q = (
        select(University)
        .where(~University.official_website.ilike("%learnoverseas.com%"))
        .where(~University.official_website.ilike("%oncampus.global%"))
        .where(~University.country.ilike("%search and selection%"))
        .order_by(University.qs_ranking.asc().nullslast())
        .limit(safe_limit * 2)
    )
    if country and country.strip():
        q = q.where(func.lower(University.country) == country.strip().lower())
    unis = (await db.execute(q)).scalars().all()
    clean_unis = [
        u for u in unis
        if u.official_website and u.official_website.startswith("http") and not is_manual_partner_domain(u.official_website)
    ][:safe_limit]
    return {
        "universities": [
            {
                "university_id": u.id,
                "university_name": u.name,
                "country": u.country,
                "city": u.city,
                "official_website": u.official_website,
            }
            for u in clean_unis
        ]
    }


@router.post("/n8n-accommodation-ingest", summary="Receive Official University Accommodation Fees from n8n")
async def ingest_accommodation_from_n8n(
    payload: N8nAccommodationPayload,
    x_n8n_secret: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
):
    from datetime import datetime, timezone
    import hashlib
    from app.api.v1.endpoints.settings import load_settings
    from app.models.university import CourseStaging, QuarantineLog
    from app.services.accommodation_service import should_stage_living_diff
    from app.services.currency_service import CurrencyService
    from app.services.fee_validator import normalize_and_validate_accommodation

    settings = load_settings()
    expected_secret = (settings.get("n8n_workflow", {}).get("auth_secret") or "").strip()
    if expected_secret and (x_n8n_secret or "").strip() != expected_secret:
        raise HTTPException(status_code=401, detail="Invalid X-N8N-Secret header")

    updated = 0
    skipped = 0
    quarantined = 0
    for item in payload.items:
        uni = None
        if item.university_id:
            uni = (await db.execute(select(University).where(University.id == item.university_id))).scalars().first()
        if not uni and item.university_name:
            uni = (await db.execute(select(University).where(func.lower(University.name) == item.university_name.strip().lower()))).scalars().first()
        if not uni or item.raw_rent is None or item.raw_rent <= 0:
            continue

        from app.services.fee_validator import COUNTRY_DEFAULT_CURRENCY
        default_curr = COUNTRY_DEFAULT_CURRENCY.get(uni.country, "USD")
        curr = (item.currency or default_curr).strip().upper()[:10]
        chk = normalize_and_validate_accommodation(
            raw_amount=float(item.raw_rent),
            billing_unit=item.billing_unit or "per_year",
            currency=curr,
            quote_snippet=item.quote_snippet or "",
        )
        if chk["status"] == "quarantined":
            db.add(QuarantineLog(
                source_file="N8N_ACCOMMODATION_INGEST",
                row_number=0,
                program_id=uni.id,
                error_code="ERR_ACCOMMODATION",
                error_reason=f"ERR_ACCOMMODATION: {chk['reason']}",
                raw_payload=item.model_dump(),
            ))
            quarantined += 1
            continue

        staged_acc = float(chk["annual_accommodation_local"])
        old_acc = float(getattr(uni, "annual_accommodation_local", None) or 0.0)
        living_source = "Verified Place Override" if (getattr(uni, "accommodation_verified_at", None) and old_acc > 0) else "University Benchmark"
        decision, staged_acc = should_stage_living_diff(
            existing_annual_local=old_acc,
            living_source=living_source,
            new_annual_local=staged_acc,
            source_type=item.source_type or "UNI_HALLS",
            visa_floor_local=0.0,
        )
        if decision != "PENDING_ACC_REVIEW":
            skipped += 1
            continue

        quote = (item.quote_snippet or "Verified from official housing page").strip()[:200]
        src_url = (item.source_url or uni.official_website or "https://official.edu").strip()[:500]
        r_hash = hashlib.sha256(f"ACC:{uni.id}:{staged_acc}:{curr}:{quote}".encode()).hexdigest()
        existing_stg = (
            await db.execute(
                select(CourseStaging)
                .where(CourseStaging.program_id == uni.id)
                .where(CourseStaging.intake_status == "PENDING_ACC_REVIEW")
            )
        ).scalars().first()
        if existing_stg:
            existing_stg.annual_tuition_fee = staged_acc
            existing_stg.tuition_fee_currency = curr
            existing_stg.annual_tuition_fee_inr = CurrencyService.convert(staged_acc, curr, "INR")
            existing_stg.specialisation = quote
            existing_stg.source_url = src_url
            existing_stg.row_hash = r_hash
        else:
            db.add(CourseStaging(
                program_id=uni.id,
                source_file="N8N_ACC_DIFF",
                university_name=uni.name,
                country=uni.country,
                city=uni.city or "Central",
                qs_ranking=uni.qs_ranking,
                official_website=uni.official_website or src_url,
                course_name="University Student Accommodation (Annual)",
                degree_level="HOUSING",
                specialisation=quote,
                duration_months=12,
                tuition_fee_currency=curr,
                annual_tuition_fee=staged_acc,
                annual_tuition_fee_inr=CurrencyService.convert(staged_acc, curr, "INR"),
                intake_status="PENDING_ACC_REVIEW",
                source_url=src_url,
                row_hash=r_hash,
            ))
        updated += 1

    await db.commit()
    return {"status": "SUCCESS", "updated": updated, "skipped": skipped, "quarantined": quarantined}
