import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import get_current_user, require_roles
from app.models.user import User
from app.models.student import Student
from app.models.roadmap import Roadmap, RoadmapTask
from app.models.assessment import CounsellorAssessment
from app.models.recommendation import Recommendation
from app.models.university import Course, University
from app.services.roadmap_engine import RoadmapEngine
from app.services.pdf_service import PDFService
from app.schemas.roadmap import (
    RoadmapResponse,
    RoadmapTaskResponse,
    TaskStatusUpdateRequest
)

router = APIRouter()


@router.post(
    "/generate/{student_id}",
    response_model=RoadmapResponse,
    summary="Generate 20-Stage Dynamic Roadmap (Requires Counsellor Approval)"
)
async def generate_roadmap(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN"))
):
    try:
        roadmap = await RoadmapEngine.generate_student_roadmap(student_id, db)
        return roadmap
    except PermissionError as pe:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(pe))
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.get(
    "/student/{student_id}",
    response_model=RoadmapResponse,
    summary="Get Interactive Student Roadmap"
)
async def get_student_roadmap(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = await db.execute(
        select(Roadmap)
        .options(selectinload(Roadmap.tasks))
        .where(Roadmap.student_id == student_id)
    )
    roadmap = query.scalars().first()
    if not roadmap:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roadmap has not been generated for this student yet."
        )

    task_responses = [
        RoadmapTaskResponse(
            id=t.id,
            stage_name=t.stage_name,
            task_title=t.task_title,
            description=t.description,
            owner_type=t.owner_type,
            priority=t.priority,
            start_date=t.start_date,
            due_date=t.due_date,
            status=t.status,
            required_documents=t.required_documents or [],
            supporting_instructions=t.supporting_instructions,
            completed_at=t.completed_at
        )
        for t in roadmap.tasks
    ]

    return RoadmapResponse(
        id=roadmap.id,
        student_id=roadmap.student_id,
        target_intake=roadmap.target_intake,
        target_departure_date=roadmap.target_departure_date,
        overall_progress_percent=roadmap.overall_progress_percent,
        is_active=roadmap.is_active,
        tasks=task_responses,
        created_at=roadmap.created_at
    )


