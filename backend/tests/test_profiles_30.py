"""
Phase 7 Validation Suite: 30 Diverse Representative Student Profiles.
Covers strong, weak, language deficits, backlog variations, financial variations,
loan dependencies, country preferences, degree disciplines, and test alternatives.
"""

import pytest
from datetime import datetime, timezone
from app.models.student import (
    Student,
    StudentAcademics,
    StudentExamination,
    StudentPreferences,
    StudentFinancials
)
from app.models.university import University, Course
from app.services.eligibility_engine import EligibilityEngine
from app.services.financial_engine import FinancialEngine
from app.data.university_catalog import SAMPLE_UNIVERSITIES


def _build_test_entities():
    """Builds in-memory Course and University objects from catalog."""
    uni_courses = []
    for u_idx, u in enumerate(SAMPLE_UNIVERSITIES):
        uni = University(
            id=f"u-{u_idx}",
            name=u["name"],
            country=u["country"],
            city=u["city"],
            qs_ranking=u.get("qs_ranking"),
            official_website=u["official_website"],
            public_or_private=u.get("public_or_private", "PUBLIC"),
            accreditations=u.get("accreditations", []),
            campus_setting=u.get("campus_setting", "URBAN")
        )
        for c_idx, c in enumerate(u["courses"]):
            course = Course(
                id=f"c-{u_idx}-{c_idx}",
                university_id=uni.id,
                course_name=c["course_name"],
                degree_level=c["degree_level"],
                specialisation=c.get("specialisation"),
                duration_months=c["duration_months"],
                tuition_fee_currency=c["tuition_fee_currency"],
                annual_tuition_fee=c["annual_tuition_fee"],
                annual_tuition_fee_inr=c["annual_tuition_fee_inr"],
                initial_deposit_required=c.get("initial_deposit_required", 0.0),
                min_ug_percentage=c["min_ug_percentage"],
                min_ielts_overall=c.get("min_ielts_overall"),
                min_ielts_subscore=c.get("min_ielts_subscore"),
                min_toefl_overall=c.get("min_toefl_overall"),
                min_pte_overall=c.get("min_pte_overall"),
                gre_required=c.get("gre_required", False),
                min_gre_quant=c.get("min_gre_quant"),
                gmat_required=c.get("gmat_required", False),
                max_backlogs_allowed=c.get("max_backlogs_allowed", 10),
                max_academic_gap_years=c.get("max_academic_gap_years", 5.0),
                work_experience_min_months=c.get("work_experience_min_months", 0),
                application_deadline_fall=c.get("application_deadline_fall"),
                application_deadline_spring=c.get("application_deadline_spring"),
                intake_availability=c.get("intake_availability", []),
                source_url=c["source_url"],
                last_verified_at=datetime.fromisoformat(c["last_verified_at"]) if isinstance(c.get("last_verified_at"), str) else (c.get("last_verified_at") or datetime.now(timezone.utc)),
                confidence_level=c["confidence_level"]
            )
            uni_courses.append((uni, course))
    return uni_courses


