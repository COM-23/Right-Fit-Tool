from datetime import date, datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.student import Student
from app.models.recommendation import Recommendation
from app.models.assessment import CounsellorAssessment
from app.models.roadmap import Roadmap, RoadmapTask
from app.models.audit import AuditLog
from app.schemas.roadmap import RoadmapResponse, RoadmapTaskResponse


class RoadmapEngine:
    @staticmethod
    async def generate_student_roadmap(
        student_id: str,
        db: AsyncSession,
        allow_provisional: bool = False
    ) -> RoadmapResponse:
        """
        Generates an intake-aligned 20-stage dynamic roadmap.
        MANDATORY GATE: Requires that the student's assessment has been APPROVED by a counsellor,
        unless allow_provisional is True for preview/draft export.
        """
        # Fetch student and assessment
        from app.models.recommendation import Recommendation
        from app.models.university import Course
        query = await db.execute(
            select(Student)
            .options(
                selectinload(Student.preferences),
                selectinload(Student.examinations),
                selectinload(Student.financials),
                selectinload(Student.assessment),
                selectinload(Student.recommendations).selectinload(Recommendation.course).selectinload(Course.university),
                selectinload(Student.roadmap).selectinload(Roadmap.tasks)
            )
            .where(Student.id == student_id)
        )
        student = query.scalars().first()
        if not student:
            raise ValueError(f"Student {student_id} not found.")

        # Gate Check: Is assessment approved?
        if not allow_provisional:
            if not student.assessment or student.assessment.approval_status != "APPROVED":
                raise PermissionError(
                    "Cannot generate student roadmap: Counsellor review and sign-off is mandatory. "
                    "Current assessment status: "
                    f"{student.assessment.approval_status if student.assessment else 'NOT_GENERATED'}."
                )

        prefs = student.preferences
        target_intake_season = prefs.target_intake_season if prefs else "FALL"
        target_year = prefs.target_intake_year if prefs else 2027

        season_up = (target_intake_season or "FALL").upper().strip()
        # Determine departure date based on intake
        if season_up == "FALL":
            departure_date = date(target_year, 9, 1)  # September 1
        elif season_up in {"SPRING", "WINTER", "JAN", "JANUARY", "FEB", "FEBRUARY"}:
            departure_date = date(target_year, 1, 15) # January 15
        elif season_up == "SUMMER":
            departure_date = date(target_year, 5, 15) # May 15
        else:
            departure_date = date(target_year, 9, 1)

        # Baseline start date is today
        today = date.today()

        # If roadmap already exists, remove prior tasks for re-generation
        existing_rm_q = await db.execute(select(Roadmap).where(Roadmap.student_id == student.id))
        roadmap = existing_rm_q.scalars().first()
        if not roadmap:
            roadmap = Roadmap(
                student_id=student.id,
                target_intake=f"{target_intake_season} {target_year}",
                target_departure_date=departure_date,
                overall_progress_percent=5.0,
                is_active=True
            )
            db.add(roadmap)
            await db.flush()
        else:
            # Delete old tasks
            old_tasks_q = await db.execute(select(RoadmapTask).where(RoadmapTask.roadmap_id == roadmap.id))
            for old_t in old_tasks_q.scalars().all():
                await db.delete(old_t)
            roadmap.target_intake = f"{target_intake_season} {target_year}"
            roadmap.target_departure_date = departure_date
            await db.flush()

        p_status = (getattr(student, "passport_status", None) or "").upper()
        p_val = (getattr(student, "passport_validity", None) or "").upper()
        passport_task_title = "Passport Verification & Blank Pages Check"
        passport_task_desc = "Verify passport has 2+ blank visa pages and required destination validity (e.g. 12m Ireland, 6m+ USA)."
        passport_task_status = "COMPLETED" if (p_status == "VALID" and p_val in {"VALID_5_10Y", "VALID_2_4Y"}) else "IN_PROGRESS"
        if p_status == "NOT_AVAILABLE":
            passport_task_title = "Apply for Fresh 10-Yr Indian Passport (Urgent)"
            passport_task_desc = "Submit PSK application immediately (normal 3–6 weeks or Tatkaal 1–3 days) prior to offer/CAS/I-20."
        elif p_status == "EXPIRED_RENEWING" or p_val in {"UNDER_6M", "VALID_6_12M"}:
            passport_task_title = "Passport Re-Issue / Tatkaal Renewal Before Visa"
            passport_task_desc = "Renew expiring passport via PSK/Tatkaal before visa filing (prevents Ireland 12m failure & Canada permit truncation)."
        elif p_val == "MINOR_5Y_OR_18":
            passport_task_title = "Upgrade Minor Passport to 10-Yr Adult Validity"
            passport_task_desc = "Eligible applicants aged 15–18 should upgrade to a full 10-year passport before multi-year UG departure."

        # Detect if English proficiency is already met and build country-aware visa letter label
        english_met = False
        for ex in (student.examinations or []):
            if (getattr(ex, "status", None) or "").upper() != "COMPLETED" or getattr(ex, "overall_score", None) is None:
                continue
            et = (getattr(ex, "exam_type", None) or "").upper()
            sc = float(ex.overall_score or 0.0)
            if ("IELTS" in et and sc >= 6.0) or ("PTE" in et and sc >= 55.0) or ("TOEFL" in et and sc >= 80.0) or ("DUOLINGO" in et and sc >= 110.0) or ("DET" in et and sc >= 110.0):
                english_met = True
                break

        shortlisted_countries = {
            ((getattr(getattr(getattr(r, "course", None), "university", None), "country", None) or "").strip().lower())
            for r in (student.recommendations or [])
            if getattr(r, "is_shortlisted", False)
        }
        if not shortlisted_countries:
            shortlisted_countries = {
                str(c).strip().lower()
                for c in (getattr(prefs, "preferred_countries", None) or [])
                if c and str(c).upper() not in {"AUTO", "ALL", "GLOBAL"}
            }
        visa_tokens = []
        if "united kingdom" in shortlisted_countries:
            visa_tokens.append("CAS")
        if "australia" in shortlisted_countries:
            visa_tokens.append("CoE")
        if "canada" in shortlisted_countries:
            visa_tokens.append("LOA")
        if "united states" in shortlisted_countries:
            visa_tokens.append("I-20")
        visa_doc_label = " / ".join(visa_tokens) if visa_tokens else "Offer Confirmation / Visa Letter"

        # Generate Tailored 20-Stage Tasks
        tasks_spec = [
            # Stage 1: Profiling & Intake
            {
                "stage": "1. Student Profiling",
                "title": "Initial Profile Assessment & Strategy Call",
                "desc": "Review academic transcripts, test history, budget, and career goals with senior counsellor.",
                "owner": "SHARED",
                "priority": "HIGH",
                "days_from_start": 0,
                "duration_days": 3,
                "docs": ["Academic marksheets (10th, 12th, UG)", "Resume / CV", "ID proof (Passport)"],
                "status": "COMPLETED"
            },
            {
                "stage": "1B. Passport & Travel Readiness",
                "title": passport_task_title,
                "desc": passport_task_desc,
                "owner": "STUDENT",
                "priority": "CRITICAL" if passport_task_status != "COMPLETED" else "MEDIUM",
                "days_from_start": 0,
                "duration_days": 14,
                "docs": ["Valid Indian Passport (Front & Back)", "PSK Application / Tatkaal Receipt (if renewing)"],
                "status": passport_task_status
            },
            # Stage 2: Shortlisting
            {
                "stage": "2. University Shortlisting",
                "title": "Finalize 3-Tier University Shortlist",
                "desc": "Counsellor curates Safe, Moderate, and Ambitious universities matching student profile.",
                "owner": "COUNSELLOR",
                "priority": "CRITICAL",
                "days_from_start": 0,
                "duration_days": 7,
                "docs": ["Learn Overseas University Recommendation Report"],
                "status": "IN_PROGRESS"
            },
            # Stage 3 & 4: Exam Prep & Test
            {
                "stage": "3. Examination Preparation",
                "title": "English Proficiency Requirement Met" if english_met else "Language & Standardized Test Training",
                "desc": "Valid English test score already verified on file; no extra language test preparation required." if english_met else "Complete mock tests and intensive training modules for IELTS / PTE / GRE requirements.",
                "owner": "STUDENT",
                "priority": "MEDIUM" if english_met else "CRITICAL",
                "days_from_start": 10,
                "duration_days": 1 if english_met else 35,
                "docs": ["Verified Official Scorecard / TRF"] if english_met else ["Diagnostic test scorecard", "Study schedule"],
                "status": "COMPLETED" if english_met else "IN_PROGRESS"
            },
            {
                "stage": "4. Examination Completion",
                "title": "Official Score Reporting Ready" if english_met else "Official Test Date & Score Reporting",
                "desc": "Official test score is already on file and ready to attach to university applications." if english_met else ("Obtain valid original passport first (mandatory for IELTS/PTE/TOEFL booking in India), then appear for official exam and dispatch score reports." if passport_task_status != "COMPLETED" else "Appear for official examination and dispatch TRF / score reports to shortlisted universities."),
                "owner": "STUDENT",
                "priority": "MEDIUM" if english_met else "CRITICAL",
                "days_from_start": 12 if english_met else 45,
                "duration_days": 1 if english_met else 5,
                "docs": ["Official IELTS / PTE Test Report Form (TRF)"],
                "status": "COMPLETED" if english_met else "PENDING"
            },
            # Stage 5 & 6: Docs & SOP
            {
                "stage": "5. Document Collection",
                "title": "Academic Transcripts & Letters of Recommendation (LOR)",
                "desc": "Procure sealed official transcripts and 2 academic/professional recommendation letters.",
                "owner": "STUDENT",
                "priority": "HIGH",
                "days_from_start": 30,
                "duration_days": 25,
                "docs": ["Official University Transcripts", "2 Signed LORs on institutional letterhead"],
                "status": "PENDING"
            },
            {
                "stage": "6. SOP Drafting & Review",
                "title": "Statement of Purpose Tailoring",
                "desc": "Draft program-specific SOP; counsellor editorial review for technical depth and motivation.",
                "owner": "SHARED",
                "priority": "CRITICAL",
                "days_from_start": 40,
                "duration_days": 18,
                "docs": ["Draft SOP", "Approved Final SOP Document"],
                "status": "PENDING"
            },
            # Stage 7 & 8: Applications
            {
                "stage": "7. Application Submission",
                "title": "Submit University Applications (Round 1)",
                "desc": "Complete direct portal applications, pay application fees, and upload verified credentials.",
                "owner": "COUNSELLOR",
                "priority": "CRITICAL",
                "days_from_start": 60,
                "duration_days": 10,
                "docs": ["Application submission acknowledgments", "Student Portal Login credentials"],
                "status": "PENDING"
            },
            {
                "stage": "8. Application Tracking",
                "title": "Admissions Portal Monitoring & Follow-up",
                "desc": "Track department review progress, resolve queries, and supply supplementary documents.",
                "owner": "COUNSELLOR",
                "priority": "MEDIUM",
                "days_from_start": 70,
                "duration_days": 40,
                "docs": ["Portal status confirmation logs"],
                "status": "PENDING"
            },
            # Stage 9: Offer Letters
            {
                "stage": "9. Offer Letter Evaluation",
                "title": "Review Conditional / Unconditional Offers",
                "desc": "Audit offer conditions, course prerequisites, and fee payment deadlines across offers.",
                "owner": "SHARED",
                "priority": "CRITICAL",
                "days_from_start": 110,
                "duration_days": 15,
                "docs": ["Official Offer Letters"],
                "status": "PENDING"
            },
            # Stage 10: Scholarships
            {
                "stage": "10. Scholarship Filing",
                "title": "Submit Merit & Departmental Scholarship Applications",
                "desc": "Apply for university international student merit scholarships and fee waivers.",
                "owner": "STUDENT",
                "priority": "MEDIUM",
                "days_from_start": 120,
                "duration_days": 20,
                "docs": ["Scholarship essay / justification statement"],
                "status": "PENDING"
            },
            # Stage 11 & 12: Financing
            {
                "stage": "11. Education Loan Processing",
                "title": "Bank Loan File Processing & Sanction Letter",
                "desc": (
                    "Execute secured loan application with Loan Vidya (4–6 weeks for property title verification, legal check & valuation before sanction)."
                    if getattr(student.financials, "has_property_collateral", False)
                    else "Execute loan application with Loan Vidya (Learn Overseas loan partner); secure formal sanction."
                ),
                "owner": "SHARED",
                "priority": "CRITICAL",
                "days_from_start": 95 if getattr(student.financials, "has_property_collateral", False) else 120,
                "duration_days": 45 if getattr(student.financials, "has_property_collateral", False) else 28,
                "docs": ["Bank Loan Sanction Letter", "Disbursement schedule"],
                "status": "PENDING"
            },
            {
                "stage": "12. Financial Documentation",
                "title": "Bank Statements & Solvency Affidavit",
                "desc": "Prepare 28-day holding bank statements or Blocked Account (Germany) / GIC (Canada).",
                "owner": "STUDENT",
                "priority": "CRITICAL",
                "days_from_start": 150,
                "duration_days": 30,
                "docs": ["Official Bank Solvency Certificate", "28-day continuous holding statement"],
                "status": "PENDING"
            },
            # Stage 13: Deposit & Confirmation Document (Country-aware)
            {
                "stage": f"13. Tuition Fee Deposit & Visa Letter ({visa_doc_label})",
                "title": "Pay University Deposit and Request Offer Confirmation Letter",
                "desc": f"Transfer initial tuition deposit to university and obtain official {visa_doc_label} for visa filing.",
                "owner": "SHARED",
                "priority": "CRITICAL",
                "days_from_start": 175,
                "duration_days": 14,
                "docs": ["Telegraphic Transfer (TT) receipt", f"Official {visa_doc_label}"],
                "status": "PENDING"
            },
            # Stage 14, 15, 16: Visa
            {
                "stage": "14. Visa Documentation Audit",
                "title": "Counsellor Visa File Vetting",
                "desc": "Meticulous verification of visa forms, financial maintenance proof, and TB screening certificate.",
                "owner": "COUNSELLOR",
                "priority": "CRITICAL",
                "days_from_start": 190,
                "duration_days": 7,
                "docs": ["TB Medical Screening certificate", "Financial sponsorship affidavit"],
                "status": "PENDING"
            },
            {
                "stage": "15. Visa Application & Biometrics",
                "title": "Online Visa Filing & Biometrics Appointment",
                "desc": "Submit visa application on official government portal (UKVI / CEAC); attend VFS/VAC biometrics.",
                "owner": "STUDENT",
                "priority": "CRITICAL",
                "days_from_start": 198,
                "duration_days": 5,
                "docs": ["Visa application confirmation", "VFS Appointment Letter"],
                "status": "PENDING"
            },
            {
                "stage": "16. Visa Decision Receipt",
                "title": "Visa Approval & Vignette Collection",
                "desc": "Receive passport with student visa vignette and official decision letter.",
                "owner": "STUDENT",
                "priority": "CRITICAL",
                "days_from_start": 215,
                "duration_days": 15,
                "docs": ["Passport with Visa Vignette", "Official Visa Grant Letter"],
                "status": "PENDING"
            },
            # Stage 17 & 18: Accommodation & Travel
            {
                "stage": "17. Accommodation Booking",
                "title": "Confirm Student Housing Contract",
                "desc": "Book university hall or verified private student accommodation (PBSA) near campus after official visa approval.",
                "owner": "STUDENT",
                "priority": "HIGH",
                "days_from_start": 225,
                "duration_days": 5,
                "docs": ["Accommodation Tenancy Agreement & Deposit receipt"],
                "status": "PENDING"
            },
            {
                "stage": "18. Flight Booking & Forex Card",
                "title": "Book Air Tickets & Multi-Currency Forex Card",
                "desc": "Reserve flights with student baggage allowance; load forex card with initial living expenses.",
                "owner": "STUDENT",
                "priority": "HIGH",
                "days_from_start": 230,
                "duration_days": 7,
                "docs": ["Flight e-ticket", "Forex card confirmation"],
                "status": "PENDING"
            },
            # Stage 19 & 20: Pre-departure & Enrolment
            {
                "stage": "19. Pre-Departure Briefing",
                "title": "Learn Overseas Pre-Departure Orientation",
                "desc": "Attend briefing on port-of-entry customs, airport transit, BRP collection, and UK/EU laws.",
                "owner": "COUNSELLOR",
                "priority": "MEDIUM",
                "days_from_start": 240,
                "duration_days": 2,
                "docs": ["Pre-Departure Checklist Guide"],
                "status": "PENDING"
            },
            {
                "stage": "20. Departure & University Enrolment",
                "title": "Travel to Destination & Campus Enrolment",
                "desc": "Arrive at destination, complete in-person university registration, collect BRP/IRP, and open local bank account.",
                "owner": "STUDENT",
                "priority": "CRITICAL",
                "days_from_start": 250,
                "duration_days": 7,
                "docs": ["University Student ID card", "Local Bank Account Statement"],
                "status": "PENDING"
            }
        ]

        if (getattr(student, "marital_status", None) or "").upper() == "MARRIED":
            tasks_spec.append({
                "stage": "14B. Spouse / Dependent Visa Prep",
                "title": "Marriage Certificate Attestation & Dependent Visa Rules",
                "desc": "IMPORTANT: UK taught Master's/MBA programs ban spouse dependants (since Jan 2024; PhD/Research only). Australia restricts most family dependants on Subclass 500 (Oct 2, 2026 rule). Canadian college graduate certificates do NOT permit spouse dependants (mainly degree Master's & PhD). Verify eligibility before paying deposits.",
                "owner": "SHARED",
                "priority": "HIGH",
                "days_from_start": 165,
                "duration_days": 14,
                "docs": ["Official Marriage Certificate (Apostilled/Translated)", "Spouse Passport & Additional Living Funds Proof"],
                "status": "PENDING"
            })

        # Anchor post-application stages backwards from earliest_course_start so Spring/Winter/Summer applicants never slip past start
        if "australia" in shortlisted_countries and season_up == "FALL":
            earliest_course_start = date(target_year, 7, 26)
            if departure_date >= earliest_course_start:
                departure_date = earliest_course_start - timedelta(days=7)
                roadmap.target_departure_date = departure_date
        else:
            earliest_course_start = date(target_year, 9, 20) if season_up == "FALL" else departure_date

        is_collat = bool(getattr(student.financials, "has_property_collateral", False))
        backwards_lead_map = {
            "9.": 165,
            "10.": 150,
            "11.": 145 if is_collat else 130,
            "12.": 120,
            "13.": 95,
            "14.": 75,
            "14B.": 75,
            "15.": 66,
            "16.": 48,
            "17.": 40,
            "18.": 35,
            "19.": 20,
            "20.": 14,
        }
        latest_allowed_end = earliest_course_start - timedelta(days=5)
        days_until_start = (earliest_course_start - today).days
        is_imminent_intake = days_until_start < 90

        task_responses = []
        seq_cursor = today
        for t in tasks_spec:
            stage_prefix = str(t["stage"]).split(" ", 1)[0]
            if is_imminent_intake:
                # Keep stages strictly monotonic when intake is <90 days away (never push Docs/SOP/Apps after Departure)
                task_start = seq_cursor
                dur_days = max(1, min(int(t["duration_days"] or 7), 10))
                task_due = task_start + timedelta(days=dur_days)
                seq_cursor = task_start + timedelta(days=max(2, dur_days // 2))
            elif stage_prefix in backwards_lead_map:
                raw_start = earliest_course_start - timedelta(days=backwards_lead_map[stage_prefix])
                task_start = max(today, raw_start)
                task_due = min(latest_allowed_end, task_start + timedelta(days=t["duration_days"]))
                if task_due < task_start:
                    task_start = max(today, latest_allowed_end - timedelta(days=3))
                    task_due = max(task_start + timedelta(days=1), latest_allowed_end)
            else:
                task_start = today + timedelta(days=t["days_from_start"])
                task_due = task_start + timedelta(days=t["duration_days"])
            task_status = "IN_PROGRESS" if (t["status"] == "COMPLETED" and task_start > today) else t["status"]
            db_task = RoadmapTask(
                roadmap_id=roadmap.id,
                stage_name=t["stage"],
                task_title=t["title"],
                description=t["desc"],
                owner_type=t["owner"],
                priority=t["priority"],
                start_date=task_start,
                due_date=task_due,
                status=task_status,
                required_documents=t["docs"],
                completed_at=datetime.now(timezone.utc) if task_status == "COMPLETED" else None
            )
            db.add(db_task)
            await db.flush()

            task_responses.append(RoadmapTaskResponse(
                id=db_task.id,
                stage_name=db_task.stage_name,
                task_title=db_task.task_title,
                description=db_task.description,
                owner_type=db_task.owner_type,
                priority=db_task.priority,
                start_date=db_task.start_date,
                due_date=db_task.due_date,
                status=db_task.status,
                required_documents=db_task.required_documents or [],
                supporting_instructions=db_task.supporting_instructions,
                completed_at=db_task.completed_at
            ))

        student.status = "ACTIVE_ROADMAP"
        await db.commit()
        await db.refresh(roadmap)

        return RoadmapResponse(
            id=roadmap.id,
            student_id=student.id,
            target_intake=roadmap.target_intake,
            target_departure_date=roadmap.target_departure_date,
            overall_progress_percent=roadmap.overall_progress_percent,
            is_active=roadmap.is_active,
            tasks=task_responses,
            created_at=roadmap.created_at
        )

    @staticmethod
    async def update_task_status(
        task_id: str,
        new_status: str,
        actor_id: str,
        db: AsyncSession
    ) -> RoadmapTask:
        query = await db.execute(select(RoadmapTask).where(RoadmapTask.id == task_id))
        task = query.scalars().first()
        if not task:
            raise ValueError(f"Roadmap task {task_id} not found.")

        old_status = task.status
        task.status = new_status
        if new_status == "COMPLETED":
            task.completed_at = datetime.now(timezone.utc)

        audit = AuditLog(
            actor_id=actor_id,
            actor_role="STAFF_OR_STUDENT",
            action="TASK_STATUS_UPDATE",
            target_entity="RoadmapTask",
            target_id=task.id,
            details={"old_status": old_status, "new_status": new_status}
        )
        db.add(audit)
        await db.commit()
        await db.refresh(task)
        return task
