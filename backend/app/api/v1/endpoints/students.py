from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import get_current_user, require_roles
from app.models.user import User
from app.models.student import Student
from app.schemas.student import StudentProfileResponse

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