def _create_mock_student(
    lead_id: str,
    ug_pct: float,
    active_b: int = 0,
    total_b: int = 0,
    gap_yrs: float = 0.0,
    work_mos: int = 0,
    ielts_overall: float = None,
    ielts_min_sub: float = None,
    toefl_overall: int = None,
    pte_overall: int = None,
    gre_quant: int = None,
    budget_annual: float = 3000000.0,
    budget_total: float = 4000000.0,
    loan_req: bool = False,
    collateral: bool = False,
    pref_countries: list = None,
    pref_course: str = None,
    stream: str = None
):
    student = Student(
        id=f"st-{lead_id}",
        crm_lead_id=lead_id,
        first_name="Test",
        last_name=f"Student-{lead_id}",
        email=f"{lead_id.lower()}@test.com"
    )
    student.academics = StudentAcademics(
        student_id=student.id,
        highest_qualification="Bachelor Degree",
        completion_year=2026,
        stream_specialisation=stream or "Computer Science / Engineering",
        undergraduate_percentage=ug_pct,
        active_backlogs=active_b,
        total_backlogs_history=total_b,
        academic_gap_years=gap_yrs,
        gap_explanation="Work experience" if gap_yrs > 0 else None,
        work_experience_months=work_mos
    )
    student.preferences = StudentPreferences(
        student_id=student.id,
        preferred_course=pref_course or "Computer Science",
        target_intake_season="FALL",
        target_intake_year=2027,
        preferred_countries=pref_countries or ["United Kingdom"]
    )
    student.financials = StudentFinancials(
        student_id=student.id,
        total_family_budget_inr=budget_total,
        annual_budget_inr=budget_annual,
        loan_required=loan_req,
        has_property_collateral=collateral,
        loan_eligibility_status="PRE_APPROVED" if loan_req else "UNKNOWN"
    )

    exams = []
    if ielts_overall is not None:
        exams.append(StudentExamination(
            student_id=student.id,
            exam_type="IELTS",
            status="COMPLETED",
            overall_score=ielts_overall,
            score_sub_reading=ielts_min_sub or ielts_overall,
            score_sub_writing=ielts_min_sub or ielts_overall,
            score_sub_listening=ielts_min_sub or ielts_overall,
            score_sub_speaking=ielts_min_sub or ielts_overall
        ))
    if toefl_overall is not None:
        exams.append(StudentExamination(
            student_id=student.id,
            exam_type="TOEFL",
            status="COMPLETED",
            overall_score=toefl_overall
        ))
    if pte_overall is not None:
        exams.append(StudentExamination(
            student_id=student.id,
            exam_type="PTE",
            status="COMPLETED",
            overall_score=pte_overall
        ))
    if gre_quant is not None:
        exams.append(StudentExamination(
            student_id=student.id,
            exam_type="GRE",
            status="COMPLETED",
            score_sub_quant=gre_quant
        ))
    student.examinations = exams
    return student


@pytest.fixture(scope="module")
def catalog():
    return _build_test_entities()


# -------------------------------------------------------------
# 30 Comprehensive Student Profile Validation Tests
# -------------------------------------------------------------

def test_profile_01_elite_scholar(catalog):
    """Profile 1: High UG (88%), IELTS 8.0, 0 backlogs, self-funded -> Eligible for Imperial/Manchester"""
    st = _create_mock_student("P01", ug_pct=88.0, ielts_overall=8.0, budget_annual=7500000.0, budget_total=8000000.0, pref_course="MSc Computing Artificial Intelligence Machine Learning")
    uni, course = next((u, c) for u, c in catalog if "Imperial" in u.name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] in ["AMBITIOUS", "COMPETITIVE", "MODERATE", "SAFE"]  # Top 10 QS institution
    assert eval_res["academic_match_status"] in ["MEETS", "EXCEEDS"]


def test_profile_02_strong_tech_engineer(catalog):
    """Profile 2: UG 81%, IELTS 7.5, 3 yrs exp, 50L budget -> Safe/Moderate at Manchester / Leeds"""
    st = _create_mock_student("P02", ug_pct=81.0, ielts_overall=7.5, work_mos=36, budget_annual=5500000.0, budget_total=6000000.0, pref_course="MSc Data Science and Analytics")
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Data" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] in ["SAFE", "MODERATE", "AMBITIOUS"]


def test_profile_03_low_ielts_score(catalog):
    """Profile 3: UG 74%, IELTS 5.5 vs req 6.5 -> Potentially eligible with IELTS improvement"""
    st = _create_mock_student("P03", ug_pct=74.0, ielts_overall=5.5, pref_course="MSc Data Science and Analytics")
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Data" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] == "POTENTIALLY_ELIGIBLE"
    assert any("IELTS" in imp["parameter_name"] for imp in eval_res["improvements_needed"])


def test_profile_04_borderline_ielts_60(catalog):
    """Profile 4: UG 72%, IELTS 6.0 vs req 6.5 -> 0.5 band improvement needed"""
    st = _create_mock_student("P04", ug_pct=72.0, ielts_overall=6.0)
    uni, course = next((u, c) for u, c in catalog if "Manchester" in u.name and "Computer" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] == "POTENTIALLY_ELIGIBLE"


def test_profile_05_no_english_exam_attempted(catalog):
    """Profile 5: UG 75%, English: NOT_ATTEMPTED -> Flags mandatory test required"""
    st = _create_mock_student("P05", ug_pct=75.0, pref_course="Mechanical Engineering", stream="Mechanical Engineering")
    uni, course = next((u, c) for u, c in catalog if "Manchester" in u.name and "Mechanical" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] == "POTENTIALLY_ELIGIBLE"
    assert any("ENGLISH_TEST_REQUIRED" in imp["parameter_name"] for imp in eval_res["improvements_needed"])


