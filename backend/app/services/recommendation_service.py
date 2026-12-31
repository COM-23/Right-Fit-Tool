import re
from types import SimpleNamespace
from datetime import date, datetime, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import selectinload

from app.models.student import Student
from app.models.university import Course, University
from app.models.recommendation import Recommendation, ProfileImprovement
from app.models.audit import AuditLog
from app.schemas.student import StudentProfilePatch, normalize_exam_type
from app.services.eligibility_engine import EligibilityEngine
from app.services.application_fee_service import ApplicationFeeService
from app.services.domain_taxonomy import DomainTaxonomy


class RecommendationService:
    CORE_DESTINATIONS = [
        "United Kingdom", "Germany", "Ireland",
        "United States", "Canada", "Australia", "United Arab Emirates"
    ]

    ANCHOR_INSTITUTIONS = {
        "Northumbria University", "University of Leeds", "Imperial College London",
        "University of Oxford", "University of Cambridge", "University of Manchester",
        "Technical University of Munich", "Ludwig-Maximilians-Universität München",
        "Trinity College Dublin", "National College of Ireland", "University College Dublin",
        "University of Windsor", "University of Toronto", "McGill University",
        "Deakin University", "University of Melbourne", "University of Sydney",
        "Massachusetts Institute of Technology (MIT)", "Harvard University", "Northeastern University",
        "Global Banking School Dubai"
    }

    @staticmethod
    def _effective_gap_years(academics: Any) -> float:
        """Returns the larger of declared academic_gap_years and inferred unaccounted gap since completion_year."""
        if not academics:
            return 0.0
        from app.services.eligibility_engine import EligibilityEngine
        declared = float(getattr(academics, "academic_gap_years", 0.0) or 0.0)
        if EligibilityEngine.resolve_academic_status(academics) == "PURSUING":
            return declared
        comp_year = getattr(academics, "completion_year", None)
        work_exp = float(getattr(academics, "work_experience_months", 0) or 0)
        cur_year = date.today().year
        inferred = 0.0
        if comp_year and 1990 <= int(comp_year) < cur_year:
            net_unaccounted = (cur_year - int(comp_year)) - (work_exp / 12.0)
            if net_unaccounted >= 2.0:
                inferred = round(net_unaccounted, 1)
        return max(declared, inferred)

    @classmethod
    def _calculate_semantic_rank(
        cls,
        student: Student,
        course: Course,
        university: University,
        evaluation: Dict[str, Any],
        pref_countries: List[str],
        pref_course: str,
        student_domain_tokens: set
    ) -> float:
        """
        Computes genuine multi-factor Right-Fit alignment score (0 - 100) synthesizing
        career/program match, academic fit, affordability relative to declared budget + loan,
        country priority, and institutional tier.
        """
        c_name = course.course_name.lower()
        c_spec = (course.specialisation or "").lower()
        course_tokens = set(re.findall(r'[a-z]{3,}', f"{c_name} {c_spec}"))

        # 1. Semantic Domain Alignment (0 - 34 pts)
        semantic_score = 10.0
        pref_clean = re.sub(
            r'^(msc|ms|master of science in|master of|mba in|bachelor of science in|bachelor of business administration|bachelor of arts in|bachelor of commerce in|bachelor of|btech in|beng in|meng in)\s+',
            '',
            pref_course.lower()
        ).strip()
        career_low = (student.preferences.career_objectives or "").lower() if student.preferences else ""
        intent_text = f"{pref_course.lower()} {career_low}"

        is_actuarial_target = "actuarial" in intent_text
        is_phd_target = any(k in intent_text for k in ["phd", "ph.d", "doctor of philosophy", "doctorate", "dphil"])
        is_mcom_target = (not is_phd_target) and any(k in intent_text for k in ["mcom", "m.com", "master of commerce", "bcom", "b.com", "bachelor of commerce", "commerce", "actuarial", "accounting", "accountancy"]) and not ("mba" in pref_course.lower())
        is_mba_target = (not is_mcom_target) and (not is_phd_target) and (any(k in pref_course.lower() for k in ["mba", "master of business administration", "engineering management", "mim", "master in management"]) or ("mba" in career_low and not is_mcom_target and "bba" not in pref_course.lower() and "bachelor" not in pref_course.lower()))
        is_cs_target = (not is_phd_target) and any(k in intent_text for k in ["computer science", "computer engineering", "software engineering", "artificial intelligence", "data science", "cybersecurity", "mca", "bca"])
        is_auto_pref = any(k in pref_course.lower() for k in ["automot", "vehicle", "motorsport"])
        is_auto_course = any(k in c_name for k in ["automot", "vehicle", "motorsport"])
        is_bba_pref = any(k in pref_course.lower() for k in ["bba", "business administration", "business management"])
        is_bba_course = any(k in c_name for k in ["bba", "business administration", "business management", "bachelor of business", "international business"])

        if is_phd_target:
            if any(k in c_name for k in ["phd", "ph.d", "doctor of", "dphil", "doctorate"]):
                semantic_score += 20.0
            topic_tokens = {w for w in student_domain_tokens if w not in {"phd", "doctor", "philosophy", "doctorate", "dphil", "research"}}
            topic_hits = sum(1 for tok in topic_tokens if tok in course_tokens)
            semantic_score += min(16.0, topic_hits * 7.0)
        elif is_mcom_target:
            if is_actuarial_target and "actuarial" in c_name:
                semantic_score += 26.0
            elif any(k in c_name for k in ["master of commerce", "mcom", "m.com", "bachelor of commerce", "bcom", "b.com"]):
                semantic_score += 26.0
                if "translation" not in c_name and "engineering science" not in c_name and "information technology" not in c_name:
                    semantic_score += 2.0
            elif any(k in c_name for k in ["accounting", "accountancy", "commerce"]):
                semantic_score += 22.0
            elif any(k in c_name for k in ["finance", "financial", "risk", "audit", "taxation", "economics", "banking"]):
                semantic_score += 17.0
            elif "actuarial" in c_name:
                semantic_score += 10.0
            elif any(k in c_name for k in ["management", "business", "mba", "mim"]):
                semantic_score += 9.0
            if any(k in c_name for k in ["computer science", "artificial intelligence", "clinical", "digital health", "data analytics", "information science"]):
                semantic_score -= 10.0
        elif is_mba_target:
            wants_exec = any(k in intent_text for k in ["executive", "emba"])
            wants_mem = any(k in intent_text for k in ["engineering management", "technology management", "mem"])
            if pref_clean and pref_clean != "auto" and pref_clean in c_name:
                semantic_score += 32.0
            elif pref_clean and pref_clean != "auto" and c_name in pref_clean:
                semantic_score += 24.0
            elif "mba" in c_name or "master of business administration" in c_name:
                semantic_score += (16.0 if ("executive" in c_name and not wants_exec) else 22.0)
            elif any(k in c_name for k in ["master in management", "mim"]) or (wants_mem and "engineering management" in c_name):
                semantic_score += 18.0
            elif "engineering management" in c_name:
                semantic_score += 9.0
            elif any(k in c_name for k in ["management", "business", "international business", "global business"]):
                semantic_score += 12.0
            elif any(k in c_name for k in ["finance", "analytics", "information systems"]):
                semantic_score += 8.0
            # Boost specific MBA specialization match (e.g. MBA - Tourism, MBA - Accounting, MBA - Finance)
            spec_hits = sum(1 for tok in (student_domain_tokens - {"mba", "master", "business", "administration"}) if tok in course_tokens)
            semantic_score += min(10.0, spec_hits * 5.0)
            if any(k in c_name for k in ["graduate certificate", "diploma", "certificate"]):
                semantic_score -= 8.0
        elif is_cs_target:
            wants_ai = any(k in intent_text for k in ["artificial intelligence", "machine learning", "deep learning"])
            wants_ds = any(k in intent_text for k in ["data science", "data analytics", "big data"])
            wants_cyber = any(k in intent_text for k in ["cyber", "infosec", "security"])
            wants_se = any(k in intent_text for k in ["software engineering", "software development"])
            wants_cs = any(k in intent_text for k in ["computer science", "computer engineering", "computing", "mca", "bca"])

            if wants_ai and any(k in c_name for k in ["artificial intelligence", "machine learning", "ai)"]):
                semantic_score += 28.0
            elif wants_ds and any(k in c_name for k in ["data science", "data analytics"]):
                semantic_score += 28.0
            elif wants_cyber and any(k in c_name for k in ["cyber", "security"]):
                semantic_score += 28.0
            elif wants_se and any(k in c_name for k in ["software engineering", "software development"]):
                semantic_score += 28.0
            elif wants_cs and any(k in c_name for k in ["computer science", "computer engineering", "computing"]):
                semantic_score += 27.0
            elif any(k in c_name for k in ["computer science", "computer engineering", "computing", "artificial intelligence", "data science"]):
                semantic_score += 21.0
            elif "cyber" in c_name:
                semantic_score += (21.0 if wants_cyber else 15.0)
            elif any(k in c_name for k in ["software engineering", "software development", "machine learning", "informatics", "information technology"]):
                semantic_score += 17.0
            elif any(k in c_name for k in ["data analytics", "information systems", "cloud"]):
                semantic_score += 13.0
            if any(k in c_name for k in ["electrical engineering", "electronic engineering", "mechanical", "aerospace", "chemical"]):
                semantic_score -= 12.0
        elif is_auto_pref and is_auto_course:
            semantic_score += 20.0
        elif is_bba_pref and is_bba_course:
            semantic_score += 20.0
        elif pref_clean and pref_clean != "auto" and (pref_clean in c_name or c_name in pref_clean):
            semantic_score += 20.0
        elif is_auto_pref and any(k in c_name for k in ["mechanical", "manufacturing", "powertrain"]):
            semantic_score += 15.0
        elif student_domain_tokens:
            generic_words = {"engineering", "science", "studies", "technology", "applied", "advanced", "international", "systems", "management", "master", "bachelor"}
            specific_tokens = student_domain_tokens - generic_words
            specific_course_tokens = course_tokens - generic_words
            overlap = specific_tokens.intersection(specific_course_tokens)
            if overlap:
                semantic_score += min(18.0, len(overlap) * 8.0)
            elif student_domain_tokens.intersection(course_tokens):
                semantic_score += 6.0

        # 2. Financial Affordability Bonus/Penalty (-8 to +15 pts)
        fin = student.financials
        budget = float(fin.total_family_budget_inr or 2500000.0) if fin else 2500000.0
        has_loan = bool(fin.loan_required) if fin else False
        has_collat = bool(fin.has_property_collateral) if fin else False
        from app.services.dynamic_rules import compute_loan_cap_inr
        effective_budget = budget + compute_loan_cap_inr(has_collat, has_loan)
        est_total_cost = float(course.annual_tuition_fee_inr or 0.0) + float(evaluation.get("estimated_living_cost_inr") or 1200000.0)
        dur_years = max(1.0, float(getattr(course, "duration_months", None) or 12) / 12.0)
        full_program_cost = est_total_cost * dur_years
        if full_program_cost <= budget:
            affordability_score = 15.0
        elif est_total_cost <= budget:
            affordability_score = 12.0
        elif full_program_cost <= effective_budget:
            affordability_score = 10.0
        elif est_total_cost <= effective_budget:
            affordability_score = 5.0
        else:
            affordability_score = 2.0

        # 3. Destination Country Priority (0 - 12 pts)
        u_country = university.country.lower().strip()
        if pref_countries:
            country_score = 12.0 if u_country in pref_countries else 5.0
        else:
            country_score = 10.0

        # 4. Institutional Quality / QS Prestige (0 - 10 pts)
        qs = university.qs_ranking or 800
        if qs <= 50:
            prestige_score = 10.0
        elif qs <= 150:
            prestige_score = 8.5
        elif qs <= 300:
            prestige_score = 7.0
        elif qs <= 600:
            prestige_score = 5.5
        else:
            prestige_score = 4.0

        # 5. Admissions Probability & Viability (0 - 31 pts)
        match_score = float(evaluation.get("matching_score", 70.0))
        cat = evaluation.get("category", "MODERATE")
        cat_mult = (
            1.0 if cat == "SAFE"
            else 0.94 if cat == "MODERATE"
            else 0.86 if cat in {"REACH", "COMPETITIVE"}
            else 0.80 if cat == "AMBITIOUS"
            else 0.72 if cat == "POTENTIALLY_ELIGIBLE"
            else 0.2
        )
        fiduciary_score = (match_score / 100.0) * 31.0 * cat_mult

        composite = semantic_score + affordability_score + country_score + prestige_score + fiduciary_score
        return round(min(98.5, max(10.0, composite)), 1)

    @staticmethod
    def _clone_student_with_patch(student: Student, patch: Optional[StudentProfilePatch] = None) -> Any:
        """Creates detached in-memory copy of student & relations with What-If overrides applied."""
        acad = student.academics
        prefs = student.preferences
        fin = student.financials
        exams = list(student.examinations or [])

        sim_acad = SimpleNamespace(
            highest_qualification=getattr(acad, "highest_qualification", "") or "",
            completion_year=getattr(acad, "completion_year", 2025) or 2025,
            stream_specialisation=getattr(acad, "stream_specialisation", "") or "",
            tenth_percentage=getattr(acad, "tenth_percentage", None),
            twelfth_percentage=getattr(acad, "twelfth_percentage", None),
            undergraduate_gpa=getattr(acad, "undergraduate_gpa", None),
            undergraduate_scale=getattr(acad, "undergraduate_scale", 10.0),
            undergraduate_percentage=getattr(acad, "undergraduate_percentage", None),
            postgraduate_gpa=getattr(acad, "postgraduate_gpa", None),
            postgraduate_percentage=getattr(acad, "postgraduate_percentage", None),
            active_backlogs=getattr(acad, "active_backlogs", 0) or 0,
            total_backlogs_history=getattr(acad, "total_backlogs_history", 0) or 0,
            core_cs_backlogs=getattr(acad, "core_cs_backlogs", 0) or 0,
            last_2yr_pct=getattr(acad, "last_2yr_pct", None),
            academic_status=getattr(acad, "academic_status", None),
            academic_gap_years=getattr(acad, "academic_gap_years", 0.0) or 0.0,
            gap_explanation=getattr(acad, "gap_explanation", None),
            work_experience_months=getattr(acad, "work_experience_months", 0) or 0,
            work_experience_details=getattr(acad, "work_experience_details", None),
        )
        sim_prefs = SimpleNamespace(
            preferred_course=getattr(prefs, "preferred_course", "") or "",
            preferred_specialisation=getattr(prefs, "preferred_specialisation", None),
            career_objectives=getattr(prefs, "career_objectives", None),
            target_intake_season=getattr(prefs, "target_intake_season", "FALL") or "FALL",
            target_intake_year=getattr(prefs, "target_intake_year", 2026) or 2026,
            preferred_countries=list(getattr(prefs, "preferred_countries", []) or []),
            preferred_cities=list(getattr(prefs, "preferred_cities", []) or []),
            preferred_university_type=getattr(prefs, "preferred_university_type", "ANY") or "ANY",
            preferred_course_duration=getattr(prefs, "preferred_course_duration", "ANY") or "ANY",
            part_time_work_required=getattr(prefs, "part_time_work_required", True),
            post_study_work_priority=getattr(prefs, "post_study_work_priority", "HIGH") or "HIGH",
        )
        sim_fin = SimpleNamespace(
            total_family_budget_inr=float(getattr(fin, "total_family_budget_inr", 2500000.0) or 2500000.0),
            annual_budget_inr=float(getattr(fin, "annual_budget_inr", 1250000.0) or 1250000.0),
            loan_required=bool(getattr(fin, "loan_required", False)),
            loan_amount_needed_inr=float(getattr(fin, "loan_amount_needed_inr", 0.0) or 0.0),
            loan_eligibility_status=getattr(fin, "loan_eligibility_status", "UNKNOWN") or "UNKNOWN",
            financial_sponsor=getattr(fin, "financial_sponsor", "PARENTS") or "PARENTS",
            sponsorship_capacity_inr=float(getattr(fin, "sponsorship_capacity_inr", 0.0) or 0.0),
            has_property_collateral=bool(getattr(fin, "has_property_collateral", False)),
        )
        sim_exams = [
            SimpleNamespace(
                exam_type=e.exam_type,
                status=e.status,
                exam_date=e.exam_date,
                overall_score=e.overall_score,
                score_sub_reading=e.score_sub_reading,
                score_sub_writing=e.score_sub_writing,
                score_sub_listening=e.score_sub_listening,
                score_sub_speaking=e.score_sub_speaking,
                score_sub_quant=e.score_sub_quant,
                score_sub_verbal=e.score_sub_verbal,
                score_sub_awa=e.score_sub_awa,
            )
            for e in exams
        ]
        sim_student = SimpleNamespace(
            id=student.id,
            crm_lead_id=student.crm_lead_id,
            first_name=student.first_name,
            last_name=student.last_name,
            passport_status=getattr(student, "passport_status", "UNKNOWN"),
            passport_validity=getattr(student, "passport_validity", None),
            academics=sim_acad,
            preferences=sim_prefs,
            financials=sim_fin,
            examinations=sim_exams,
        )

        if not patch:
            return sim_student

        if patch.passport_status is not None:
            sim_student.passport_status = patch.passport_status
        if patch.passport_validity is not None:
            sim_student.passport_validity = patch.passport_validity
        if patch.tenth_percentage is not None:
            sim_acad.tenth_percentage = patch.tenth_percentage
        if patch.twelfth_percentage is not None:
            sim_acad.twelfth_percentage = patch.twelfth_percentage
        if patch.undergraduate_percentage is not None:
            sim_acad.undergraduate_percentage = patch.undergraduate_percentage
        if patch.active_backlogs is not None:
            sim_acad.active_backlogs = patch.active_backlogs
            if sim_acad.total_backlogs_history < patch.active_backlogs:
                sim_acad.total_backlogs_history = patch.active_backlogs
        if patch.total_backlogs_history is not None:
            sim_acad.total_backlogs_history = max(patch.total_backlogs_history, sim_acad.active_backlogs or 0)
        if patch.academic_gap_years is not None:
            sim_acad.academic_gap_years = patch.academic_gap_years
            if patch.academic_gap_years > 0 and not sim_acad.gap_explanation:
                sim_acad.gap_explanation = "Simulated timeline review"
        if patch.work_experience_months is not None:
            sim_acad.work_experience_months = patch.work_experience_months
        if patch.total_family_budget_inr is not None:
            sim_fin.total_family_budget_inr = patch.total_family_budget_inr
            sim_fin.annual_budget_inr = round(patch.total_family_budget_inr / 2.0, 2)
        if patch.loan_required is not None:
            sim_fin.loan_required = patch.loan_required
        if patch.loan_amount_needed_inr is not None:
            sim_fin.loan_amount_needed_inr = patch.loan_amount_needed_inr
        if patch.has_property_collateral is not None:
            sim_fin.has_property_collateral = patch.has_property_collateral
        if patch.preferred_countries is not None:
            sim_prefs.preferred_countries = patch.preferred_countries
        if patch.preferred_course is not None:
            sim_prefs.preferred_course = patch.preferred_course

        def _upsert_sim_exam(raw_type: Optional[str], score_val: Optional[float], category_set: set):
            if score_val is None and not raw_type:
                return
            ex_type = normalize_exam_type(raw_type or next(iter(category_set)))
            target = next((x for x in sim_exams if normalize_exam_type(x.exam_type) == ex_type), None)
            if target is None:
                target = next((x for x in sim_exams if normalize_exam_type(x.exam_type) in category_set), None)
            if target is None:
                target = SimpleNamespace(
                    exam_type=ex_type, status="COMPLETED", exam_date=None,
                    overall_score=score_val, score_sub_reading=None, score_sub_writing=None,
                    score_sub_listening=None, score_sub_speaking=None,
                    score_sub_quant=None, score_sub_verbal=None, score_sub_awa=None,
                )
                sim_exams.append(target)
            else:
                target.exam_type = ex_type
                if score_val is not None:
                    target.overall_score = score_val
                    target.status = "COMPLETED" if score_val > 0 else "NOT_ATTEMPTED"
            if ex_type == "GRE" and score_val is not None and score_val > 0:
                if 130 <= score_val <= 180:
                    q_est = min(170, int(round(score_val)))
                    target.score_sub_quant = q_est
                    target.overall_score = max(float(getattr(target, "overall_score", 0) or 0), float(145 + q_est))
                elif score_val >= 260:
                    q_est = min(170, max(130, int(round(score_val * 0.51))))
                    target.score_sub_quant = q_est
                    target.score_sub_verbal = max(130, int(round(score_val - q_est)))

            if ex_type == "IELTS" and score_val is not None and score_val > 0:
                min_s = max(5.0, round(score_val - 0.5, 1))
                target.score_sub_reading = target.score_sub_reading or min_s
                target.score_sub_writing = target.score_sub_writing or min_s
                target.score_sub_listening = target.score_sub_listening or score_val
                target.score_sub_speaking = target.score_sub_speaking or score_val
        if patch.english_score is not None or patch.english_exam_type is not None:
            _upsert_sim_exam(patch.english_exam_type or "IELTS", patch.english_score, {"IELTS", "TOEFL", "PTE", "DUOLINGO"})
        if patch.aptitude_score is not None:
            _upsert_sim_exam(patch.aptitude_exam_type or "GRE", patch.aptitude_score, {"GRE", "GMAT", "SAT", "ACT"})

        return sim_student

    @staticmethod
    async def _compute_ranked_candidates(
        student: Any,
        db: AsyncSession,
        rejected_audit_log: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """Shared deterministic matching + country-balanced 4-tier Top-K selection across SQLite catalog."""

        def _log_reject(uni_obj: Any, course_obj: Any, reason: str) -> None:
            if rejected_audit_log is not None and len(rejected_audit_log) < 500:
                rejected_audit_log.append({
                    "university": getattr(uni_obj, "name", "") if uni_obj else "",
                    "country": getattr(uni_obj, "country", "") if uni_obj else "",
                    "qs_ranking": getattr(uni_obj, "qs_ranking", None) if uni_obj else None,
                    "course": getattr(course_obj, "course_name", "") if course_obj else "",
                    "reason": EligibilityEngine.humanize_gap_message(reason),
                })

        track = EligibilityEngine._detect_student_track(student)
        student_pct, _ = EligibilityEngine._effective_score_for_track(student.academics, track)

        pref_countries = [
            c.lower().strip()
            for c in (student.preferences.preferred_countries or [])
            if c and c.upper() not in ["AUTO", "ALL", "GLOBAL"]
        ] if student.preferences else []
        pref_course = (student.preferences.preferred_course or "").lower().strip() if student.preferences else ""
        career_goal = (student.preferences.career_objectives or "").lower().strip() if student.preferences else ""
        student_stream = (student.academics.stream_specialisation or "").lower().strip() if student.academics else ""
        student_qual = (student.academics.highest_qualification or "").lower().strip() if student.academics else ""

        target_or_stream = pref_course if (pref_course and pref_course not in {"auto", "best fit"}) else f"{career_goal} {student_stream} {student_qual}"
        target_signal = pref_course if (pref_course and pref_course not in {"auto", "best fit"}) else f"{career_goal}".strip()
        student_domain = DomainTaxonomy.classify_student_target(
            preferred_course=pref_course,
            career_objectives=career_goal,
            stream_specialisation=student_stream,
            track=track,
        )
        student_domain_tokens = DomainTaxonomy.extract_specific_tokens(target_or_stream)
        sql_terms = DomainTaxonomy.sql_terms_for_domain(student_domain)

        # SQL-level filtering by track / degree_level / domain / percentage floor so we never waste 20k slots on wrong domains
        verified_tiers = ["VERIFIED_OFFICIAL", "VERIFIED_PARTNER", "ESTIMATED_PARTNER_FEE", "CATALOG_IMPORTED"]
        stmt = (
            select(Course)
            .join(University)
            .options(selectinload(Course.university))
            .where(Course.confidence_level.in_(verified_tiers))
            .where(or_(Course.verification_status.is_(None), Course.verification_status != "QUARANTINED"))
            .where(or_(Course.awarding_body_type.is_(None), Course.awarding_body_type != "PARTNER_FRANCHISE"))
            .where(or_(Course.visa_eligible.is_(None), Course.visa_eligible == 1))
            .where(or_(Course.delivery_mode.is_(None), Course.delivery_mode == "ON_CAMPUS"))
            .where(or_(Course.intake_status.is_(None), Course.intake_status != "CLOSED"))
            .where(or_(University.country == "Germany", and_(Course.tuition_tbd == False, Course.annual_tuition_fee_inr >= 300000.0)))
        )
        if track == "CLASS_10":
            stmt = (
                stmt.where(Course.degree_level.in_(["UNDERGRADUATE", "UG", "DIPLOMA", "FOUNDATION"]))
                .where(~Course.course_name.ilike("%higher diploma%"))
                .where(~Course.course_name.ilike("%graduate diploma%"))
                .where(~Course.course_name.ilike("%graduate foundation%"))
                .where(~Course.course_name.ilike("%pg diploma%"))
                .where(~Course.course_name.ilike("%pg cert%"))
                .where(~Course.course_name.ilike("%postgraduate%"))
                .where(~Course.course_name.ilike("%pre-master%"))
                .where(
                    or_(
                        Course.course_name.ilike("%foundation%"),
                        Course.course_name.ilike("%diploma%"),
                        Course.course_name.ilike("%pathway%"),
                        Course.degree_level.in_(["UNDERGRADUATE", "UG", "DIPLOMA", "FOUNDATION"]),
                    )
                )
            )
        elif track == "PU_12":
            stmt = stmt.where(Course.degree_level.in_(["UNDERGRADUATE", "UG", "DIPLOMA"]))
        elif track == "DOCTORATE":
            stmt = stmt.where(
                or_(
                    Course.degree_level.in_(["DOCTORATE", "PHD"]),
                    Course.course_name.ilike("%phd%"),
                    Course.course_name.ilike("%ph.d%"),
                    Course.course_name.ilike("%doctor of%"),
                    Course.course_name.ilike("%doctoral%"),
                    Course.course_name.ilike("%dphil%"),
                )
            )
        else:
            stmt = stmt.where(Course.degree_level.in_(["POSTGRADUATE", "PG"]))

        if pref_countries:
            stmt = stmt.where(func.lower(University.country).in_([c.lower() for c in pref_countries]))
        else:
            dest_list = list(RecommendationService.CORE_DESTINATIONS)
            if student_domain == "MCOM_COMMERCE" and "New Zealand" not in dest_list:
                dest_list.append("New Zealand")
            stmt = stmt.where(University.country.in_(dest_list))

        if sql_terms:
            stmt = stmt.where(or_(*[Course.course_name.ilike(t) for t in sql_terms]))

        if student_pct > 0:
            stmt = stmt.where(Course.min_ug_percentage <= min(100.0, student_pct + 5.0))

        # Order by QS ranking first (Top-ranked universities never truncated), then academic closeness & tuition
        stmt = stmt.order_by(
            University.qs_ranking.asc().nullslast(),
            Course.min_ug_percentage.desc(),
            Course.annual_tuition_fee_inr.asc(),
        ).limit(20000)

        course_query = await db.execute(stmt)
        all_courses = course_query.scalars().all()

        # Fallback broader fetch (preserving pref_countries & domain SQL filter) if core query yielded sparse matches
        if len(all_courses) < 25:
            fb_stmt = (
                select(Course)
                .join(University)
                .options(selectinload(Course.university))
                .where(Course.confidence_level.in_(verified_tiers))
                .where(or_(Course.intake_status.is_(None), Course.intake_status != "CLOSED"))
                .where(or_(University.country == "Germany", and_(Course.tuition_tbd == False, Course.annual_tuition_fee_inr >= 300000.0)))
            )
            if track in {"CLASS_10", "PU_12"}:
                fb_stmt = fb_stmt.where(Course.degree_level.in_(["UNDERGRADUATE", "UG", "DIPLOMA"]))
            elif track == "DOCTORATE":
                fb_stmt = fb_stmt.where(
                    or_(
                        Course.degree_level.in_(["DOCTORATE", "PHD"]),
                        Course.course_name.ilike("%phd%"),
                        Course.course_name.ilike("%ph.d%"),
                        Course.course_name.ilike("%doctor of%"),
                        Course.course_name.ilike("%doctoral%"),
                        Course.course_name.ilike("%dphil%"),
                    )
                )
            else:
                fb_stmt = fb_stmt.where(Course.degree_level.in_(["POSTGRADUATE", "PG"]))
            if pref_countries:
                fb_stmt = fb_stmt.where(func.lower(University.country).in_([c.lower() for c in pref_countries]))
            if sql_terms:
                fb_stmt = fb_stmt.where(or_(*[Course.course_name.ilike(t) for t in sql_terms]))
            if student_pct > 0:
                fb_stmt = fb_stmt.where(Course.min_ug_percentage <= min(100.0, student_pct + 8.0))
            fb_stmt = fb_stmt.order_by(
                University.qs_ranking.asc().nullslast(),
                Course.min_ug_percentage.desc(),
            ).limit(15000)
            fb_res = await db.execute(fb_stmt)
            all_courses = fb_res.scalars().all()

        candidate_pool = []
        raw_act_bl = int(getattr(student.academics, "active_backlogs", 0) or 0) if student.academics else 0
        raw_gap_yrs = RecommendationService._effective_gap_years(student.academics)
        is_clean_strong = (raw_act_bl == 0 and raw_gap_yrs < 2.0)
        best_ielts_equiv = 0.0
        for ex in (student.examinations or []):
            et = EligibilityEngine._canonical_exam_type(getattr(ex, "exam_type", None))
            if et in {"IELTS", "TOEFL", "PTE", "DUOLINGO"} and (getattr(ex, "status", "") or "").upper() == "COMPLETED":
                best_ielts_equiv = max(best_ielts_equiv, EligibilityEngine._english_to_ielts_equiv(et, getattr(ex, "overall_score", None)))
        pref_low = f"{pref_course} {career_goal}".lower()
        wants_cert_or_dip = any(k in pref_low for k in ("certificate", "pgcert", "diploma", "pgdip"))
        wants_ug_degree = (
            track == "PU_12"
            and not wants_cert_or_dip
            and any(k in pref_low for k in ("bachelor", "bsc", "b.sc", "b.a", "ba ", "beng", "b.eng", "b.tech", "bba", "bcom", "b.com", "undergraduate", "honours"))
        )
        for course in all_courses:
            uni = course.university
            c_name = course.course_name.lower().strip()
            c_spec = (course.specialisation or "").lower().strip()

            # Also exclude certificate-level entries inside PG CS/AI searches unless explicitly requested
            if not wants_cert_or_dip and track in {"POSTGRADUATE", "MBA"} and re.search(r"(^\s*certificate\s+in\b|\b(post[- ]?baccalaureate|post[- ]?diploma|graduate|pg|post[- ]?graduate)\s+certificate\b)", c_name, re.I):
                _log_reject(uni, course, "REJECT_CERTIFICATE: Non-degree certificate excluded for Master's target")
                continue

            # Exclude conversion MSc courses early when student already holds a cognate background (CS/IT or Business/Finance)
            if (getattr(course, "is_conversion", 0) or "conversion" in c_name) and track in {"POSTGRADUATE", "MBA"}:
                stu_bg_chk = f"{student_qual} {student_stream}"
                has_cs_chk = any(tok in stu_bg_chk for tok in ("computer science", "cse", "information technology", "software engineering", "computing", "b.tech cs", "b.e. cs", "bca", "bsc cs"))
                has_biz_chk = any(tok in stu_bg_chk for tok in ("bba", "b.com", "bcom", "bbm", "bms", "finance", "financial", "business", "commerce", "accounting", "accountancy", "economics", "management"))
                if has_cs_chk and any(tok in c_name for tok in ("computer", "computing", "data", "ai", "artificial intelligence", "software", "cyber", "conversion")):
                    _log_reject(uni, course, "REJECT_CONVERSION: Conversion MSc excluded for CS/IT graduate")
                    continue
                if has_biz_chk and any(tok in c_name for tok in ("finance", "financial", "management", "business", "accounting", "accountancy", "commerce", "economics", "mba")):
                    _log_reject(uni, course, "REJECT_CONVERSION: Conversion MSc excluded for Business/Finance graduate")
                    continue

            # Exclude noise, placeholder titles, and non-visa-eligible online/part-time/weekend/summer programs
            if DomainTaxonomy.is_noise_course(c_name):
                continue

            u_name_low = (uni.name or "").lower()
            u_country_low = (uni.country or "").lower()
            s_url_low = (getattr(course, "source_url", None) or "").lower()
            if "search and selection" in u_country_low or "online" in u_name_low or "distance" in u_name_low:
                continue
            if any(b in c_name for b in ("(online)", "global access", "summer school", "exchange program", "day-1 cpt")):
                continue
            wants_non_ft_pref = any(k in pref_low for k in ("weekend", "evening", "part-time", "part time", "distance", "online", "blended", "hybrid"))
            if not wants_non_ft_pref and re.search(
                r"\b(weekend\s+classes|weekend\s+mba|weekend\s+only|evening\s+classes|evening\s+mba|part[- ]?time|distance\s+learning|distance\s+education|online\s+only|100%\s+online|hybrid[- ]special\s+session|special\s+session|blended\s+learning)\b|\(\s*(?:weekend|hybrid|online|blended)[^)]*\)",
                c_name,
                re.I,
            ):
                _log_reject(uni, course, "REJECT_NON_FULL_TIME: Hybrid/weekend/part-time/distance program excluded from full-time visa matches")
                continue

            # Exclude certificates / PG certificates / diplomas / HDip when student targets a full Bachelor's or Master's degree
            if not wants_cert_or_dip:
                if track in {"POSTGRADUATE", "MBA"} and (
                    any(k in c_name for k in ("post-graduate certificate", "postgraduate certificate", "pg certificate", "graduate certificate", "pgcert", "pgdip", "pg diploma", "graduate diploma", "hdip", "h.dip", "h dip", "higher diploma"))
                    or bool(re.search(r"\b(hdip|h\.?\s*dip|higher\s+diploma)\b", c_name, re.I))
                ):
                    _log_reject(uni, course, "REJECT_DIPLOMA_FOR_MASTERS: Diploma/HDip/PGDip excluded for Master's target")
                    continue
                if wants_ug_degree and student_pct >= 65.0 and (
                    (course.degree_level or "").upper() == "DIPLOMA"
                    or any(k in c_name for k in ("certificate in ", "diploma in ", "advanced diploma"))
                ):
                    continue

            # Exclude Pre-Masters / Pathway / Foundation / Accelerator / Extension / Language-Institute programs for direct-entry eligible students
            is_pathway_entry = (
                bool(getattr(course, "is_pathway_program", False))
                or "/foundation/" in s_url_low
                or any(pw in c_name for pw in (
                    "pre-master", "pre master", "pre-sessional", "pathway",
                    "international year one", "international year zero", "bridging",
                    "advantage vt", "foundation", "pg diploma",
                    "with accelerator", "accelerator", "(2 terms)", "(3 terms)",
                    "2 terms)", "3 terms)", "extended master", "international incorporated master",
                ))
                or any(pw in u_name_low for pw in (
                    "oxford international education group", "oieg", "international college",
                    "international study centre", "international study center",
                    "language and culture institute",
                    "kaplan", "into ", "(into)", "navitas", "study group",
                    "shorelight", "oncampus", "extension", "pge", "professional & global education",
                    "unsw college", "uts college", "monash college", "eynesbury college", "uwa college",
                    "(ibc)", "english language centre", "macromedia",
                ))
            )
            wants_pathway = any(k in pref_low for k in ("pathway", "pre-master", "foundation", "bridging"))
            direct_entry_pg = (student_pct >= 65.0) or (student_pct >= 60.0 and best_ielts_equiv >= 6.5)
            if (track in {"POSTGRADUATE", "MBA"} and (direct_entry_pg or not wants_pathway) and is_pathway_entry) or (
                track == "PU_12" and student_pct >= 75.0 and is_pathway_entry
            ):
                _log_reject(uni, course, "REJECT_PATHWAY: Pathway/language bridge excluded unless opted in")
                continue

            # Exclude PGCE / teacher-training tracks unless student targets teaching/education
            wants_teaching = any(k in pref_low for k in ("pgce", "qts", "teacher training", "secondary science", "education", "teaching"))
            if not wants_teaching and re.search(r"\b(pgce|qts|teacher training|secondary science)\b", c_name, re.I):
                _log_reject(uni, course, "REJECT_TEACHING: PGCE/teacher-training excluded for non-education target")
                continue

            # Exclude UG Top-Up / Final-Year Entry degrees for direct 12th-pass students (require HND / 2-year Diploma)
            if track == "PU_12" and not any(k in student_qual for k in ("diploma", "polytechnic", "hnd", "associate")):
                if re.search(r"\b(top[- ]?up|final\s+year\s+entry|level\s+6\s+top[- ]?up|direct\s+entry\s+year\s+[23]|year\s+[23]\s+entry)\b", c_name, re.I):
                    _log_reject(uni, course, "REJECT_TOP_UP: Final-Year Entry / Top-Up requires HND or Diploma")
                    continue

            # Exclude research-only degrees (MPhil / MScR / MDRes / DClinPsy / MASc / thesis-based / by Research) unless student asked for research
            wants_research = any(k in pref_low for k in ("research", "mphil", "mres", "mscr", "mdres", "masc", "m.a.sc", "thesis", "dissertation", "phd", "doctor"))
            if track in {"POSTGRADUATE", "MBA"} and not wants_research:
                is_ca_masc = ("canada" in u_country_low and "master of applied science" in c_name)
                if (
                    is_ca_masc
                    or bool(re.search(r"\bm\.?a\.?sc\b", c_name, re.I))
                    or any(k in c_name for k in ("mphil", "master of philosophy", "mres", "mscr", "mdres", "dclinpsy", "by research", "msc (research)", "by dissertation", "(research)", "thesis-based", "thesis based"))
                    or any(p in s_url_low for p in ("/phd", "/research-degrees/", "/pg-research/", "/postgraduate-research/"))
                ):
                    _log_reject(uni, course, "REJECT_RESEARCH: Research/thesis-based track excluded for taught target")
                    continue

            # Executive program guard (<36 mo exp) across ALL graduate disciplines (not only MBA)
            raw_work_exp_m = int(getattr(student.academics, "work_experience_months", 0) or 0) if student.academics else 0
            wants_exec_mba = any(k in pref_low for k in ("executive", "emba"))
            if track in {"POSTGRADUATE", "MBA"} and not wants_exec_mba and raw_work_exp_m < 36:
                if re.search(r"\b(executive\s+(?:m\.?\s*s\.?|m\.?\s*a\.?|m\.?\s*sc\.?|m\.?\s*eng\.?|mba|masters?)|emba)\b", c_name, re.I):
                    _log_reject(uni, course, f"REJECT_EXECUTIVE: Executive program requires 36+ mo experience (student has {raw_work_exp_m} mo)")
                    continue

            # MBA work-experience gate & fresher routing:
            # - Freshers (<24 mo exp) are blocked from part-time/blended MBA (Global) & Executive MBA, and
            #   from post-experience Traditional MBAs (effective_min_work >= 24).
            # - They keep fresher-eligible MBAs (e.g. Flinders MBA Finance, Adelaide IMBA, Abu Dhabi MBA)
            #   AND can receive aligned MSc Finance / MiM / Master in Management programs instead of ineligible MBAs.
            wants_mba_title = ("mba" in pref_low) or ("master of business administration" in pref_low)
            is_course_mba = ("mba" in c_name) or ("master of business administration" in c_name)
            eff_min_work = EligibilityEngine.effective_mba_min_work_months(
                course.course_name, course.work_experience_min_months or 0, uni.name or ""
            )
            if is_course_mba and not wants_exec_mba and raw_work_exp_m < 24:
                if any(k in c_name for k in ("executive mba", "emba", "mba (global)", "mba advanced")):
                    _log_reject(uni, course, "REJECT_WORK_EXP: Traditional/Executive/Global MBA requires 24-36+ mo experience")
                    continue
                if eff_min_work >= 24:
                    _log_reject(uni, course, f"REJECT_WORK_EXP: Requires {eff_min_work} mo work experience (student has {raw_work_exp_m} mo)")
                    continue
            if student_domain == "MBA_MANAGEMENT" and wants_mba_title and "master of business" not in pref_low.replace("master of business administration", ""):
                if raw_work_exp_m >= 24:
                    if not is_course_mba:
                        continue
                else:
                    # Freshers: allow fresher-eligible MBAs + aligned MSc Finance / MiM / Management alternatives
                    is_fresher_alt = any(k in c_name for k in (
                        "master in management", "master of management", "mim", "msc finance",
                        "master of finance", "applied finance", "financial management",
                        "international management", "msc management", "economics, finance",
                    ))
                    if not (is_course_mba or is_fresher_alt):
                        continue

            # Tighten CS/AI relevance: avoid off-track Health Data / Quantum / Electronic Communications unless requested
            if student_domain == "CS_AI_DATA":
                wants_cs_core = any(k in pref_low for k in ("computer", "machine intelligence", "machine learning", "artificial intelligence", "software"))
                if wants_cs_core:
                    for bad_tok, req_tok in (
                        ("health data", "health"),
                        ("quantum", "quantum"),
                        ("electronic communications", "electronic"),
                    ):
                        if bad_tok in c_name and req_tok not in pref_low:
                            c_name = ""
                            break
                    if not c_name:
                        continue

            # Strict degree-level guard using title + DB metadata (zero M.Sc. in UG/12th, zero UG in PG/PhD)
            classified_level = EligibilityEngine.classify_course_level(course.course_name, course.degree_level)
            if track in {"CLASS_10", "PU_12"} and classified_level in {"POSTGRADUATE", "DOCTORATE"}:
                continue
            if track == "DOCTORATE" and classified_level != "DOCTORATE":
                continue
            if track in {"POSTGRADUATE", "MBA"} and classified_level in {"UNDERGRADUATE", "FOUNDATION"}:
                continue

            # Exclude Doctorates unless Doctor/PhD track
            if track != "DOCTORATE" and (classified_level == "DOCTORATE" or course.degree_level == "DOCTORATE" or any(k in c_name for k in ["phd", "dphil", "doctor of", "doctorate"])):
                continue

            # Single canonical Domain Taxonomy gate (prevents any future cross-domain leakage)
            domain_ok, _, _ = DomainTaxonomy.check_domain_compatibility(
                student_domain=student_domain,
                course_name=course.course_name,
                specialisation=c_spec,
                target_signal=target_signal,
                student_stream=student_stream,
            )
            if not domain_ok:
                continue

            # Strict preferred_countries guard (never leak outside explicit student country selection)
            if pref_countries and (uni.country or "").lower().strip() not in pref_countries:
                continue

            evaluation = EligibilityEngine.evaluate_course_match(
                student=student,
                course=course,
                university=uni,
            )

            # Strict Fiduciary Integrity: Never recommend INELIGIBLE courses
            if evaluation.get("category") == "INELIGIBLE":
                miss_list = evaluation.get("missing_requirements") or []
                _log_reject(uni, course, miss_list[0] if miss_list else "INELIGIBLE")
                continue

            ai_rank = RecommendationService._calculate_semantic_rank(
                student=student,
                course=course,
                university=uni,
                evaluation=evaluation,
                pref_countries=pref_countries,
                pref_course=pref_course,
                student_domain_tokens=student_domain_tokens,
            )
            candidate_pool.append({
                "course": course,
                "university": uni,
                "evaluation": evaluation,
                "ai_rank_score": ai_rank,
                "category": evaluation["category"],
                "country": uni.country,
            })

        # Caliber rank floor across ALL degree tracks (PG, MBA, 12th/UG, PhD) with graceful niche fallback
        if is_clean_strong and student_pct >= 75.0 and track in {"POSTGRADUATE", "MBA", "PU_12", "DOCTORATE"}:
            strict_cap = 350 if student_pct >= 88.0 else 450
            strict_pool = [it for it in candidate_pool if it["university"].qs_ranking is not None and it["university"].qs_ranking <= strict_cap]
            if len(strict_pool) >= 8:
                candidate_pool = strict_pool
            else:
                mid_pool = [it for it in candidate_pool if it["university"].qs_ranking is not None and it["university"].qs_ranking <= 650]
                if len(mid_pool) >= 6:
                    candidate_pool = mid_pool
                else:
                    ranked_pool = [it for it in candidate_pool if it["university"].qs_ranking is not None]
                    if len(ranked_pool) >= 4:
                        candidate_pool = ranked_pool

        # Step 2: Country-balanced Top-K selection with ZERO university duplication
        candidates_by_country = {}
        for item in candidate_pool:
            candidates_by_country.setdefault(item["country"], []).append(item)

        category_order = {
            "SAFE": 1,
            "MODERATE": 2,
            "AMBITIOUS": 3,
            "REACH": 3,
            "COMPETITIVE": 3,
            "POTENTIALLY_ELIGIBLE": 4,
            "INELIGIBLE": 5,
        }

        selected_candidates = []
        for country, items in candidates_by_country.items():
            by_cat = {}
            for it in items:
                by_cat.setdefault(it["category"], []).append(it)

            def _base_uni_key(u_name: str) -> str:
                return DomainTaxonomy.canonicalize_university(u_name)

            has_specific_pref = bool(pref_course and pref_course.lower().strip() not in {"", "auto", "best fit"})
            def _rel_band(item):
                if not has_specific_pref:
                    return 0
                s = float(item["ai_rank_score"])
                return 0 if s >= 92.0 else (1 if s >= 86.0 else (2 if s >= 80.0 else 3))

            for cat_items in by_cat.values():
                if student_pct >= 75.0 and is_clean_strong:
                    cat_items.sort(key=lambda x: (
                        0 if (x["university"].qs_ranking or 9999) <= 100 else (1 if (x["university"].qs_ranking or 9999) <= 250 else (2 if (x["university"].qs_ranking or 9999) <= 450 else 3)),
                        _rel_band(x),
                        x["university"].qs_ranking or 9999,
                        -x["ai_rank_score"],
                        -x["evaluation"]["matching_score"],
                    ))
                else:
                    cat_items.sort(key=lambda x: (
                        0 if (x["university"].qs_ranking is not None) else 1,
                        _rel_band(x),
                        -x["ai_rank_score"],
                        x["university"].qs_ranking or 9999,
                        -x["evaluation"]["matching_score"],
                    ))

            target_counts = {
                "SAFE": 5,
                "MODERATE": 5,
                "AMBITIOUS": 4,
                "POTENTIALLY_ELIGIBLE": 3,
            }
            country_selected = []
            seen_unis_in_country = set()

            for cat in ["SAFE", "MODERATE", "AMBITIOUS", "POTENTIALLY_ELIGIBLE"]:
                quota = target_counts.get(cat, 2)
                taken = 0
                for it in by_cat.get(cat, []):
                    u_key = _base_uni_key(it["university"].name)
                    if u_key not in seen_unis_in_country:
                        seen_unis_in_country.add(u_key)
                        country_selected.append(it)
                        taken += 1
                        if taken >= quota:
                            break

            if len(country_selected) < 12:
                items_sorted = sorted(items, key=lambda x: (x["university"].qs_ranking or 9999, -x["ai_rank_score"]))
                for it in items_sorted:
                    u_key = _base_uni_key(it["university"].name)
                    if u_key not in seen_unis_in_country:
                        seen_unis_in_country.add(u_key)
                        country_selected.append(it)
                        if len(country_selected) >= 12:
                            break

            selected_candidates.extend(country_selected)

        has_specific_pref = bool(pref_course and pref_course.lower().strip() not in {"", "auto", "best fit"})
        def global_sort_key(item):
            u_country = item["country"].lower().strip()
            country_prio = 0 if (pref_countries and u_country in pref_countries) else 1
            cat = item["category"]
            # Group direct tiers (SAFE/MODERATE/AMBITIOUS) together above BOOST so QS rank & relevance drive Top-5 diversity
            tier_group = 0 if cat in {"SAFE", "MODERATE", "AMBITIOUS", "REACH", "COMPETITIVE"} else 1
            qs_rank = item["university"].qs_ranking or 9999
            has_qs = 0 if qs_rank < 9999 else 1
            ai_val = float(item["ai_rank_score"])
            rel_band = (0 if ai_val >= 90.0 else (1 if ai_val >= 82.0 else (2 if ai_val >= 74.0 else 3))) if has_specific_pref else 0
            ai_score = -ai_val
            if student_pct >= 75.0 and is_clean_strong:
                # Top students: QS caliber leads (Melbourne #19 / Sydney #25 / Edinburgh #34 never buried behind verified QS #388)
                qs_band = 0 if qs_rank <= 100 else (1 if qs_rank <= 250 else (2 if qs_rank <= 450 else 3))
                return (country_prio, tier_group, qs_band, rel_band, qs_rank, ai_score)
            # Average / weaker profiles: accredited QS-ranked schools still precede unranked private colleges
            return (country_prio, tier_group, has_qs, rel_band, ai_score, qs_rank)

        selected_candidates.sort(key=global_sort_key)

        unique_selected = []
        global_seen_unis = set()
        global_seen_course_keys = set()
        for it in selected_candidates:
            u_key = DomainTaxonomy.canonicalize_university(it["university"].name or "")
            c_key = DomainTaxonomy.course_dedup_key(it["university"].name or "", it["course"].course_name or "")
            if u_key not in global_seen_unis and c_key not in global_seen_course_keys:
                global_seen_unis.add(u_key)
                global_seen_course_keys.add(c_key)
                unique_selected.append(it)
        return unique_selected

    @staticmethod
    def _attach_application_fee(eval_dict: Dict[str, Any], course: Course, uni: University) -> None:
        """Populates grounded application fee display and waiver metadata onto a recommendation dict."""
        app_fee_info = ApplicationFeeService.get_fee_for_university(
            uni.name,
            uni.country,
            course.course_name,
            db_fee=getattr(course, "application_fee_amount", None),
            db_currency=getattr(course, "application_fee_currency", None),
            db_waiver=bool(getattr(course, "app_fee_waiver_available", False)),
        )
        eval_dict["application_fee_local"] = app_fee_info["amount_local"]
        eval_dict["application_fee_inr"] = app_fee_info["amount_inr"]
        eval_dict["application_fee_currency"] = app_fee_info["currency"]
        eval_dict["application_fee_display"] = app_fee_info["display"]
        eval_dict["application_fee_waiver"] = app_fee_info["waiver_status"]
        eval_dict["application_fee_source"] = app_fee_info["source"]
        eval_dict["application_fee_google_url"] = app_fee_info["google_search_url"]

    @staticmethod
    async def generate_recommendations_for_student(
        student_id: str,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """
        Runs semantic + Right-Fit candidate filtering across UNDERGRADUATE, POSTGRADUATE,
        Foundation/Diploma, and cross-stream MBA/Management programs and persists results.
        """
        query = await db.execute(
            select(Student)
            .options(
                selectinload(Student.academics),
                selectinload(Student.examinations),
                selectinload(Student.preferences),
                selectinload(Student.financials),
                selectinload(Student.recommendations).selectinload(Recommendation.improvements),
            )
            .where(Student.id == student_id)
        )
        student = query.scalars().first()
        if not student:
            raise ValueError(f"Student with ID {student_id} not found.")

        existing_recs = await db.execute(
            select(Recommendation).where(
                Recommendation.student_id == student.id,
                Recommendation.is_counsellor_approved == False,
            )
        )
        for old_rec in existing_recs.scalars().all():
            await db.delete(old_rec)
        await db.flush()

        selected_candidates = await RecommendationService._compute_ranked_candidates(student, db)
        qs_best = min((x["university"].qs_ranking or 9999) for x in selected_candidates) if selected_candidates else 9999
        s_pct_val = float(student.academics.undergraduate_percentage or 0.0) if (student.academics and student.academics.undergraduate_percentage) else 0.0
        s_act_bl = int(getattr(student.academics, "active_backlogs", 0) or 0) if student.academics else 0
        s_gap_yrs = RecommendationService._effective_gap_years(student.academics)
        tier_cap_note = (
            f"Profile note: Academically Top-100 competitive ({s_pct_val:.0f}%), but matched options are constrained by declared budget/catalog coverage (top matched QS #{qs_best})."
            if (s_pct_val >= 85.0 and s_act_bl == 0 and s_gap_yrs < 2.0 and qs_best > 100)
            else ""
        )

        results = []
        for it in selected_candidates:
            course = it["course"]
            evaluation = it["evaluation"]
            exp_text = str(evaluation.get("eligibility_explanation") or "").strip()
            if tier_cap_note and tier_cap_note not in exp_text:
                exp_text = f"{exp_text} | {tier_cap_note}".strip(" |")

            rec = Recommendation(
                student_id=student.id,
                course_id=course.id,
                category=evaluation["category"],
                matching_score=it["ai_rank_score"],
                academic_match_status=evaluation["academic_match_status"],
                exam_match_status=evaluation["exam_match_status"],
                financial_match_status=evaluation["financial_match_status"],
                eligibility_explanation=exp_text,
                missing_requirements=evaluation["missing_requirements"],
                is_counsellor_approved=False,
            )
            db.add(rec)
            await db.flush()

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
                    expected_outcome=imp_data["expected_outcome"],
                )
                db.add(improvement)

            eval_copy = dict(evaluation)
            RecommendationService._attach_application_fee(eval_copy, course, it["university"])
            eval_copy["eligibility_explanation"] = exp_text
            eval_copy["id"] = rec.id
            eval_copy["student_id"] = student.id
            eval_copy["is_counsellor_approved"] = False
            eval_copy["counsellor_override_reason"] = None
            eval_copy["created_at"] = rec.created_at
            eval_copy["matching_score"] = it["ai_rank_score"]
            eval_copy["ai_rank_score"] = it["ai_rank_score"]
            results.append(eval_copy)

        await db.commit()
        return results

    @staticmethod
    async def simulate_recommendations_for_student(
        student_id: str,
        patch: Optional[StudentProfilePatch],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Simulates full-catalog matches + destination suitability in memory without mutating SQLite."""
        query = await db.execute(
            select(Student)
            .options(
                selectinload(Student.academics),
                selectinload(Student.examinations),
                selectinload(Student.preferences),
                selectinload(Student.financials),
            )
            .where(Student.id == student_id)
        )
        student = query.scalars().first()
        if not student:
            raise ValueError(f"Student with ID {student_id} not found.")

        sim_student = RecommendationService._clone_student_with_patch(student, patch)
        selected_candidates = await RecommendationService._compute_ranked_candidates(sim_student, db)
        destinations = EligibilityEngine.evaluate_country_suitability(sim_student)

        now_utc = datetime.now(timezone.utc)
        sim_results = []
        for it in selected_candidates:
            course = it["course"]
            uni = it["university"]
            eval_copy = dict(it["evaluation"])
            RecommendationService._attach_application_fee(eval_copy, course, uni)
            eval_copy["id"] = f"sim-{course.id}"
            eval_copy["student_id"] = student.id
            eval_copy["matching_score"] = it["ai_rank_score"]
            eval_copy["ai_rank_score"] = it["ai_rank_score"]
            eval_copy["is_counsellor_approved"] = False
            eval_copy["counsellor_override_reason"] = None
            eval_copy["created_at"] = now_utc
            sim_results.append(eval_copy)

        return {
            "simulated": True,
            "student_id": student.id,
            "recommendations": sim_results,
            "destinations": destinations,
        }

    @staticmethod
    async def get_rejected_audit_log(
        student_id: str,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Returns deterministic shortlisted + rejected course audit log for counselor/manager inspection."""
        query = await db.execute(
            select(Student)
            .options(
                selectinload(Student.academics),
                selectinload(Student.examinations),
                selectinload(Student.preferences),
                selectinload(Student.financials),
            )
            .where(Student.id == student_id)
        )
        student = query.scalars().first()
        if not student:
            raise ValueError(f"Student with ID {student_id} not found.")

        rejected: List[Dict[str, Any]] = []
        selected = await RecommendationService._compute_ranked_candidates(student, db, rejected_audit_log=rejected)
        return {
            "student_id": student.id,
            "shortlisted_count": len(selected),
            "total_rejected_logged": len(rejected),
            "rejected_audit_log": rejected,
        }

    @staticmethod
    async def override_recommendation(
        recommendation_id: str,
        action: str,
        counsellor_reason: str,
        new_category: Optional[str],
        actor_id: str,
        db: AsyncSession
    ) -> Recommendation:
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
                "approved": rec.is_counsellor_approved,
            },
        )
        db.add(audit)
        await db.commit()
        await db.refresh(rec)
        return rec
