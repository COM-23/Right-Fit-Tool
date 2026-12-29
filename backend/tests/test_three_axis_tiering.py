from types import SimpleNamespace
from app.services.eligibility_engine import EligibilityEngine


def _student(pct=85.0, ielts=8.0, budget=3500000.0, active_bl=0, total_bl=0):
    return SimpleNamespace(
        academics=SimpleNamespace(
            highest_qualification="B.Tech",
            completion_year=2027,
            stream_specialisation="Computer Science",
            undergraduate_percentage=pct,
            undergraduate_gpa=pct / 10.0,
            undergraduate_scale=10.0,
            active_backlogs=active_bl,
            total_backlogs_history=total_bl,
            core_cs_backlogs=0,
            last_2yr_pct=None,
            academic_status="PURSUING",
            academic_gap_years=0.0,
            gap_explanation=None,
            work_experience_months=0,
            work_experience_details=None,
        ),
        examinations=[SimpleNamespace(exam_type="IELTS", status="COMPLETED", overall_score=ielts, score_sub_reading=7.5, score_sub_writing=7.5, score_sub_listening=8.0, score_sub_speaking=8.0, score_sub_quant=None, score_sub_verbal=None, score_sub_awa=None, exam_date=None)],
        preferences=SimpleNamespace(preferred_course="Master of Artificial Intelligence", preferred_specialisation="AI", career_objectives="AI", target_intake_season="FALL", target_intake_year=2027, preferred_countries=["AUTO"], preferred_cities=[], preferred_course_duration="ANY", preferred_university_type="ANY", part_time_work_required=True, post_study_work_priority="HIGH"),
        financials=SimpleNamespace(total_family_budget_inr=budget, annual_budget_inr=budget, loan_required=True, loan_amount_needed_inr=5000000.0, has_property_collateral=True, loan_eligibility_status="ELIGIBLE"),
    )


def _course(name="MSc Artificial Intelligence", qs=250, min_pct=60.0, fee_yr="2026-27", v_stat="VERIFIED_2026_REF", fee_inr=2800000.0, dur=12, adv=None, sel_band="MID", delivery="ON_CAMPUS", visa=1, tags='["ai_ml"]'):
    return (
        SimpleNamespace(
            id="cid", course_name=name, specialisation="Artificial Intelligence", degree_level="PG", duration_months=dur,
            min_ug_percentage=min_pct, max_backlogs_allowed=5, max_academic_gap_years=10.0,
            work_experience_min_months=0, min_ielts_overall=6.5, min_ielts_subscore=6.0,
            gre_required=False, gre_policy="OPTIONAL", gre_quant_min=None, min_gre_quant=None, gre_admitted_q_avg=None,
            gre_advisory_note=adv, gmat_required=False, tuition_fee_currency="GBP",
            annual_tuition_fee=25000.0, annual_tuition_fee_inr=fee_inr, spring_tuition_fee=None,
            initial_deposit_required=2000.0, verification_status=v_stat, fee_academic_year=fee_yr,
            fee_basis="ANNUAL", delivery_mode=delivery, visa_eligible=visa, is_conversion=0,
            awarding_body_type="DEGREE_GRANTING", admission_pathways_json=None,
            max_cleared_backlogs=None, core_cs_backlog_cap=None, min_last_2yr_pct=None,
            subfield_tags=tags, priority_deadline=None, final_deadline=None,
            selectivity_band=sel_band, source_url="https://test.ac.uk/cs",
            application_deadline_fall=None, application_deadline_spring=None,
            min_toefl_overall=None, min_pte_overall=None, min_duolingo_overall=None,
            accepts_det=False, is_moi_waiver=False, accepts_any_background=False,
            is_pathway_program=False, tuition_tbd=False, intake_status="OPEN", intake_availability=["FALL"],
            application_fee_amount=None, application_fee_currency=None, app_fee_waiver_available=False,
            min_10th_pct=None, min_12th_pct=None, min_pg_pct=None, confidence_level="HIGH",
        ),
        SimpleNamespace(name="Test Univ", country="United Kingdom", city="London", qs_ranking=qs, annual_living_cost_local=12000.0, accreditations=[], campus_setting="URBAN", official_website="https://test.ac.uk"),
    )


def test_fee_freshness_does_not_demote_academic_safe():
    st = _student(pct=85.0)
    c, u = _course(qs=388, min_pct=60.0, fee_yr="2026-27", v_stat="VERIFIED_2026_REF", sel_band="MID")
    res = EligibilityEngine.evaluate_course_match(st, c, u)
    assert res["category"] == "SAFE"
    assert res["data_freshness_badge"] == "PRIOR_YEAR_2026_REF"


def test_verified_admission_risk_still_caps_at_moderate():
    st = _student(pct=85.0)
    c, u = _course(qs=275, min_pct=70.0, fee_yr="2027-28", v_stat="VERIFIED_2027", sel_band="MID", adv="India guide: 70-75%; verify 2H1 exception")
    res = EligibilityEngine.evaluate_course_match(st, c, u)
    assert res["category"] == "MODERATE"
    assert res["data_freshness_badge"] == "VERIFIED_2027"


def test_cost_invariance_qs119_two_year_equals_qs110_one_year():
    st = _student(pct=85.0, budget=3500000.0)
    c_1yr, u_1yr = _course(qs=110, min_pct=60.0, fee_inr=4000000.0, dur=12, sel_band="HIGH")
    c_2yr, u_2yr = _course(qs=119, min_pct=60.0, fee_inr=4000000.0, dur=24, sel_band="HIGH")
    u_2yr.country = "Australia"
    u_2yr.official_website = "https://test.edu.au"
    c_2yr.tuition_fee_currency = "AUD"
    c_2yr.source_url = "https://test.edu.au/cs"
    r1 = EligibilityEngine.evaluate_course_match(st, c_1yr, u_1yr)
    r2 = EligibilityEngine.evaluate_course_match(st, c_2yr, u_2yr)
    assert r1["category"] == "MODERATE"
    assert r2["category"] == "MODERATE"
    assert r1["academic_readiness_score"] == r2["academic_readiness_score"]


def test_high_backlogs_keep_top150_ambitious():
    st = _student(pct=68.0, active_bl=0, total_bl=5)
    c, u = _course(qs=130, min_pct=50.0, sel_band="HIGH")
    res = EligibilityEngine.evaluate_course_match(st, c, u)
    assert res["category"] == "AMBITIOUS"
