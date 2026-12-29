import json
from datetime import datetime, date, timezone
from typing import Tuple, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.core.security import verify_superleap_signature, calculate_payload_hash
from app.models.webhook import WebhookEvent
from app.models.recommendation import Recommendation
from app.models.student import (
    Student,
    StudentAcademics,
    StudentExamination,
    StudentPreferences,
    StudentFinancials
)
from app.schemas.webhook import SuperleapWebhookPayload, WebhookProcessingResponse


class WebhookService:
    @staticmethod
    async def process_superleap_payload(
        raw_body: bytes,
        signature: Optional[str],
        headers: dict,
        db: AsyncSession,
        bypass_signature_for_test: bool = False
    ) -> WebhookProcessingResponse:
        payload_hash = calculate_payload_hash(raw_body)
        
        # Verify HMAC signature
        is_valid_sig = verify_superleap_signature(raw_body, signature) if not bypass_signature_for_test else True
        if not is_valid_sig:
            event = WebhookEvent(
                source="SUPERLEAP_CRM",
                crm_lead_id="UNKNOWN",
                payload_hash=payload_hash,
                headers=headers,
                raw_payload=raw_body.decode("utf-8", errors="replace"),
                signature_valid=False,
                processing_status="FAILED",
                error_message="Invalid HMAC-SHA256 signature in X-Superleap-Signature header."
            )
            db.add(event)
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid Superleap CRM webhook signature."
            )

        # Parse JSON
        try:
            payload_json = json.loads(raw_body.decode("utf-8"))
        except Exception as e:
            event = WebhookEvent(
                source="SUPERLEAP_CRM",
                crm_lead_id="UNKNOWN",
                payload_hash=payload_hash,
                headers=headers,
                raw_payload=raw_body.decode("utf-8", errors="replace"),
                signature_valid=True,
                processing_status="FAILED",
                error_message=f"JSON parsing error: {str(e)}"
            )
            db.add(event)
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Malformed JSON payload: {str(e)}"
            )

        crm_lead_id = payload_json.get("crm_lead_id", "UNKNOWN")

        # Idempotency check: Have we processed this exact lead & payload before?
        existing_event_query = await db.execute(
            select(WebhookEvent).where(
                WebhookEvent.crm_lead_id == crm_lead_id,
                WebhookEvent.payload_hash == payload_hash,
                WebhookEvent.processing_status == "COMPLETED"
            )
        )
        existing_event = existing_event_query.scalars().first()
        if existing_event:
            # Locate existing student
            student_query = await db.execute(select(Student).where(Student.crm_lead_id == crm_lead_id))
            existing_student = student_query.scalars().first()
            return WebhookProcessingResponse(
                status="COMPLETED",
                message="Idempotent request: Payload already processed.",
                crm_lead_id=crm_lead_id,
                student_id=existing_student.id if existing_student else None,
                idempotent_replay=True
            )

        # Validate through strict Pydantic Schema
        try:
            parsed_payload = SuperleapWebhookPayload.model_validate(payload_json)
        except Exception as e:
            event = WebhookEvent(
                source="SUPERLEAP_CRM",
                crm_lead_id=crm_lead_id,
                payload_hash=payload_hash,
                headers=headers,
                raw_payload=raw_body.decode("utf-8", errors="replace"),
                signature_valid=True,
                processing_status="FAILED",
                error_message=f"Validation error: {str(e)}"
            )
            db.add(event)
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Webhook payload validation failed: {str(e)}"
            )

        # Record incoming event
        event = WebhookEvent(
            source="SUPERLEAP_CRM",
            crm_lead_id=crm_lead_id,
            payload_hash=payload_hash,
            headers=headers,
            raw_payload=raw_body.decode("utf-8", errors="replace"),
            signature_valid=True,
            processing_status="PROCESSING"
        )
        db.add(event)
        await db.flush()

        # Normalize and Persist Student Profile
        student = await WebhookService._persist_student_data(parsed_payload, db)
        
        event.processing_status = "COMPLETED"
        event.processed_at = datetime.now(timezone.utc)
        await db.commit()

        return WebhookProcessingResponse(
            status="QUEUED",
            message="Student profile successfully ingested and queued for AI assessment.",
            crm_lead_id=crm_lead_id,
            student_id=student.id,
            idempotent_replay=False
        )

    @staticmethod
    async def _persist_student_data(payload: SuperleapWebhookPayload, db: AsyncSession) -> Student:
        # Check if student already exists by CRM lead ID
        query = await db.execute(select(Student).where(Student.crm_lead_id == payload.crm_lead_id))
        student = query.scalars().first()

        dob = None
        if payload.student.date_of_birth:
            try:
                dob = datetime.strptime(payload.student.date_of_birth, "%Y-%m-%d").date()
            except ValueError:
                dob = None

        passport_exp = None
        if getattr(payload.student, "passport_expiry", None):
            try:
                passport_exp = datetime.strptime(payload.student.passport_expiry, "%Y-%m-%d").date()
            except ValueError:
                passport_exp = None
        marital_status = (getattr(payload.student, "marital_status", None) or "SINGLE").strip().upper()[:30]
        passport_status = (getattr(payload.student, "passport_status", None) or "UNKNOWN").strip().upper()[:30]
        passport_validity = (getattr(payload.student, "passport_validity", None) or None)
        if passport_validity:
            passport_validity = str(passport_validity).strip().upper()[:40]

        if not student:
            student = Student(
                crm_lead_id=payload.crm_lead_id,
                first_name=payload.student.first_name,
                last_name=payload.student.last_name,
                email=payload.student.email,
                phone=payload.student.phone,
                date_of_birth=dob,
                nationality=payload.student.nationality,
                current_city=payload.student.current_city,
                marital_status=marital_status,
                passport_status=passport_status,
                passport_validity=passport_validity,
                passport_expiry=passport_exp,
                status="INTAKE_RECEIVED",
                consent_recorded=payload.dpdp_consent.consent_given if payload.dpdp_consent else True
            )
            db.add(student)
            await db.flush()
        else:
            student.first_name = payload.student.first_name
            student.last_name = payload.student.last_name
            student.email = payload.student.email
            student.marital_status = marital_status
            student.phone = payload.student.phone
            student.date_of_birth = dob
            student.nationality = payload.student.nationality
            student.current_city = payload.student.current_city
            student.passport_status = passport_status
            student.passport_validity = passport_validity
            student.passport_expiry = passport_exp
            student.status = "INTAKE_RECEIVED"
            await db.flush()

        # Upsert Academics
        norm_ug_pct = payload.academics.get_normalized_ug_percentage()
        acad_query = await db.execute(select(StudentAcademics).where(StudentAcademics.student_id == student.id))
        academics = acad_query.scalars().first()
        if not academics:
            academics = StudentAcademics(
                student_id=student.id,
                highest_qualification=payload.academics.highest_qualification,
                completion_year=payload.academics.completion_year,
                stream_specialisation=payload.academics.stream_specialisation,
                tenth_percentage=payload.academics.tenth_percentage,
                twelfth_percentage=payload.academics.twelfth_percentage,
                undergraduate_gpa=payload.academics.undergraduate_gpa,
                undergraduate_scale=payload.academics.undergraduate_scale,
                undergraduate_percentage=norm_ug_pct,
                postgraduate_gpa=payload.academics.postgraduate_gpa,
                postgraduate_percentage=payload.academics.postgraduate_percentage,
                active_backlogs=payload.academics.active_backlogs,
                total_backlogs_history=payload.academics.total_backlogs_history,
                academic_gap_years=payload.academics.academic_gap_years,
                gap_explanation=payload.academics.gap_explanation,
                work_experience_months=payload.academics.work_experience_months,
                work_experience_details=payload.academics.work_experience_details,
                academic_status=(payload.academics.academic_status or "").strip().upper() or None,
            )
            db.add(academics)
        else:
            academics.highest_qualification = payload.academics.highest_qualification
            academics.completion_year = payload.academics.completion_year
            academics.stream_specialisation = payload.academics.stream_specialisation
            academics.tenth_percentage = payload.academics.tenth_percentage
            academics.twelfth_percentage = payload.academics.twelfth_percentage
            academics.undergraduate_gpa = payload.academics.undergraduate_gpa
            academics.undergraduate_scale = payload.academics.undergraduate_scale
            academics.undergraduate_percentage = norm_ug_pct
            academics.postgraduate_gpa = payload.academics.postgraduate_gpa
            academics.postgraduate_percentage = payload.academics.postgraduate_percentage
            academics.active_backlogs = payload.academics.active_backlogs
            academics.total_backlogs_history = payload.academics.total_backlogs_history
            academics.academic_gap_years = payload.academics.academic_gap_years
            academics.gap_explanation = payload.academics.gap_explanation
            academics.work_experience_months = payload.academics.work_experience_months
            academics.work_experience_details = payload.academics.work_experience_details
            if payload.academics.academic_status:
                academics.academic_status = payload.academics.academic_status.strip().upper()

        # Re-sync Examinations
        existing_exams = await db.execute(select(StudentExamination).where(StudentExamination.student_id == student.id))
        for old_exam in existing_exams.scalars().all():
            await db.delete(old_exam)
        
        for exam in payload.examinations:
            exam_record = StudentExamination(
                student_id=student.id,
                exam_type=exam.exam_type,
                status=exam.status,
                exam_date=exam.exam_date,
                overall_score=exam.overall_score,
                score_sub_reading=exam.score_sub_reading,
                score_sub_writing=exam.score_sub_writing,
                score_sub_listening=exam.score_sub_listening,
                score_sub_speaking=exam.score_sub_speaking,
                score_sub_quant=exam.score_sub_quant,
                score_sub_verbal=exam.score_sub_verbal,
                score_sub_awa=exam.score_sub_awa
            )
            db.add(exam_record)

        # Upsert Preferences
        pref_query = await db.execute(select(StudentPreferences).where(StudentPreferences.student_id == student.id))
        preferences = pref_query.scalars().first()
        if not preferences:
            preferences = StudentPreferences(
                student_id=student.id,
                preferred_course=payload.preferences.preferred_course,
                preferred_specialisation=payload.preferences.preferred_specialisation,
                career_objectives=payload.preferences.career_objectives,
                target_intake_season=payload.preferences.target_intake_season,
                target_intake_year=payload.preferences.target_intake_year,
                preferred_countries=payload.preferences.preferred_countries,
                preferred_cities=payload.preferences.preferred_cities,
                preferred_university_type=payload.preferences.preferred_university_type,
                preferred_course_duration=payload.preferences.preferred_course_duration,
                part_time_work_required=payload.preferences.part_time_work_required,
                post_study_work_priority=payload.preferences.post_study_work_priority
            )
            db.add(preferences)
        else:
            preferences.preferred_course = payload.preferences.preferred_course
            preferences.preferred_specialisation = payload.preferences.preferred_specialisation
            preferences.career_objectives = payload.preferences.career_objectives
            preferences.target_intake_season = payload.preferences.target_intake_season
            preferences.target_intake_year = payload.preferences.target_intake_year
            preferences.preferred_countries = payload.preferences.preferred_countries
            preferences.preferred_cities = payload.preferences.preferred_cities
            preferences.preferred_university_type = payload.preferences.preferred_university_type
            preferences.preferred_course_duration = payload.preferences.preferred_course_duration
            preferences.part_time_work_required = payload.preferences.part_time_work_required
            preferences.post_study_work_priority = payload.preferences.post_study_work_priority

        # Upsert Financials
        fin_query = await db.execute(select(StudentFinancials).where(StudentFinancials.student_id == student.id))
        financials = fin_query.scalars().first()
        if not financials:
            financials = StudentFinancials(
                student_id=student.id,
                total_family_budget_inr=payload.financials.total_family_budget_inr,
                annual_budget_inr=payload.financials.annual_budget_inr,
                loan_required=payload.financials.loan_required,
                loan_amount_needed_inr=payload.financials.loan_amount_needed_inr,
                loan_eligibility_status=payload.financials.loan_eligibility_status,
                financial_sponsor=payload.financials.financial_sponsor,
                sponsorship_capacity_inr=payload.financials.sponsorship_capacity_inr,
                has_property_collateral=payload.financials.has_property_collateral,
                is_orphan_applicant=bool(
                    getattr(payload.financials, "is_orphan_applicant", False)
                    or getattr(payload.financials, "student_co_applicant_status", "") in {"ORPHAN", "NONE_ORPHAN_OR_INDEPENDENT"}
                ),
                student_co_applicant_status=getattr(payload.financials, "student_co_applicant_status", "PARENTS_AVAILABLE") or "PARENTS_AVAILABLE",
                is_currently_salaried=bool(getattr(payload.financials, "is_currently_salaried", False)),
                monthly_salary_inr=float(getattr(payload.financials, "monthly_salary_inr", 0.0) or 0.0),
            )
            db.add(financials)
        else:
            financials.total_family_budget_inr = payload.financials.total_family_budget_inr
            financials.annual_budget_inr = payload.financials.annual_budget_inr
            financials.loan_required = payload.financials.loan_required
            financials.loan_amount_needed_inr = payload.financials.loan_amount_needed_inr
            financials.loan_eligibility_status = payload.financials.loan_eligibility_status
            financials.financial_sponsor = payload.financials.financial_sponsor
            financials.sponsorship_capacity_inr = payload.financials.sponsorship_capacity_inr
            financials.has_property_collateral = payload.financials.has_property_collateral
            co_status = getattr(payload.financials, "student_co_applicant_status", "PARENTS_AVAILABLE") or "PARENTS_AVAILABLE"
            is_orphan = bool(getattr(payload.financials, "is_orphan_applicant", False) or co_status in {"ORPHAN", "NONE_ORPHAN_OR_INDEPENDENT"})
            financials.is_orphan_applicant = is_orphan
            financials.student_co_applicant_status = co_status
            financials.is_currently_salaried = bool(getattr(payload.financials, "is_currently_salaried", False))
            financials.monthly_salary_inr = float(getattr(payload.financials, "monthly_salary_inr", 0.0) or 0.0)

        # Clear unapproved cached recommendations when profile is updated so matches always reflect new choices
        stale_recs = await db.execute(
            select(Recommendation).where(
                Recommendation.student_id == student.id,
                Recommendation.is_counsellor_approved == False,
            )
        )
        for old_rec in stale_recs.scalars().all():
            await db.delete(old_rec)

        await db.flush()
        return student