@router.patch(
    "/tasks/{task_id}/status",
    summary="Update Roadmap Task Status & Progress"
)
async def update_task_status(
    task_id: str,
    payload: TaskStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        updated = await RoadmapEngine.update_task_status(
            task_id=task_id,
            new_status=payload.status,
            actor_id=current_user.id,
            db=db
        )
        return {
            "status": "SUCCESS",
            "task_id": updated.id,
            "task_status": updated.status,
            "completed_at": updated.completed_at
        }
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.get(
    "/export/pdf/{student_id}",
    summary="Download Official Study Abroad Execution Roadmap PDF"
)
@router.get(
    "/pdf/{student_id}",
    summary="Download Official Study Abroad Execution Roadmap PDF (Alias)"
)
async def export_roadmap_pdf(
    student_id: str,
    include_all: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Fetch student with relations
    sq = await db.execute(
        select(Student)
        .options(
            selectinload(Student.academics),
            selectinload(Student.examinations),
            selectinload(Student.preferences),
            selectinload(Student.financials),
            selectinload(Student.assessment),
            selectinload(Student.roadmap).selectinload(Roadmap.tasks),
            selectinload(Student.recommendations).selectinload(Recommendation.course).selectinload(Course.university)
        )
        .where(Student.id == student_id)
    )
    student = sq.scalars().first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found."
        )

    # 1. Ensure assessment exists
    if not student.assessment:
        try:
            from app.services.ai_counsellor_service import AICounsellorService
            await AICounsellorService.generate_counsellor_assessment(student_id, db)
            await db.refresh(student, ["assessment"])
        except Exception:
            pass

    # 2. Ensure recommendations exist
    if not student.recommendations or len(student.recommendations) == 0:
        try:
            from app.services.recommendation_service import RecommendationService
            await RecommendationService.generate_recommendations_for_student(student_id, db)
            sq_recs = await db.execute(
                select(Student).options(
                    selectinload(Student.recommendations).selectinload(Recommendation.course).selectinload(Course.university)
                ).where(Student.id == student_id)
            )
            fresh_st = sq_recs.scalars().first()
            if fresh_st:
                student.recommendations = fresh_st.recommendations
        except Exception:
            pass

    # 3. Ensure roadmap and its 20 tasks exist (provisional roadmap for immediate export)
    if not student.roadmap or not student.roadmap.tasks:
        try:
            await RoadmapEngine.generate_student_roadmap(student_id, db, allow_provisional=True)
            sq_rm = await db.execute(
                select(Roadmap)
                .options(selectinload(Roadmap.tasks))
                .execution_options(populate_existing=True)
                .where(Roadmap.student_id == student_id)
            )
            fresh_roadmap = sq_rm.scalars().first()
            if fresh_roadmap:
                student.roadmap = fresh_roadmap
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Could not initialize roadmap: {str(e)}"
            )

    # Filter approved recommendations (and sanitize cached DB rows for PDF export)
    from app.services.eligibility_engine import EligibilityEngine

    def _is_valid_pdf_rec(r) -> bool:
        c = getattr(r, "course", None)
        u = getattr(c, "university", None)
        if not c or not u:
            return False
        cname_low = (c.course_name or "").lower()
        uname_low = (u.name or "").lower()
        url_low = (getattr(c, "source_url", "") or "").lower()
        if (
            any(tok in cname_low for tok in ("online", "distance learning", "part-time", "pgcert", "certificate", "visiting", "non-degree", "pg diploma", "postgraduate diploma", "global access", "graduate track"))
            or any(tok in uname_low for tok in ("extension", " pge", "pge ", "professional & global education"))
            or re.search(r"\bextension\b", cname_low)
            or ("pge" in uname_low.split())
            or re.search(r"(?:^https?://online\.|//online\.|/online/|/distance-learning/)", url_low)
        ):
            return False
        student_track = EligibilityEngine._detect_student_track(student)
        if EligibilityEngine._check_country_currency_domain_and_floor(c, u, student_track, student.preferences):
            return False
        ok, _, _, _ = EligibilityEngine._evaluate_domain_compatibility(student, c, track=student_track, university_name=u.name or "")
        return bool(ok)

    # TEMPORARY: include_all=True exports every deduplicated matched university for audit/review.
    if include_all:
        from app.services.domain_taxonomy import DomainTaxonomy
        all_pool = []
        seen_unis_all = set()
        seen_courses_all = set()
        for r in (student.recommendations or []):
            if not _is_valid_pdf_rec(r):
                continue
            u_key = DomainTaxonomy.canonicalize_university(r.course.university.name or "")
            c_key = DomainTaxonomy.course_dedup_key(r.course.university.name or "", r.course.course_name or "")
            if u_key in seen_unis_all or c_key in seen_courses_all:
                continue
            seen_unis_all.add(u_key)
            seen_courses_all.add(c_key)
            all_pool.append(r)
        tier_rank = {"AMBITIOUS": 0, "REACH": 0, "COMPETITIVE": 0, "MODERATE": 1, "SAFE": 2, "POTENTIALLY_ELIGIBLE": 3}
        all_pool.sort(key=lambda r: (tier_rank.get((r.category or "").upper(), 4), (getattr(r.course.university, "qs_ranking", None) or 9999), -(getattr(r, "matching_score", 0) or 0)))
        approved_recs = all_pool
    else:
        approved_recs = [r for r in (student.recommendations or []) if r.is_counsellor_approved and _is_valid_pdf_rec(r)]
    if not include_all and not approved_recs:
        from app.services.domain_taxonomy import DomainTaxonomy
        eligible_pool = []
        seen_unis = set()
        for r in (student.recommendations or []):
            if not _is_valid_pdf_rec(r):
                continue
            u_key = DomainTaxonomy.canonicalize_university(r.course.university.name or "")
            if u_key in seen_unis:
                continue
            seen_unis.add(u_key)
            eligible_pool.append(r)

        # Prefer verified catalog rows first before tier balancing
        conf_rank = {"VERIFIED_PARTNER": 0, "HIGH": 1, "VERIFIED": 1, "MEDIUM": 2}
        eligible_pool.sort(key=lambda r: (conf_rank.get((getattr(r.course, "confidence_level", "") or "").upper(), 3), -(getattr(r, "matching_score", 0) or 0)))

        # Balance across AMBITIOUS / MODERATE / SAFE tiers when available
        buckets = {"AMBITIOUS": [], "MODERATE": [], "SAFE": []}
        for r in eligible_pool:
            cat = (r.category or "MODERATE").upper()
            buckets.setdefault(cat, []).append(r)
        picked = []
        picked_ids = set()
        for tier_name, quota in (("AMBITIOUS", 1), ("MODERATE", 2), ("SAFE", 2)):
            for r in buckets.get(tier_name, [])[:quota]:
                picked.append(r)
                picked_ids.add(r.id)
        for r in eligible_pool:
            if len(picked) >= 5:
                break
            if r.id not in picked_ids:
                picked.append(r)
                picked_ids.add(r.id)
        approved_recs = picked[:5] if picked else (student.recommendations[:5] if student.recommendations else [])

    from app.services.currency_service import CurrencyService
    from app.services.domain_taxonomy import DomainTaxonomy
    from app.services.export_qa_gate import ExportBlockedError, assert_export_ready

    await CurrencyService.fetch_live_rates()

    # Pre-export QA gate: block duplicate canonical institutions, blank loan labels, missing FX, passed deadlines, or leaked scraper tags
    qa_rows = []
    seen_qa_unis = set()
    budget_val = float(getattr(getattr(student, "financials", None), "total_family_budget_inr", 0.0) or 0.0)
    dedup_approved = []
    for r in approved_recs:
        c_obj = r.course
        u_obj = c_obj.university
        if getattr(c_obj, "visa_eligible", 1) == 0:
            continue
        if str(getattr(c_obj, "delivery_mode", "ON_CAMPUS") or "ON_CAMPUS").upper() not in {"ON_CAMPUS", ""}:
            continue
        u_key = DomainTaxonomy.canonicalize_university(u_obj.name or "")
        if u_key in seen_qa_unis:
            continue
        seen_qa_unis.add(u_key)
        dedup_approved.append(r)
        curr = (getattr(c_obj, "tuition_fee_currency", None) or "USD").strip()
        fx_rate = float(CurrencyService.get_rate_to_inr(curr) or 0.0)
        qa_rows.append({
            "program_id": str(c_obj.id),
            "university_name": u_obj.name or "",
            "program_title": DomainTaxonomy.clean_program_title(c_obj.course_name or "", u_obj.name or ""),
            "verification_status": str(getattr(c_obj, "verification_status", "") or ""),
            "loan_label": "WITHIN_SELF_BUDGET" if budget_val > 0 else "BUDGET_NOT_SPECIFIED",
            "fx_rate_used": fx_rate,
            "final_deadline": str(getattr(c_obj, "final_deadline", "") or ""),
        })
    approved_recs = dedup_approved

    def _run_qa_gate(sync_conn):
        assert_export_ready(
            student_ref=str(student.id),
            records=qa_rows,
            sync_conn=sync_conn,
        )

    try:
        conn = await db.connection()
        await conn.run_sync(_run_qa_gate)
        await db.commit()
    except ExportBlockedError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "EXPORT_BLOCKED_QA_GATE", "violations": exc.violations},
        )

    pdf_bytes = PDFService.generate_roadmap_pdf(
        student=student,
        roadmap=student.roadmap,
        assessment=student.assessment,
        approved_recommendations=approved_recs
    )

    safe_name = f"{student.first_name}_{student.last_name}".strip().replace(" ", "_") or "Student"
    filename = f"LearnOverseas_All_Matches_{safe_name}.pdf" if include_all else f"LearnOverseas_Roadmap_{safe_name}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
