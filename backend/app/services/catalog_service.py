from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.university import University, Course
from app.data.university_catalog import SAMPLE_UNIVERSITIES


class CatalogService:
    @staticmethod
    async def seed_university_catalog(db: AsyncSession) -> int:
        """Seeds verified universities and courses if they do not exist."""
        courses_added = 0
        for uni_data in SAMPLE_UNIVERSITIES:
            # Check university
            q = await db.execute(select(University).where(University.name == uni_data["name"]))
            university = q.scalars().first()
            if not university:
                university = University(
                    name=uni_data["name"],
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

            for c_data in uni_data["courses"]:
                cq = await db.execute(
                    select(Course).where(
                        Course.university_id == university.id,
                        Course.course_name == c_data["course_name"]
                    )
                )
                existing_course = cq.scalars().first()
                if not existing_course:
                    course = Course(
                        university_id=university.id,
                        course_name=c_data["course_name"],
                        degree_level=c_data["degree_level"],
                        specialisation=c_data.get("specialisation"),
                        duration_months=c_data["duration_months"],
                        tuition_fee_currency=c_data["tuition_fee_currency"],
                        annual_tuition_fee=c_data["annual_tuition_fee"],
                        annual_tuition_fee_inr=c_data["annual_tuition_fee_inr"],
                        initial_deposit_required=c_data.get("initial_deposit_required", 0.0),
                        min_ug_percentage=c_data["min_ug_percentage"],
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
                        intake_availability=c_data.get("intake_availability", []),
                        source_url=c_data["source_url"],
                        last_verified_at=c_data["last_verified_at"],
                        confidence_level=c_data["confidence_level"]
                    )
                    db.add(course)
                    courses_added += 1

        await db.commit()
        return courses_added
