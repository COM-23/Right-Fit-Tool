import gc
import json
import hmac
import hashlib
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.config import settings
from app.models.university import University, Course
from app.models.student import Student
from app.models.user import User
from app.core.security import get_password_hash
from app.services.webhook_service import WebhookService
from app.services.recommendation_service import RecommendationService
from app.services.ai_counsellor_service import AICounsellorService
from app.services.roadmap_engine import RoadmapEngine


class CatalogService:
    @staticmethod
    async def seed_university_catalog(db: AsyncSession) -> int:
        """Seeds verified universities and courses from CSV datasets if enabled and not yet seeded."""
        try:
            from app.api.v1.endpoints.settings import load_settings
            if load_settings().get("auto_seed_catalog", True) is False:
                return 0
        except Exception:
            pass

        existing_count = (await db.execute(select(func.count(University.id)))).scalar() or 0
        if existing_count >= 500:
            return 0

        from app.data.university_catalog import SAMPLE_UNIVERSITIES
        import gzip
        from pathlib import Path
        courses_added = 0
        now = datetime.now(timezone.utc)

        # Pre-load existing universities and courses for high-performance bulk check
        uni_res = await db.execute(select(University))
        existing_unis = {u.name: u for u in uni_res.scalars().all()}

        course_res = await db.execute(select(Course))
        existing_courses = {(c.university_id, c.course_name.lower()) for c in course_res.scalars().all()}

        # Seed authentic universities and courses across all countries from verified seed bundle + CSV catalog
        universities_to_seed = list(SAMPLE_UNIVERSITIES)
        gz_seed = Path(__file__).resolve().parent.parent / "data" / "verified_seed_catalog.json.gz"
        if gz_seed.exists():
            try:
                with gzip.open(gz_seed, "rt", encoding="utf-8") as gf:
                    universities_to_seed.extend(json.load(gf))
            except Exception as gz_err:
                print(f"[SEED_CATALOG] Warning reading verified_seed_catalog.json.gz: {gz_err}")

        for idx, uni_data in enumerate(universities_to_seed, start=1):
            uni_name = uni_data["name"]
            university = existing_unis.get(uni_name)
            if not university:
                university = University(
                    name=uni_name,
                    country=uni_data["country"],
                    city=uni_data["city"],
                    qs_ranking=uni_data.get("qs_ranking"),
                    official_website=uni_data["official_website"],
                    public_or_private=uni_data.get("public_or_private", "PUBLIC"),
                    accreditations=uni_data.get("accreditations", []),
                    campus_setting=uni_data.get("campus_setting", "URBAN")
                )
                db.add(university)
                await db.flush()
                existing_unis[uni_name] = university

            for c_data in uni_data["courses"]:
                key = (university.id, c_data["course_name"].lower())
                if key not in existing_courses:
                    raw_dt = c_data.get("last_verified_at")
                    if isinstance(raw_dt, str):
                        try:
                            verified_dt = datetime.fromisoformat(raw_dt)
                        except Exception:
                            verified_dt = now
                    elif isinstance(raw_dt, datetime):
                        verified_dt = raw_dt
                    else:
                        verified_dt = now

                    course = Course(
                        university_id=university.id,
                        course_name=c_data["course_name"],
                        degree_level=c_data.get("degree_level", "POSTGRADUATE"),
                        specialisation=c_data.get("specialisation"),
                        duration_months=c_data.get("duration_months", 12),
                        tuition_fee_currency=c_data.get("tuition_fee_currency", "GBP"),
                        annual_tuition_fee=c_data.get("annual_tuition_fee", 0.0),
                        annual_tuition_fee_inr=c_data.get("annual_tuition_fee_inr", 0.0),
                        initial_deposit_required=c_data.get("initial_deposit_required", 0.0),
                        min_ug_percentage=c_data.get("min_ug_percentage", 60.0),
                        min_ielts_overall=c_data.get("min_ielts_overall"),
                        min_ielts_subscore=c_data.get("min_ielts_subscore"),
                        min_toefl_overall=c_data.get("min_toefl_overall"),
                        min_pte_overall=c_data.get("min_pte_overall"),
                        gre_required=c_data.get("gre_required", False),
                        min_gre_quant=c_data.get("min_gre_quant"),
                        gmat_required=c_data.get("gmat_required", False),
                        max_backlogs_allowed=c_data.get("max_backlogs_allowed", 10),
                        max_academic_gap_years=c_data.get("max_academic_gap_years", 5.0),
                        work_experience_min_months=c_data.get("work_experience_min_months", 0),
                        application_deadline_fall=c_data.get("application_deadline_fall"),
                        application_deadline_spring=c_data.get("application_deadline_spring"),
                        intake_availability=c_data.get("intake_availability", ["FALL"]),
                        source_url=c_data.get("source_url", university.official_website),
                        last_verified_at=verified_dt,
                        confidence_level=c_data.get("confidence_level", "VERIFIED_OFFICIAL")
                    )
                    db.add(course)
                    existing_courses.add(key)
                    courses_added += 1

            if idx % 200 == 0:
                await db.commit()
                db.expunge_all()

        await db.commit()
        db.expunge_all()
        gc.collect()
        return courses_added

    @staticmethod
    async def auto_bootstrap_initial_data(db: AsyncSession):
        """Automatically provisions verified catalog, default staff, and sample students."""
        # 1. Seed Catalog
        await CatalogService.seed_university_catalog(db)

        # 2. Seed Default Counsellor
        uq = await db.execute(select(User).where(User.email == "counsellor@learnoverseas.com"))
        counsellor = uq.scalars().first()
        if not counsellor:
            counsellor = User(
                email="counsellor@learnoverseas.com",
                hashed_password=get_password_hash("LearnOverseas2026!"),
                full_name="Priya Sharma",
                role="COUNSELLOR"
            )
            db.add(counsellor)
            await db.commit()
            await db.refresh(counsellor)

        # 3. Seed Live Student Profiles if missing
        if True:
            sample_profiles = [
                {
                    "crm_lead_id": "LEAD-2027-DISHIK-01",
                    "student": {
                        "first_name": "Dishik",
                        "last_name": "Kumar",
                        "email": "dishik.kumar@learnoverseas.demo",
                        "phone": "+919876543210",
                        "nationality": "Indian",
                        "current_city": "Mumbai"
                    },
                    "academics": {
                        "highest_qualification": "B.Tech Computer Science & Engineering",
                        "completion_year": 2025,
                        "stream_specialisation": "Artificial Intelligence & Data Science",
                        "undergraduate_percentage": 78.5,
                        "active_backlogs": 0,
                        "total_backlogs_history": 0,
                        "academic_gap_years": 0.0,
                        "work_experience_months": 18
                    },
                    "examinations": [
                        {
                            "exam_type": "IELTS",
                            "status": "COMPLETED",
                            "overall_score": 7.0,
                            "score_sub_reading": 7.0,
                            "score_sub_writing": 6.5,
                            "score_sub_listening": 7.5,
                            "score_sub_speaking": 7.0
                        }
                    ],
                    "preferences": {
                        "preferred_course": "MSc Data Science & Artificial Intelligence",
                        "target_intake_season": "FALL",
                        "target_intake_year": 2027,
                        "preferred_countries": ["United Kingdom", "Germany", "Ireland"]
                    },
                    "financials": {
                        "total_family_budget_inr": 4500000.0,
                        "annual_budget_inr": 3200000.0,
                        "loan_required": True,
                        "loan_eligibility_status": "PRE_APPROVED",
                        "has_property_collateral": True
                    }
                },
                {
                    "crm_lead_id": "LEAD-2027-AARAV-02",
                    "student": {
                        "first_name": "Aarav",
                        "last_name": "Mehta",
                        "email": "aarav.mehta@example.com",
                        "phone": "+919876500012",
                        "nationality": "Indian",
                        "current_city": "Pune"
                    },
                    "academics": {
                        "highest_qualification": "B.E. Mechanical Engineering",
                        "completion_year": 2024,
                        "stream_specialisation": "Automotive Engineering",
                        "undergraduate_percentage": 72.0,
                        "active_backlogs": 0,
                        "total_backlogs_history": 1,
                        "academic_gap_years": 0.5,
                        "work_experience_months": 24
                    },
                    "examinations": [
                        {
                            "exam_type": "IELTS",
                            "status": "COMPLETED",
                            "overall_score": 6.5,
                            "score_sub_reading": 6.5,
                            "score_sub_writing": 6.0,
                            "score_sub_listening": 7.0,
                            "score_sub_speaking": 6.5
                        },
                        {
                            "exam_type": "GRE",
                            "status": "COMPLETED",
                            "score_sub_quant": 163
                        }
                    ],
                    "preferences": {
                        "preferred_course": "MSc Automotive & Mechanical Systems",
                        "target_intake_season": "FALL",
                        "target_intake_year": 2027,
                        "preferred_countries": ["Germany", "United Kingdom"]
                    },
                    "financials": {
                        "total_family_budget_inr": 3000000.0,
                        "annual_budget_inr": 2000000.0,
                        "loan_required": True,
                        "loan_eligibility_status": "PRE_APPROVED",
                        "has_property_collateral": True
                    }
                },
                {
                    "crm_lead_id": "LEAD-2027-ANANYA-03",
                    "student": {
                        "first_name": "Ananya",
                        "last_name": "Sen",
                        "email": "ananya.sen@example.com",
                        "phone": "+919876599887",
                        "nationality": "Indian",
                        "current_city": "Delhi"
                    },
                    "academics": {
                        "highest_qualification": "B.Tech Computer Science & Mathematics",
                        "completion_year": 2025,
                        "stream_specialisation": "Machine Learning & Algorithms",
                        "undergraduate_percentage": 91.2,
                        "active_backlogs": 0,
                        "total_backlogs_history": 0,
                        "academic_gap_years": 0.0,
                        "work_experience_months": 12
                    },
                    "examinations": [
                        {
                            "exam_type": "IELTS",
                            "status": "COMPLETED",
                            "overall_score": 8.0,
                            "score_sub_reading": 8.5,
                            "score_sub_writing": 7.5,
                            "score_sub_listening": 8.5,
                            "score_sub_speaking": 8.0
                        },
                        {
                            "exam_type": "GRE",
                            "status": "COMPLETED",
                            "score_sub_quant": 169
                        }
                    ],
                    "preferences": {
                        "preferred_course": "MSc Computing & Machine Learning",
                        "target_intake_season": "FALL",
                        "target_intake_year": 2027,
                        "preferred_countries": ["United Kingdom", "United States", "Ireland"]
                    },
                    "financials": {
                        "total_family_budget_inr": 6500000.0,
                        "annual_budget_inr": 4500000.0,
                        "loan_required": False,
                        "loan_eligibility_status": "ELIGIBLE",
                        "has_property_collateral": True
                    }
                },
                {
                    "crm_lead_id": "LEAD-2027-ROHAN-04",
                    "student": {
                        "first_name": "Rohan",
                        "last_name": "Verma",
                        "email": "rohan.verma@example.com",
                        "phone": "+919876511223",
                        "nationality": "Indian",
                        "current_city": "Hyderabad"
                    },
                    "academics": {
                        "highest_qualification": "B.Tech Information Technology",
                        "completion_year": 2024,
                        "stream_specialisation": "Software Systems",
                        "undergraduate_percentage": 59.5,
                        "active_backlogs": 0,
                        "total_backlogs_history": 2,
                        "academic_gap_years": 1.0,
                        "work_experience_months": 18
                    },
                    "examinations": [
                        {
                            "exam_type": "IELTS",
                            "status": "COMPLETED",
                            "overall_score": 6.0,
                            "score_sub_reading": 6.0,
                            "score_sub_writing": 5.5,
                            "score_sub_listening": 6.5,
                            "score_sub_speaking": 6.0
                        }
                    ],
                    "preferences": {
                        "preferred_course": "MSc Applied Computer Science",
                        "target_intake_season": "FALL",
                        "target_intake_year": 2027,
                        "preferred_countries": ["Germany", "Ireland", "United Kingdom"]
                    },
                    "financials": {
                        "total_family_budget_inr": 2200000.0,
                        "annual_budget_inr": 1500000.0,
                        "loan_required": True,
                        "loan_eligibility_status": "ELIGIBLE",
                        "has_property_collateral": False
                    }
                }
            ]

            for prof in sample_profiles:
                existing_lead = await db.execute(select(Student).where(Student.crm_lead_id == prof["crm_lead_id"]))
                if existing_lead.scalars().first():
                    continue
                raw_bytes = json.dumps(prof).encode("utf-8")
                secret = settings.SUPERLEAP_WEBHOOK_SECRET.encode("utf-8")
                sig = hmac.new(secret, raw_bytes, hashlib.sha256).hexdigest()
                wh_res = await WebhookService.process_superleap_payload(
                    raw_body=raw_bytes,
                    signature=f"sha256={sig}",
                    headers={},
                    db=db,
                    bypass_signature_for_test=True
                )
                student_id = wh_res.student_id

                # Generate recommendations & assessment
                await RecommendationService.generate_recommendations_for_student(student_id, db)
                await AICounsellorService.generate_counsellor_assessment(student_id, db)
                # Formally approve Dishik profile and generate roadmap
                if "DISHIK" in prof["crm_lead_id"]:
                    sq_rec = await db.execute(select(Student).where(Student.id == student_id))
                    st_obj = sq_rec.scalars().first()
                    await AICounsellorService.sign_off_assessment(
                        student_id=student_id,
                        action="APPROVE",
                        counsellor_notes="Exemplary candidate with verified AI portfolio. Approved for Fall 2027 shortlisting.",
                        confirmed_recommendation_ids=[],
                        counsellor_id=counsellor.id,
                        db=db
                    )
                    await RoadmapEngine.generate_student_roadmap(student_id, db)