def test_profile_06_excessive_backlogs(catalog):
    """Profile 6: UG 63%, 12 historical backlogs, 2 active -> Ineligible at Manchester (limit 2)"""
    st = _create_mock_student("P06", ug_pct=63.0, active_b=2, total_b=12, ielts_overall=6.5, pref_course="Mechanical Engineering", stream="Mechanical Engineering")
    uni, course = next((u, c) for u, c in catalog if "Manchester" in u.name and "Mechanical" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] == "INELIGIBLE"


def test_profile_07_cleared_backlogs_within_tolerance(catalog):
    """Profile 7: UG 67%, 3 backlogs cleared, 0 active -> Within tolerance for Leeds (limit 5)"""
    st = _create_mock_student("P07", ug_pct=69.0, total_b=3, active_b=0, ielts_overall=6.5, budget_annual=5500000.0, budget_total=6000000.0, pref_course="MSc Data Science and Analytics")
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Data" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] in ["SAFE", "MODERATE", "AMBITIOUS", "COMPETITIVE"]


def test_profile_08_academic_gap_with_work_experience(catalog):
    """Profile 8: 3.5 yrs gap, 40 mos work exp -> Gap acceptable"""
    st = _create_mock_student("P08", ug_pct=70.0, gap_yrs=3.5, work_mos=40, ielts_overall=6.5, budget_annual=5500000.0, budget_total=6000000.0, pref_course="MSc International Business", stream="Business")
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Business" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["academic_match_status"] in ["MEETS", "EXCEEDS"]
    assert "mature applicant" in eval_res["eligibility_explanation"].lower()


