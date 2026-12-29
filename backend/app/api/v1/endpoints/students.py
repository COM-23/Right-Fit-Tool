from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import get_current_user, require_roles
from app.models.user import User
from app.models.student import Student, StudentExamination
from app.models.audit import AuditLog
from app.schemas.student import StudentProfileResponse, StudentProfilePatch, normalize_exam_type

router = APIRouter()


@router.get("", summary="List All Student Profiles (Counsellor Dashboard)")
@router.get("/", summary="List All Student Profiles (Counsellor Dashboard)")
async def list_students(
    status_filter: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
    query = select(Student).options(
        selectinload(Student.academics),
        selectinload(Student.examinations),
        selectinload(Student.preferences),
        selectinload(Student.financials),
        selectinload(Student.assessment)
    )
    if status_filter:
        query = query.where(Student.status == status_filter)
    result = await db.execute(query)
    students = result.scalars().all()
    
    summary_list = []
    for s in students:
        acad = s.academics
        pref = s.preferences
        summary_list.append({
            "id": s.id,
            "crm_lead_id": s.crm_lead_id,
            "full_name": f"{s.first_name} {s.last_name}",
            "email": s.email,
            "phone": s.phone,
            "status": s.status,
            "highest_qualification": acad.highest_qualification if acad else None,
            "ug_percentage": acad.undergraduate_percentage if acad else None,
            "preferred_course": pref.preferred_course if pref else None,
            "preferred_countries": pref.preferred_countries if pref else [],
            "target_intake": f"{pref.target_intake_season} {pref.target_intake_year}" if pref else None,
            "passport_status": getattr(s, "passport_status", None),
            "passport_validity": getattr(s, "passport_validity", None),
            "assessment_status": s.assessment.approval_status if s.assessment else "NOT_GENERATED",
            "created_at": s.created_at
        })
    return summary_list


@router.get("/{student_id}", summary="Get Full Student Profile")
async def get_student_profile(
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
            selectinload(Student.financials),
            selectinload(Student.recommendations),
            selectinload(Student.assessment),
            selectinload(Student.roadmap)
        )
        .where(Student.id == student_id)
    )
    student = query.scalars().first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    return student


