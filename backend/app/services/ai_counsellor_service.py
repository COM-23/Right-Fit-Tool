from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.student import Student
from app.models.recommendation import Recommendation
from app.models.assessment import CounsellorAssessment
from app.models.audit import AuditLog
from app.schemas.assessment import SWOTAnalysis, CounsellorAssessmentResponse


class AICounsellorService:
    @staticmethod
    async def generate_counsellor_assessment(
        student_id: str,
        db: AsyncSession
    ) -> CounsellorAssessmentResponse:
        """
        Synthesizes student profile, deterministic matches, and financial feasibility into a
        structured SWOT, Risk, and Counsellor Intelligence Report.
        Strictly grounded on evidence to prevent hallucination.
        """
        # Load student with all relations
        query = await db.execute(
            select(Student)
            .options(
                selectinload(Student.academics),
                selectinload(Student.examinations),
                selectinload(Student.preferences),
                selectinload(Student.financials),
                selectinload(Student.recommendations).selectinload(Recommendation.course)
            )
            .where(Student.id == student_id)
        )
        student = query.scalars().first()
        if not student:
            raise ValueError(f"Student {student_id} not found.")

        acad = student.academics
        exams = student.examinations or []
        prefs = student.preferences
        fin = student.financials
        recs = student.recommendations or []

        # 1. Synthesize Student Overview
        ielts = next((e for e in exams if e.exam_type == "IELTS"), None)
        ielts_str = f"IELTS {ielts.overall_score}" if ielts and ielts.overall_score else "English test pending"
        dest_str = ", ".join(prefs.preferred_countries) if prefs and prefs.preferred_countries else "Open"
        
        overview = (
            f"{student.first_name} {student.last_name} holds a {acad.highest_qualification if acad else 'qualification'} "
            f"in {acad.stream_specialisation if acad else 'General Stream'} with an undergraduate score of "
            f"{acad.undergraduate_percentage or 0.0:.1f}%. Language proficiency status: {ielts_str}. "
            f"Work experience: {acad.work_experience_months or 0} months. "
            f"Targeting {prefs.preferred_course if prefs else 'Postgraduate Study'} for "
            f"{prefs.target_intake_season if prefs else 'Fall'} {prefs.target_intake_year if prefs else 2027} "
            f"in destinations: {dest_str}. Declared liquid family budget is ₹{fin.total_family_budget_inr or 0:,.0f} "
            f"with education loan requirement: {'Yes' if fin and fin.loan_required else 'No'}."
        )

        # 2. Evidence-Based Strength Analysis
        strengths = []
        if acad and acad.undergraduate_percentage and acad.undergraduate_percentage >= 75.0:
            strengths.append(f"Strong academic standing with {acad.undergraduate_percentage:.1f}% undergraduate graduation performance.")
        elif acad and acad.undergraduate_percentage and acad.undergraduate_percentage >= 65.0:
            strengths.append(f"Consistent academic profile meeting standard Tier 1/2 admissions cutoffs ({acad.undergraduate_percentage:.1f}%).")

        if ielts and ielts.overall_score and ielts.overall_score >= 7.0:
            strengths.append(f"High language competence: IELTS overall band {ielts.overall_score} satisfies top-ranked university thresholds.")
        elif ielts and ielts.overall_score and ielts.overall_score >= 6.5:
            strengths.append(f"Standard direct entry language proficiency satisfied with IELTS {ielts.overall_score}.")

        if acad and acad.work_experience_months and acad.work_experience_months >= 12:
            strengths.append(f"{acad.work_experience_months} months of professional industry experience strengthens SOP and post-study employability.")

        if fin and fin.has_property_collateral:
            strengths.append("Property collateral available to secure premier low-interest nationalized bank education loans (e.g. SBI Global Ed-Vantage at ~9.15%).")

        if acad and acad.total_backlogs_history == 0:
            strengths.append("Clean academic record with zero historical backlogs, providing unrestricted eligibility across strict markets like Germany and UK Tier 1.")

        # 3. Evidence-Based Weakness Analysis
        weaknesses = []
        if acad and acad.active_backlogs and acad.active_backlogs > 0:
            weaknesses.append(f"Active backlogs ({acad.active_backlogs}) present. All pending subjects must be cleared prior to visa and unconditional offer issuance.")
        if acad and acad.total_backlogs_history and acad.total_backlogs_history > 3:
            weaknesses.append(f"Historical backlog record of {acad.total_backlogs_history} backlogs may restrict consideration at zero-tolerance institutions.")

        if acad and acad.academic_gap_years and acad.academic_gap_years > 1.0:
            weaknesses.append(f"Academic/career gap of {acad.academic_gap_years} years requires formal documentary justification (service certificates or medical records).")

        if not ielts or ielts.status != "COMPLETED":
            weaknesses.append("Missing verified English proficiency score; immediate test booking required to avoid missing round-1 intake deadlines.")
        elif ielts.overall_score and ielts.overall_score < 6.5:
            weaknesses.append(f"Current IELTS score of {ielts.overall_score} restricts direct entry at competitive universities requiring minimum 6.5.")

        if fin and fin.loan_required and fin.loan_eligibility_status not in ["PRE_APPROVED", "ELIGIBLE"] and not fin.has_property_collateral:
            weaknesses.append("Education loan path unconfirmed without property collateral; co-applicant income stability must be evaluated for unsecured lending.")

        # 4. Opportunity Analysis
        opportunities = []
        safe_matches = [r for r in recs if r.category == "SAFE"]
        mod_matches = [r for r in recs if r.category == "MODERATE"]
        pot_matches = [r for r in recs if r.category == "POTENTIALLY_ELIGIBLE"]

        if safe_matches:
            opportunities.append(f"{len(safe_matches)} Safe/Strong match course(s) identified with direct qualification.")
        if mod_matches:
            opportunities.append(f"{len(mod_matches)} Moderate match course(s) identified providing strong curriculum and brand recognition.")
        if pot_matches:
            opportunities.append(f"{len(pot_matches)} Potentially Eligible institution(s) reachable via targeted profile improvements (IELTS retake / GRE).")

        if prefs and "Germany" in prefs.preferred_countries and acad and (acad.total_backlogs_history or 0) <= 2:
            opportunities.append("Tuition-free public university education in Germany represents high-ROI pathway if German/English criteria are met.")

        if prefs and prefs.post_study_work_priority == "HIGH":
            opportunities.append("Targeting countries with 2-3 year stay-back post-study work permits (UK Graduate Route, Ireland Stamp 1G, Germany 18-month permit).")

        # 5. Risk Analysis
        risks = []
        if fin and fin.annual_budget_inr and fin.annual_budget_inr < 2000000.0 and prefs and any(c in ["United States", "United Kingdom"] for c in prefs.preferred_countries):
            risks.append("Financial Constraint: US/UK annual cost of attendance typically exceeds ₹25 Lakhs. High risk of visa refusal if funding proof is insufficient.")

        if not acad or not acad.tenth_percentage or not acad.twelfth_percentage:
            risks.append("Documentation Risk: Incomplete secondary school transcripts may delay initial university document screening.")

        if recs and all(r.category == "POTENTIALLY_ELIGIBLE" for r in recs):
            risks.append("Admission Risk: No safe backup institution confirmed; student at risk of missing intake if profile improvements are not achieved on schedule.")

        # 6. Prioritized Counsellor Next Steps
        next_steps = []
        if not ielts or (ielts.overall_score and ielts.overall_score < 6.5):
            next_steps.append("1. Immediate Exam Action: Schedule IELTS / PTE test date within 4 weeks and enroll in writing/speaking modules.")
        else:
            next_steps.append("1. Document Collection: Procure official university transcripts, 2 academic letters of recommendation (LORs), and current resume.")

        if fin and fin.loan_required:
            next_steps.append("2. Financial Pre-Sanction: Connect student with Learn Overseas banking desk (SBI / HDFC Credila) for loan sanction letter.")

        next_steps.append("3. University Shortlist Finalization: Review and confirm top 3-4 target programs with the student across Safe, Moderate, and Ambitious tiers.")
        next_steps.append("4. Statement of Purpose (SOP): Issue university-specific SOP guidelines aligning student academic projects with course modules.")

        swot = SWOTAnalysis(
            strengths=strengths,
            weaknesses=weaknesses,
            opportunities=opportunities,
            risks=risks
        )

        # Upsert Counsellor Assessment record
        ass_query = await db.execute(
            select(CounsellorAssessment).where(CounsellorAssessment.student_id == student.id)
        )
        assessment = ass_query.scalars().first()
        if not assessment:
            assessment = CounsellorAssessment(
                student_id=student.id,
                student_overview=overview,
                strengths_analysis=swot.strengths,
                weaknesses_analysis=swot.weaknesses,
                opportunities_analysis=swot.opportunities,
                risks_analysis=swot.risks,
                counsellor_next_steps=next_steps,
                approval_status="PENDING_REVIEW"
            )
            db.add(assessment)
        else:
            assessment.student_overview = overview
            assessment.strengths_analysis = swot.strengths
            assessment.weaknesses_analysis = swot.weaknesses
            assessment.opportunities_analysis = swot.opportunities
            assessment.risks_analysis = swot.risks
            assessment.counsellor_next_steps = next_steps
            # Keep existing approval status if already approved

        await db.commit()
        await db.refresh(assessment)

        return CounsellorAssessmentResponse(
            id=assessment.id,
            student_id=student.id,
            counsellor_id=assessment.counsellor_id,
            student_overview=assessment.student_overview,
            swot=swot,
            prioritized_next_steps=assessment.counsellor_next_steps,
            approval_status=assessment.approval_status,
            counsellor_notes=assessment.counsellor_notes,
            signed_off_at=assessment.signed_off_at,
            created_at=assessment.created_at
        )

    @staticmethod
    async def sign_off_assessment(
        student_id: str,
        action: str,  # APPROVE or REQUEST_REVISION
        counsellor_notes: Optional[str],
        confirmed_recommendation_ids: List[str],
        counsellor_id: str,
        db: AsyncSession
    ) -> CounsellorAssessmentResponse:
        """
        Enforces mandatory counsellor review and sign-off before student roadmap can be unlocked.
        """
        query = await db.execute(
            select(CounsellorAssessment).where(CounsellorAssessment.student_id == student_id)
        )
        assessment = query.scalars().first()
        if not assessment:
            raise ValueError(f"No assessment found for student {student_id}.")

        assessment.counsellor_id = counsellor_id
        assessment.counsellor_notes = counsellor_notes
        assessment.signed_off_at = datetime.now(timezone.utc)

        if action == "APPROVE":
            assessment.approval_status = "APPROVED"
            # Mark selected recommendations as approved
            if confirmed_recommendation_ids:
                recs_query = await db.execute(
                    select(Recommendation).where(
                        Recommendation.student_id == student_id,
                        Recommendation.id.in_(confirmed_recommendation_ids)
                    )
                )
            else:
                recs_query = await db.execute(
                    select(Recommendation).where(Recommendation.student_id == student_id)
                )
            for rec in recs_query.scalars().all():
                rec.is_counsellor_approved = True

            # Update student status to APPROVED
            student_query = await db.execute(select(Student).where(Student.id == student_id))
            student = student_query.scalars().first()
            if student:
                student.status = "APPROVED"

        elif action == "REQUEST_REVISION":
            assessment.approval_status = "REVISION_REQUESTED"

        # Log audit trail
        audit = AuditLog(
            actor_id=counsellor_id,
            actor_role="COUNSELLOR",
            action=f"ASSESSMENT_{action}",
            target_entity="CounsellorAssessment",
            target_id=assessment.id,
            details={
                "action": action,
                "notes": counsellor_notes,
                "confirmed_recommendation_count": len(confirmed_recommendation_ids)
            }
        )
        db.add(audit)
        await db.commit()
        await db.refresh(assessment)

        swot = SWOTAnalysis(
            strengths=assessment.strengths_analysis or [],
            weaknesses=assessment.weaknesses_analysis or [],
            opportunities=assessment.opportunities_analysis or [],
            risks=assessment.risks_analysis or []
        )

        return CounsellorAssessmentResponse(
            id=assessment.id,
            student_id=student_id,
            counsellor_id=counsellor_id,
            student_overview=assessment.student_overview,
            swot=swot,
            prioritized_next_steps=assessment.counsellor_next_steps,
            approval_status=assessment.approval_status,
            counsellor_notes=assessment.counsellor_notes,
            signed_off_at=assessment.signed_off_at,
            created_at=assessment.created_at
        )
