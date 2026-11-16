from typing import List, Dict, Any, Tuple, Optional
from app.models.student import Student, StudentAcademics, StudentExamination, StudentPreferences, StudentFinancials
from app.models.university import Course, University
from app.schemas.recommendation import ProfileImprovementItem


class EligibilityEngine:
    @staticmethod
    def evaluate_course_match(
        student: Student,
        course: Course,
        university: University
    ) -> Dict[str, Any]:
        """
        Pure deterministic evaluation of student profile against course-level criteria.
        Returns match dictionary with category, score, explanations, gaps, and improvements.
        """
        academics: Optional[StudentAcademics] = student.academics
        preferences: Optional[StudentPreferences] = student.preferences
        financials: Optional[StudentFinancials] = student.financials
        examinations: List[StudentExamination] = student.examinations or []

        # 1. Academic Evaluation
        academic_passed, academic_score, academic_notes, academic_gaps = EligibilityEngine._evaluate_academics(
            academics, course
        )

        # 2. Examination Evaluation (English & GRE/GMAT)
        exam_passed, exam_score, exam_notes, exam_gaps, exam_improvements = EligibilityEngine._evaluate_examinations(
            examinations, course
        )

        # 3. Financial Feasibility Evaluation
        fin_passed, fin_score, fin_notes, fin_gaps, fin_improvements = EligibilityEngine._evaluate_financials(
            financials, course, university
        )

        # 4. Preference & Country Fit
        pref_passed, pref_notes = EligibilityEngine._evaluate_preferences(preferences, course, university)

        # 5. Composite Scoring & Categorization
        total_score = round(
            (academic_score * 0.40) + (exam_score * 0.35) + (fin_score * 0.25),
            1
        )

        all_gaps = academic_gaps + exam_gaps + fin_gaps
        all_improvements = exam_improvements + fin_improvements

        # Check if completely eligible right now
        is_currently_eligible = academic_passed and exam_passed and fin_passed

        # Check if QS ranking is elite (Top 50)
        is_elite_institution = university.qs_ranking is not None and university.qs_ranking <= 50

        category = "POTENTIALLY_ELIGIBLE"
        academic_status = "MEETS" if academic_passed else "DEFICIT"
        exam_status = "MEETS" if exam_passed else "DEFICIT"
        fin_status = "FEASIBLE" if fin_passed else "INSUFFICIENT"

        if is_currently_eligible:
            ug_pct = academics.undergraduate_percentage if academics else 0.0
            margin = ug_pct - course.min_ug_percentage

            if is_elite_institution:
                # Top 50 institutions are always competitive/ambitious
                category = "COMPETITIVE"
                total_score = min(total_score, 68.0)
            elif margin >= 5.0 and total_score >= 82.0:
                category = "SAFE"
                academic_status = "EXCEEDS"
            elif margin >= 0.0 and total_score >= 70.0:
                category = "MODERATE"
            else:
                category = "COMPETITIVE"
        else:
            # Check if student qualifies for Potentially Eligible (achievable gaps only)
            # If academic criteria failed completely on historical GPA by > 5% or backlogs violated, it's NOT achievable
            achievable = all(imp.is_achievable for imp in all_improvements) if all_improvements else False
            if len(academic_gaps) == 0 and achievable:
                category = "POTENTIALLY_ELIGIBLE"
            else:
                # Fails permanently unchangeable criteria (e.g. excessive backlogs or historical GPA)
                category = "INELIGIBLE"

        explanation_parts = [
            f"Academic: {academic_notes}",
            f"Examinations: {exam_notes}",
            f"Financial: {fin_notes}",
            f"Preferences: {pref_notes}"
        ]
        if is_currently_eligible:
            explanation_parts.append(
                "Assessment Result: Meets published minimum entry requirements. Note: This assessment does not guarantee admission or visa issuance."
            )
        else:
            explanation_parts.append(
                "Assessment Result: Does not meet current requirements. Profile improvements required."
            )

        living_map_inr = {
            "United Kingdom": 1400000.0 if "London" in university.city else 1150000.0,
            "United States": 1450000.0,
            "Germany": 1080000.0,
            "Ireland": 1250000.0,
            "Canada": 1300000.0,
            "Australia": 1650000.0
        }
        living_map_local = {
            "United Kingdom": 12006.0 if "London" in university.city else 9207.0,
            "United States": 17000.0,
            "Germany": 11904.0,
            "Ireland": 10000.0,
            "Canada": 20635.0,
            "Australia": 29710.0
        }
        visa_map = {
            "United Kingdom": "2-Year Graduate Route (Unsponsored Post-Study Work)",
            "Germany": "18-Month Jobseeker Residence Permit (§20 AufenthG)",
            "United States": "3-Year STEM OPT Extension (F-1 Post-Graduation)",
            "Ireland": "2-Year Third Level Graduate Scheme (Stamp 1G)",
            "Canada": "Up to 3-Year Post-Graduation Work Permit (PGWP)",
            "Australia": "2 to 4-Year Temporary Graduate Visa (Subclass 485)"
        }

        return {
            "course_id": course.id,
            "course_name": course.course_name,
            "university_name": university.name,
            "country": university.country,
            "city": university.city,
            "qs_ranking": university.qs_ranking,
            "annual_tuition_fee_inr": course.annual_tuition_fee_inr,
            "annual_tuition_fee_local": course.annual_tuition_fee,
            "currency": course.tuition_fee_currency,
            "category": category,
            "matching_score": total_score,
            "academic_match_status": academic_status,
            "exam_match_status": exam_status,
            "financial_match_status": fin_status,
            "eligibility_explanation": " | ".join(explanation_parts),
            "improvements_needed": [imp.model_dump() for imp in all_improvements],
            "missing_requirements": all_gaps,
            "application_deadline": course.application_deadline_fall or course.application_deadline_spring or "Rolling Admissions",
            "intake": "FALL",
            "source_url": course.source_url,
            "confidence_level": course.confidence_level,
            "duration_months": course.duration_months or 12,
            "estimated_living_cost_inr": living_map_inr.get(university.country, 1200000.0),
            "estimated_living_cost_local": living_map_local.get(university.country, 12000.0),
            "initial_deposit_required": course.initial_deposit_required or 0.0,
            "min_ug_percentage": course.min_ug_percentage or 65.0,
            "min_ielts_overall": course.min_ielts_overall or 6.5,
            "min_ielts_subscore": course.min_ielts_subscore or 6.0,
            "min_toefl_overall": course.min_toefl_overall or 90,
            "min_pte_overall": course.min_pte_overall or 65,
            "gre_required": course.gre_required or False,
            "min_gre_quant": course.min_gre_quant,
            "max_backlogs_allowed": course.max_backlogs_allowed or 10,
            "work_experience_min_months": course.work_experience_min_months or 0,
            "accreditations": university.accreditations or [],
            "campus_setting": university.campus_setting or "URBAN",
            "official_website": university.official_website or "",
            "post_study_work_visa": visa_map.get(university.country, "Post-Study Work Permit Available")
        }

    @staticmethod
    def _evaluate_academics(
        academics: Optional[StudentAcademics],
        course: Course
    ) -> Tuple[bool, float, str, List[str]]:
        if not academics:
            return False, 0.0, "No academic records provided.", ["Missing academic records"]

        gaps = []
        notes = []
        score = 100.0

        ug_pct = academics.undergraduate_percentage or 0.0
        if ug_pct < course.min_ug_percentage:
            diff = round(course.min_ug_percentage - ug_pct, 1)
            gaps.append(f"Undergraduate percentage {ug_pct:.1f}% is below required {course.min_ug_percentage:.1f}% (deficit: {diff}%)")
            notes.append(f"UG % deficit of {diff}%")
            score -= (diff * 8.0)
        else:
            surplus = round(ug_pct - course.min_ug_percentage, 1)
            notes.append(f"UG % {ug_pct:.1f}% satisfies minimum {course.min_ug_percentage:.1f}% (+{surplus}%)")

        # Backlogs
        active_b = academics.active_backlogs or 0
        total_b = academics.total_backlogs_history or 0
        if active_b > 0:
            gaps.append(f"Student has {active_b} active backlog(s); most universities require all backlogs cleared prior to enrolment")
            score -= 25.0
        if total_b > course.max_backlogs_allowed:
            gaps.append(f"Total historical backlogs ({total_b}) exceed university maximum limit of {course.max_backlogs_allowed}")
            score -= 30.0
        else:
            notes.append(f"Backlogs ({total_b}) within tolerance ({course.max_backlogs_allowed})")

        # Gap Years
        gaps_years = academics.academic_gap_years or 0.0
        if gaps_years > course.max_academic_gap_years:
            if not academics.gap_explanation:
                gaps.append(f"Academic gap of {gaps_years} years exceeds limit of {course.max_academic_gap_years} years without documented justification")
                score -= 15.0
            else:
                notes.append(f"Academic gap of {gaps_years} years with justification provided")
        else:
            notes.append(f"Academic gap {gaps_years} yrs acceptable")

        # Work Experience
        work_exp = academics.work_experience_months or 0
        if work_exp < course.work_experience_min_months:
            needed = course.work_experience_min_months - work_exp
            gaps.append(f"Requires {course.work_experience_min_months} months work experience; student has {work_exp} months (deficit: {needed} months)")
            score -= 20.0

        score = max(0.0, min(100.0, score))
        passed = len(gaps) == 0
        return passed, score, "; ".join(notes), gaps

    @staticmethod
    def _evaluate_examinations(
        examinations: List[StudentExamination],
        course: Course
    ) -> Tuple[bool, float, str, List[str], List[ProfileImprovementItem]]:
        gaps = []
        notes = []
        improvements: List[ProfileImprovementItem] = []
        score = 80.0

        # English Proficiency Evaluation
        ielts_exam = next((e for e in examinations if e.exam_type == "IELTS"), None)
        toefl_exam = next((e for e in examinations if e.exam_type == "TOEFL"), None)
        pte_exam = next((e for e in examinations if e.exam_type == "PTE"), None)

        english_met = False

        if ielts_exam and ielts_exam.status == "COMPLETED" and ielts_exam.overall_score is not None:
            req_ielts = course.min_ielts_overall or 6.5
            req_sub = course.min_ielts_subscore or 6.0
            curr_overall = ielts_exam.overall_score
            sub_scores = [
                ielts_exam.score_sub_reading or 0.0,
                ielts_exam.score_sub_writing or 0.0,
                ielts_exam.score_sub_listening or 0.0,
                ielts_exam.score_sub_speaking or 0.0,
            ]
            min_sub = min(sub_scores) if sub_scores else 0.0

            if curr_overall >= req_ielts and min_sub >= req_sub:
                english_met = True
                notes.append(f"IELTS {curr_overall} (min sub {min_sub}) meets requirement of {req_ielts} (min {req_sub})")
                score += 15.0
            else:
                deficit_overall = max(0.0, req_ielts - curr_overall)
                gap_text = f"IELTS score {curr_overall} is below required {req_ielts}"
                if min_sub < req_sub:
                    gap_text += f"; sub-score {min_sub} is below required {req_sub}"
                gaps.append(gap_text)
                improvements.append(ProfileImprovementItem(
                    parameter_name="IELTS_SCORE",
                    current_value=f"{curr_overall} (sub: {min_sub})",
                    required_value=f"{req_ielts} (sub: {req_sub})",
                    gap_description=gap_text,
                    is_achievable=True,
                    recommended_action=f"Enroll in intensive IELTS prep targeting a +{deficit_overall if deficit_overall > 0 else 0.5} band lift with focused writing/speaking practice.",
                    estimated_time_weeks=6,
                    expected_outcome=f"Achieve IELTS {req_ielts}+ meeting direct admission language thresholds."
                ))
                score -= 30.0

        elif toefl_exam and toefl_exam.status == "COMPLETED" and toefl_exam.overall_score is not None:
            req_toefl = course.min_toefl_overall or 85
            if toefl_exam.overall_score >= req_toefl:
                english_met = True
                notes.append(f"TOEFL {toefl_exam.overall_score} meets requirement of {req_toefl}")
                score += 15.0
            else:
                gaps.append(f"TOEFL score {toefl_exam.overall_score} is below required {req_toefl}")
                improvements.append(ProfileImprovementItem(
                    parameter_name="TOEFL_SCORE",
                    current_value=str(toefl_exam.overall_score),
                    required_value=str(req_toefl),
                    gap_description=f"TOEFL score {toefl_exam.overall_score} below required {req_toefl}",
                    is_achievable=True,
                    recommended_action="Take targeted TOEFL mock test series focusing on weak sections.",
                    estimated_time_weeks=5,
                    expected_outcome=f"Reach TOEFL score {req_toefl}+"
                ))
                score -= 30.0

        elif pte_exam and pte_exam.status == "COMPLETED" and pte_exam.overall_score is not None:
            req_pte = course.min_pte_overall or 60
            if pte_exam.overall_score >= req_pte:
                english_met = True
                notes.append(f"PTE {pte_exam.overall_score} meets requirement of {req_pte}")
                score += 15.0
            else:
                gaps.append(f"PTE score {pte_exam.overall_score} below required {req_pte}")
                improvements.append(ProfileImprovementItem(
                    parameter_name="PTE_SCORE",
                    current_value=str(pte_exam.overall_score),
                    required_value=str(req_pte),
                    gap_description=f"PTE score {pte_exam.overall_score} below required {req_pte}",
                    is_achievable=True,
                    recommended_action="Book PTE Academic retake following 3 weeks of template and timing practice.",
                    estimated_time_weeks=4,
                    expected_outcome=f"Attain PTE {req_pte}+"
                ))
                score -= 30.0

        else:
            # No English test completed
            req_ielts = course.min_ielts_overall or 6.5
            gaps.append(f"English language test not completed; IELTS {req_ielts} or equivalent required")
            improvements.append(ProfileImprovementItem(
                parameter_name="ENGLISH_TEST_REQUIRED",
                current_value="NOT_ATTEMPTED",
                required_value=f"IELTS {req_ielts} / PTE {course.min_pte_overall or 62}",
                gap_description="Mandatory English proficiency certification is missing.",
                is_achievable=True,
                recommended_action="Book and attempt IELTS or PTE Academic test.",
                estimated_time_weeks=6,
                expected_outcome="Fulfill mandatory study visa and university language conditions."
            ))
            score -= 40.0

        # GRE / GMAT Evaluation
        gre_exam = next((e for e in examinations if e.exam_type == "GRE"), None)
        if course.gre_required:
            if gre_exam and gre_exam.status == "COMPLETED" and gre_exam.score_sub_quant is not None:
                req_quant = course.min_gre_quant or 160
                if gre_exam.score_sub_quant >= req_quant:
                    notes.append(f"GRE Quant {gre_exam.score_sub_quant} meets requirement of {req_quant}")
                    score += 10.0
                else:
                    gaps.append(f"GRE Quant score {gre_exam.score_sub_quant} is below required {req_quant}")
                    improvements.append(ProfileImprovementItem(
                        parameter_name="GRE_QUANT",
                        current_value=str(gre_exam.score_sub_quant),
                        required_value=str(req_quant),
                        gap_description=f"GRE Quantitative score {gre_exam.score_sub_quant} below required cutoff of {req_quant}",
                        is_achievable=True,
                        recommended_action="Structured GRE Quant tutoring covering advanced algebra and data interpretation.",
                        estimated_time_weeks=8,
                        expected_outcome=f"Raise GRE Quant to {req_quant}+"
                    ))
                    score -= 25.0
            else:
                gaps.append(f"GRE is mandatory for this course (Quant cutoff: {course.min_gre_quant or 160}); student has not attempted GRE")
                improvements.append(ProfileImprovementItem(
                    parameter_name="GRE_MANDATORY",
                    current_value="NOT_ATTEMPTED",
                    required_value=f"GRE Quant {course.min_gre_quant or 160}+",
                    gap_description="Course requires GRE quantitative evaluation.",
                    is_achievable=True,
                    recommended_action="Register for GRE and prepare with high-yield quantitative practice sets.",
                    estimated_time_weeks=10,
                    expected_outcome=f"Attain required GRE Quant {course.min_gre_quant or 160}+"
                ))
                score -= 35.0

        passed = len(gaps) == 0
        score = max(0.0, min(100.0, score))
        return passed, score, "; ".join(notes), gaps, improvements

    @staticmethod
    def _evaluate_financials(
        financials: Optional[StudentFinancials],
        course: Course,
        university: University
    ) -> Tuple[bool, float, str, List[str], List[ProfileImprovementItem]]:
        if not financials:
            return False, 0.0, "No financial details declared.", ["Missing financial declaration"], []

        # Estimated living expense benchmarks (annual in INR)
        living_cost_map = {
            "United Kingdom": 1400000.0 if "London" in university.city else 1150000.0,
            "United States": 1450000.0,
            "Germany": 1080000.0,   # Blocked account Sperrkonto (~€11,904)
            "Ireland": 1250000.0,
            "Canada": 1300000.0,    # GIC requirement (~CAD 20,635)
            "Australia": 1650000.0  # Migration living requirement (~AUD 29,710)
        }
        annual_living = living_cost_map.get(university.country, 1200000.0)
        annual_total_cost = course.annual_tuition_fee_inr + annual_living

        notes = []
        gaps = []
        improvements: List[ProfileImprovementItem] = []
        score = 80.0

        available_budget = financials.total_family_budget_inr
        annual_budget = financials.annual_budget_inr

        if annual_budget >= annual_total_cost:
            notes.append(f"Annual budget (₹{annual_budget:,.0f}) covers annual tuition + living (₹{annual_total_cost:,.0f})")
            score = 95.0
            passed = True
        elif available_budget >= annual_total_cost:
            notes.append(f"Total family liquid budget (₹{available_budget:,.0f}) covers Year 1 cost (₹{annual_total_cost:,.0f})")
            score = 80.0
            passed = True
        elif financials.loan_required:
            deficit = annual_total_cost - annual_budget
            if financials.loan_eligibility_status in ["PRE_APPROVED", "ELIGIBLE"] or financials.has_property_collateral:
                notes.append(f"Budget deficit of ₹{deficit:,.0f} supported by viable education loan path (Collateral: {financials.has_property_collateral})")
                score = 75.0
                passed = True
            else:
                gaps.append(f"Estimated annual shortfall of ₹{deficit:,.0f}; education loan pre-qualification required")
                improvements.append(ProfileImprovementItem(
                    parameter_name="LOAN_PRE_APPROVAL",
                    current_value="UNKNOWN",
                    required_value=f"Loan Pre-sanction of ₹{deficit:,.0f}",
                    gap_description=f"Annual budget shortfall of ₹{deficit:,.0f} requires verified financing structure.",
                    is_achievable=True,
                    recommended_action="Initiate pre-visa education loan sanction with banking partner (SBI / HDFC Credila).",
                    estimated_time_weeks=3,
                    expected_outcome=f"Secure sanction letter for ₹{deficit:,.0f} covering tuition and visa maintenance."
                ))
                score = 50.0
                passed = False
        else:
            deficit = annual_total_cost - available_budget
            gaps.append(f"Annual cost of ₹{annual_total_cost:,.0f} exceeds family budget by ₹{deficit:,.0f}")
            improvements.append(ProfileImprovementItem(
                parameter_name="ADDITIONAL_FUNDING_REQUIRED",
                current_value=f"₹{available_budget:,.0f}",
                required_value=f"₹{annual_total_cost:,.0f}",
                gap_description=f"Shortfall of ₹{deficit:,.0f} for destination {university.country}.",
                is_achievable=True,
                recommended_action="Explore education loan or secure sponsorship co-guarantor.",
                estimated_time_weeks=4,
                expected_outcome=f"Cover ₹{deficit:,.0f} funding gap."
            ))
            score = 40.0
            passed = False

        return passed, score, "; ".join(notes), gaps, improvements

    @staticmethod
    def _evaluate_preferences(
        preferences: Optional[StudentPreferences],
        course: Course,
        university: University
    ) -> Tuple[bool, str]:
        if not preferences:
            return True, "No country or course constraints specified."

        notes = []
        if preferences.preferred_countries:
            if university.country in preferences.preferred_countries:
                notes.append(f"Matches preferred country: {university.country}")
            else:
                notes.append(f"Alternative destination: {university.country}")

        if preferences.target_intake_season:
            if preferences.target_intake_season in (course.intake_availability or []):
                notes.append(f"Offers preferred intake: {preferences.target_intake_season}")

        return True, "; ".join(notes)