@router.patch("/{student_id}", summary="Update Student Profile Vectors")
async def update_student_profile(
    student_id: str,
    payload: StudentProfilePatch,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
    query = await db.execute(
        select(Student)
        .options(
            selectinload(Student.academics),
            selectinload(Student.examinations),
            selectinload(Student.preferences),
            selectinload(Student.financials),
            selectinload(Student.recommendations),
            selectinload(Student.assessment),
            selectinload(Student.roadmap),
        )
        .where(Student.id == student_id)
    )
    student = query.scalars().first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    if payload.marital_status is not None:
        student.marital_status = payload.marital_status.strip().upper()[:30]
    if payload.passport_status is not None:
        student.passport_status = payload.passport_status
    if payload.passport_validity is not None:
        student.passport_validity = payload.passport_validity

    acad = student.academics
    if acad:
        if payload.tenth_percentage is not None:
            acad.tenth_percentage = payload.tenth_percentage
        if payload.twelfth_percentage is not None:
            acad.twelfth_percentage = payload.twelfth_percentage
        if payload.undergraduate_percentage is not None:
            acad.undergraduate_percentage = payload.undergraduate_percentage
            if acad.undergraduate_scale == 10.0:
                acad.undergraduate_gpa = round(payload.undergraduate_percentage / 10.0, 2)
        if payload.active_backlogs is not None:
            acad.active_backlogs = payload.active_backlogs
            if (acad.total_backlogs_history or 0) < payload.active_backlogs:
                acad.total_backlogs_history = payload.active_backlogs
        if payload.total_backlogs_history is not None:
            acad.total_backlogs_history = max(payload.total_backlogs_history, acad.active_backlogs or 0)
        if payload.academic_gap_years is not None:
            acad.academic_gap_years = payload.academic_gap_years
        if payload.academic_status is not None:
            st_norm = payload.academic_status.strip().upper()
            if st_norm in {"PURSUING", "STUDYING", "IN_PROGRESS", "FINAL_YEAR"}:
                acad.academic_status = "PURSUING"
            elif st_norm in {"COMPLETED", "PASSED", "PASSED_OUT", "GRADUATED"}:
                acad.academic_status = "COMPLETED"
        if payload.work_experience_months is not None:
            acad.work_experience_months = payload.work_experience_months

    fin = student.financials
    if fin:
        if payload.total_family_budget_inr is not None:
            fin.total_family_budget_inr = payload.total_family_budget_inr
            if payload.annual_budget_inr is not None:
                fin.annual_budget_inr = round(payload.annual_budget_inr, 2)
            else:
                fin.annual_budget_inr = round(payload.total_family_budget_inr * 0.7, 2)
        elif payload.annual_budget_inr is not None:
            fin.annual_budget_inr = round(payload.annual_budget_inr, 2)
        if payload.loan_required is not None:
            fin.loan_required = payload.loan_required
        if payload.loan_amount_needed_inr is not None:
            fin.loan_amount_needed_inr = payload.loan_amount_needed_inr
        if payload.has_property_collateral is not None:
            fin.has_property_collateral = payload.has_property_collateral
        if payload.loan_plan_details is not None:
            fin.loan_plan_details = payload.loan_plan_details

    prefs = student.preferences
    if prefs:
        if payload.preferred_countries is not None:
            prefs.preferred_countries = payload.preferred_countries
        if payload.preferred_course is not None:
            prefs.preferred_course = payload.preferred_course

    def _upsert_exam(raw_type: Optional[str], score_val: Optional[float], group_types: set):
        if score_val is None and not raw_type:
            return
        ex_type = normalize_exam_type(raw_type or next(iter(group_types)))
        existing = next((e for e in (student.examinations or []) if normalize_exam_type(e.exam_type) == ex_type), None)
        if existing is None:
            existing = next((e for e in (student.examinations or []) if normalize_exam_type(e.exam_type) in group_types), None)
        if existing is None:
            existing = StudentExamination(
                student_id=student.id,
                exam_type=ex_type,
                status="COMPLETED" if (score_val or 0) > 0 else "NOT_ATTEMPTED",
                overall_score=score_val if (score_val or 0) > 0 else None,
            )
            db.add(existing)
        else:
            existing.exam_type = ex_type
            if score_val is not None:
                existing.overall_score = score_val if score_val > 0 else None
                existing.status = "COMPLETED" if score_val > 0 else "NOT_ATTEMPTED"
        if ex_type == "IELTS" and score_val is not None and score_val > 0:
            min_sub = max(5.0, round(score_val - 0.5, 1))
            existing.score_sub_reading = min_sub
            existing.score_sub_writing = min_sub
            existing.score_sub_listening = score_val
            existing.score_sub_speaking = score_val
        if ex_type == "GRE" and score_val is not None and score_val > 0:
            if payload.aptitude_quant_score is not None:
                existing.score_sub_quant = int(payload.aptitude_quant_score)
                if score_val >= 260:
                    existing.overall_score = float(score_val)
                    existing.score_sub_verbal = (
                        int(payload.aptitude_verbal_score)
                        if payload.aptitude_verbal_score is not None
                        else max(130, min(170, int(round(score_val - existing.score_sub_quant))))
                    )
            elif 130 <= score_val <= 180:
                q_est = min(170, int(round(score_val)))
                existing.score_sub_quant = q_est
                existing.overall_score = max(float(existing.overall_score or 0), float(145 + q_est))
                existing.score_sub_verbal = max(130, min(170, int(round(existing.overall_score - q_est))))
            elif score_val >= 260:
                q_est = min(170, max(130, int(round(130 + ((score_val - 260.0) / 80.0) * 40.0))))
                existing.overall_score = float(score_val)
                existing.score_sub_quant = q_est
                existing.score_sub_verbal = max(130, min(170, int(round(score_val - q_est))))

    if payload.english_score is not None or payload.english_exam_type is not None:
        _upsert_exam(payload.english_exam_type or "IELTS", payload.english_score, {"IELTS", "TOEFL", "PTE", "DUOLINGO"})
    if payload.aptitude_score is not None:
        _upsert_exam(payload.aptitude_exam_type or "GRE", payload.aptitude_score, {"GRE", "GMAT", "SAT", "ACT"})

    audit = AuditLog(
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="STUDENT_PROFILE_UPDATED",
        target_entity="Student",
        target_id=student.id,
        details=payload.model_dump(exclude_none=True),
    )
    db.add(audit)
    await db.commit()

    refreshed = await db.execute(
        select(Student)
        .options(
            selectinload(Student.academics),
            selectinload(Student.examinations),
            selectinload(Student.preferences),
            selectinload(Student.financials),
            selectinload(Student.recommendations),
            selectinload(Student.assessment),
            selectinload(Student.roadmap),
        )
        .where(Student.id == student_id)
    )
    return refreshed.scalars().first()


@router.delete("/{student_id}", summary="Delete Student Profile")
async def delete_student(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = await db.execute(select(Student).where(Student.id == student_id))
    student = query.scalars().first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    
    lead_id = student.crm_lead_id
    await db.delete(student)
    await db.commit()
    return {"status": "success", "message": f"Candidate {lead_id} removed.", "student_id": student_id}
