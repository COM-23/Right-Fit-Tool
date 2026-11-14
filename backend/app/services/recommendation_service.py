from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.student import Student
from app.models.university import Course, University
from app.models.recommendation import Recommendation, ProfileImprovement
from app.models.audit import AuditLog
from app.services.eligibility_engine import EligibilityEngine
from app.schemas.recommendation import RecommendationResponse, ProfileImprovementItem


class RecommendationService:
    @staticmethod
    async def generate_recommendations_for_student(
        student_id: str,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """
        Runs the deterministic matching engine across all active catalog courses for a student.
        Persists and returns recommendations categorized as SAFE, MODERATE, COMPETITIVE, POTENTIALLY_ELIGIBLE.
        """
        # Fetch student with all relations
        query = await db.execute(
            select(Student)
            .options(
                selectinload(Student.academics),
                selectinload(Student.examinations),
                selectinload(Student.preferences),
                selectinload(Student.financials),
                selectinload(Student.recommendations).selectinload(Recommendation.improvements)
            )
            .where(Student.id == student_id)
        )
        student = query.scalars().first()
        if not student:
            raise ValueError(f"Student with ID {student_id} not found.")

        # Clean up prior unapproved draft recommendations for this student
        existing_recs = await db.execute(
            select(Recommendation).where(
                Recommendation.student_id == student.id,
                Recommendation.is_counsellor_approved == False
            )
        )
        for old_rec in existing_recs.scalars().all():
            await db.delete(old_rec)
        await db.flush()

        # Fetch all courses with universities
        course_query = await db.execute(
            select(Course).options(selectinload(Course.university))
        )
        all_courses = course_query.scalars().all()

        results = []

        for course in all_courses:
            university = course.university
            evaluation = EligibilityEngine.evaluate_course_match(
                student=student,
                course=course,
                university=university
            )

            # Only retain matches that are SAFE, MODERATE, COMPETITIVE, or POTENTIALLY_ELIGIBLE
            if evaluation["category"] in ["SAFE", "MODERATE", "COMPETITIVE", "POTENTIALLY_ELIGIBLE"]:
                rec = Recommendation(
                    student_id=student.id,
                    course_id=course.id,
                    category=evaluation["category"],
                    matching_score=evaluation["matching_score"],
                    academic_match_status=evaluation["academic_match_status"],
                    exam_match_status=evaluation["exam_match_status"],
                    financial_match_status=evaluation["financial_match_status"],
                    eligibility_explanation=evaluation["eligibility_explanation"],
                    missing_requirements=evaluation["missing_requirements"],
                    is_counsellor_approved=False
                )
                db.add(rec)
                await db.flush()

                # Add profile improvements
                for imp_data in evaluation["improvements_needed"]:
                    improvement = ProfileImprovement(
                        recommendation_id=rec.id,
                        parameter_name=imp_data["parameter_name"],
                        current_value=imp_data["current_value"],
                        required_value=imp_data["required_value"],
                        gap_description=imp_data["gap_description"],
                        is_achievable=imp_data["is_achievable"],
                        recommended_action=imp_data["recommended_action"],
                        estimated_time_weeks=imp_data["estimated_time_weeks"],
                        expected_outcome=imp_data["expected_outcome"]
                    )
                    db.add(improvement)

                eval_copy = dict(evaluation)
                eval_copy["id"] = rec.id
                eval_copy["student_id"] = student.id
                eval_copy["is_counsellor_approved"] = False
                eval_copy["counsellor_override_reason"] = None
                eval_copy["created_at"] = rec.created_at
                results.append(eval_copy)

        await db.commit()
        return results

    @staticmethod
    async def override_recommendation(
        recommendation_id: str,
        action: str,  # APPROVE, REJECT, UPDATE_CATEGORY
        counsellor_reason: str,
        new_category: Optional[str],
        actor_id: str,
        db: AsyncSession
    ) -> Recommendation:
        """
        Enables counsellor to review, approve, override, or reject recommendations with mandatory audit log.
        """
        query = await db.execute(
            select(Recommendation).where(Recommendation.id == recommendation_id)
        )
        rec = query.scalars().first()
        if not rec:
            raise ValueError(f"Recommendation {recommendation_id} not found.")

        old_category = rec.category
        if action == "APPROVE":
            rec.is_counsellor_approved = True
            rec.counsellor_override_reason = counsellor_reason
        elif action == "REJECT":
            rec.is_counsellor_approved = False
            rec.counsellor_override_reason = f"REJECTED: {counsellor_reason}"
        elif action == "UPDATE_CATEGORY":
            if new_category:
                rec.category = new_category
                rec.counsellor_override_reason = f"Category changed from {old_category} to {new_category}. Reason: {counsellor_reason}"

        audit = AuditLog(
            actor_id=actor_id,
            actor_role="COUNSELLOR",
            action=f"RECOMMENDATION_{action}",
            target_entity="Recommendation",
            target_id=rec.id,
            details={
                "previous_category": old_category,
                "new_category": rec.category,
                "reason": counsellor_reason,
                "approved": rec.is_counsellor_approved
            }
        )
        db.add(audit)
        await db.commit()
        await db.refresh(rec)
        return rec