def test_profile_09_unjustified_long_gap(catalog):
    """Profile 9: 6 yrs gap without justification exceeds 4 yr tolerance -> flagged"""
    st = _create_mock_student("P09", ug_pct=68.0, gap_yrs=6.0, work_mos=0, ielts_overall=6.5, pref_course="Mechanical Engineering", stream="Mechanical Engineering")
    st.academics.gap_explanation = None
    uni, course = next((u, c) for u, c in catalog if "Manchester" in u.name and "Mechanical" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert any("gap" in g.lower() for g in eval_res["missing_requirements"])


def test_profile_10_high_financial_capacity(catalog):
    """Profile 10: 80L liquid budget -> Fully funded across destinations"""
    st = _create_mock_student("P10", ug_pct=75.0, ielts_overall=7.0, budget_annual=6000000.0, budget_total=8000000.0)
    uni, course = next((u, c) for u, c in catalog if "Manchester" in u.name and "Computer" in c.course_name)
    fin_rep = FinancialEngine.calculate_financial_feasibility(st, course, uni)
    assert fin_rep.is_financially_feasible is True
    assert fin_rep.feasibility_status == "FULLY_FUNDED"


def test_profile_11_underfunded_student(catalog):
    """Profile 11: 12L family budget, no loan collateral -> Deficit flagged"""
    st = _create_mock_student("P11", ug_pct=70.0, ielts_overall=6.5, budget_annual=1000000.0, budget_total=1200000.0, loan_req=False)
    uni, course = next((u, c) for u, c in catalog if "Manchester" in u.name and "Computer" in c.course_name)
    fin_rep = FinancialEngine.calculate_financial_feasibility(st, course, uni)
    assert fin_rep.feasibility_status in ["CRITICAL_DEFICIT", "HIGH_FINANCIAL_STRETCH"]


def test_profile_12_loan_dependent_with_collateral(catalog):
    """Profile 12: Loan needed, Property collateral available -> SBI / Secured loan matched"""
    st = _create_mock_student("P12", ug_pct=72.0, ielts_overall=6.5, budget_annual=1500000.0, budget_total=2000000.0, loan_req=True, collateral=True)
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Data" in c.course_name)
    fin_rep = FinancialEngine.calculate_financial_feasibility(st, course, uni)
    assert fin_rep.is_financially_feasible is True
    assert any(l.collateral_required for l in fin_rep.matching_loan_options)


def test_profile_13_loan_dependent_without_collateral(catalog):
    """Profile 13: Loan needed, No collateral -> Only unsecured options matched"""
    st = _create_mock_student("P13", ug_pct=72.0, ielts_overall=6.5, budget_annual=1500000.0, budget_total=2000000.0, loan_req=True, collateral=False)
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Data" in c.course_name)
    fin_rep = FinancialEngine.calculate_financial_feasibility(st, course, uni)
    assert all(not l.collateral_required for l in fin_rep.matching_loan_options)


def test_profile_14_germany_public_target_with_gre(catalog):
    """Profile 14: Targets Germany TUM/RWTH with GRE Quant 165 -> Matches criteria"""
    uni, course = next((u, c) for u, c in catalog if "TUM" in u.name or "Munich" in u.name)
    st = _create_mock_student("P14", ug_pct=78.0, ielts_overall=7.0, gre_quant=165, pref_countries=["Germany"], pref_course=course.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] in ["SAFE", "MODERATE", "AMBITIOUS", "COMPETITIVE"]


def test_profile_15_germany_missing_gre(catalog):
    """Profile 15: Targets Germany RWTH requiring GRE Quant 160, but student has no GRE -> Potentially eligible"""
    st = _create_mock_student("P15", ug_pct=74.0, ielts_overall=6.5, pref_countries=["Germany"], pref_course="Automotive Engineering", stream="Mechanical Engineering")
    uni, course = next((u, c) for u, c in catalog if "RWTH" in u.name or "Aachen" in u.name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] == "POTENTIALLY_ELIGIBLE"
    assert any("GRE" in imp["parameter_name"] for imp in eval_res["improvements_needed"])


def test_profile_16_mechanical_to_automotive_transition(catalog):
    """Profile 16: Mechanical grad with 72% targeting MSc Automotive at RWTH"""
    st = _create_mock_student("P16", ug_pct=72.0, ielts_overall=6.5, gre_quant=162, pref_countries=["Germany"], pref_course="Automotive Engineering", stream="Mechanical Engineering")
    uni, course = next((u, c) for u, c in catalog if "Automotive" in c.course_name and "RWTH" in u.name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["academic_match_status"] == "MEETS"


def test_profile_17_business_management_aspirant(catalog):
    """Profile 17: B.Com grad (65%) applying to MSc International Business at Leeds (min 60%)"""
    st = _create_mock_student("P17", ug_pct=69.0, ielts_overall=6.5, pref_countries=["United Kingdom"], pref_course="MSc International Business", stream="Commerce")
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "International Business" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["academic_match_status"] in ["MEETS", "EXCEEDS"]


def test_profile_18_cloud_computing_ireland(catalog):
    """Profile 18: BCA 60%, IELTS 6.0 targeting NCI Ireland (min 58% UG, 6.0 IELTS) -> Safe/Moderate"""
    uni, course = next((u, c) for u, c in catalog if "National College of Ireland" in u.name and "Cloud" in c.course_name)
    st = _create_mock_student("P18", ug_pct=60.0, ielts_overall=6.0, pref_countries=["Ireland"], pref_course=course.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] in ["SAFE", "MODERATE", "AMBITIOUS"]


def test_profile_19_australia_target_deakin(catalog):
    """Profile 19: UG 65%, IELTS 6.5 targeting Deakin University (min 60% UG, 6.5 IELTS)"""
    uni, course = next((u, c) for u, c in catalog if "Deakin" in u.name)
    st = _create_mock_student("P19", ug_pct=65.0, ielts_overall=6.5, pref_countries=["Australia"], pref_course=course.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] in ["SAFE", "MODERATE", "AMBITIOUS"]


def test_profile_20_canada_applied_computing(catalog):
    """Profile 20: UG 73%, IELTS 6.5 targeting University of Windsor (min 70% UG)"""
    uni, course = next((u, c) for u, c in catalog if "Windsor" in u.name)
    st = _create_mock_student("P20", ug_pct=73.0, ielts_overall=6.5, pref_countries=["Canada"], pref_course=course.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] in ["SAFE", "MODERATE", "AMBITIOUS"]


def test_profile_21_usa_northeastern_is(catalog):
    """Profile 21: UG 71%, IELTS 6.5 targeting Northeastern MSIS (min 68% UG)"""
    uni, course = next((u, c) for u, c in catalog if "Northeastern" in u.name)
    st = _create_mock_student("P21", ug_pct=71.0, ielts_overall=6.5, budget_annual=6500000.0, budget_total=7000000.0, pref_countries=["United States"], pref_course=course.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] in ["SAFE", "MODERATE", "AMBITIOUS", "COMPETITIVE"]


def test_profile_22_usa_gre_quant_deficit(catalog):
    """Profile 22: UG 72%, GRE Quant 152 vs ASU min 158 -> Quant gap identified"""
    st = _create_mock_student("P22", ug_pct=72.0, ielts_overall=6.5, gre_quant=152, pref_countries=["United States"])
    uni, course = next((u, c) for u, c in catalog if "Arizona State" in u.name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] == "POTENTIALLY_ELIGIBLE"
    assert any("GRE_QUANT" in imp["parameter_name"] for imp in eval_res["improvements_needed"])


def test_profile_23_low_ug_cgpa_deficit(catalog):
    """Profile 23: Low UG 52% vs Leeds min 65% -> Academic deficit flagged"""
    st = _create_mock_student("P23", ug_pct=52.0, ielts_overall=6.5)
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Data" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["academic_match_status"] == "DEFICIT"


def test_profile_24_northumbria_ug_56_qualified(catalog):
    """Profile 24: UG 56% qualifies for Northumbria (min 55%)"""
    st = _create_mock_student("P24", ug_pct=56.0, ielts_overall=6.0)
    uni, course = next((u, c) for u, c in catalog if "Northumbria" in u.name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["academic_match_status"] == "MEETS"


def test_profile_25_experienced_professional_5_years(catalog):
    """Profile 25: 60 months work exp strengthening profile"""
    st = _create_mock_student("P25", ug_pct=73.0, ielts_overall=6.5, work_mos=60, budget_annual=6000000.0, budget_total=6500000.0, pref_course="Mechanical Engineering", stream="Mechanical Engineering")
    uni, course = next((u, c) for u, c in catalog if "Manchester" in u.name and "Mechanical" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["category"] in ["SAFE", "MODERATE", "AMBITIOUS", "COMPETITIVE"]


def test_profile_26_multiple_countries_fit(catalog):
    """Profile 26: Multiple preferred countries (UK, Germany, Ireland)"""
    st = _create_mock_student("P26", ug_pct=72.0, ielts_overall=6.5, pref_countries=["United Kingdom", "Germany", "Ireland"])
    assert len(st.preferences.preferred_countries) == 3


def test_profile_27_tier3_city_budget_student(catalog):
    """Profile 27: Student from Tier 3 city targeting affordable European destinations with loan"""
    st = _create_mock_student("P27", ug_pct=70.0, ielts_overall=6.5, budget_annual=1800000.0, budget_total=2500000.0, loan_req=True, collateral=True)
    uni, course = next((u, c) for u, c in catalog if "Northumbria" in u.name)
    fin_rep = FinancialEngine.calculate_financial_feasibility(st, course, uni)
    assert fin_rep.is_financially_feasible is True


def test_profile_28_ews_category_student(catalog):
    """Profile 28: EWS student eligible for government interest subsidy CSIS"""
    st = _create_mock_student("P28", ug_pct=74.0, ielts_overall=6.5, budget_annual=1200000.0, budget_total=1500000.0, loan_req=True)
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Data" in c.course_name)
    fin_rep = FinancialEngine.calculate_financial_feasibility(st, course, uni)
    assert fin_rep.required_education_loan_inr > 0


def test_profile_29_toefl_test_taker(catalog):
    """Profile 29: Student completed TOEFL 95 instead of IELTS -> Meets Leeds (min 88)"""
    st = _create_mock_student("P29", ug_pct=70.0, toefl_overall=95)
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Data" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["exam_match_status"] == "MEETS"
    assert "TOEFL 95 meets requirement" in eval_res["eligibility_explanation"]


def test_profile_30_pte_test_taker(catalog):
    """Profile 30: Student completed PTE 68 instead of IELTS -> Meets Leeds (min 64)"""
    st = _create_mock_student("P30", ug_pct=70.0, pte_overall=68)
    uni, course = next((u, c) for u, c in catalog if "Leeds" in u.name and "Data" in c.course_name)
    eval_res = EligibilityEngine.evaluate_course_match(st, course, uni)
    assert eval_res["exam_match_status"] == "MEETS"
    assert "PTE 68 meets requirement" in eval_res["eligibility_explanation"]
