from types import SimpleNamespace
from app.services.eligibility_engine import EligibilityEngine


def _make_course(**overrides):
    base = dict(
        id="c1",
        course_name="MSc Computer Science",
        degree_level="PG",
        duration_months=12,
        min_ug_percentage=60.0,
        max_backlogs_allowed=5,
        max_academic_gap_years=10.0,
        work_experience_min_months=0,
        min_ielts_overall=6.5,
        min_ielts_subscore=6.0,
        gre_required=False,
        gre_policy="OPTIONAL",
        gre_quant_min=None,
        gre_admitted_q_avg=None,
        gre_advisory_note=None,
        gmat_required=False,
        tuition_fee_currency="GBP",
        annual_tuition_fee=25000.0,
        annual_tuition_fee_inr=3000000.0,
        verification_status="VERIFIED_2027",
        fee_academic_year="2027-28",
        delivery_mode="ON_CAMPUS",
        visa_eligible=1,
        is_conversion=0,
        awarding_body_type="DEGREE_GRANTING",
        admission_pathways_json=None,
        max_cleared_backlogs=None,
        core_cs_backlog_cap=None,
        min_last_2yr_pct=None,
        subfield_tags='["core_cs"]',
        priority_deadline=None,
        final_deadline=None,
        selectivity_band="ACCESSIBLE",
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def _make_uni(**overrides):
    base = dict(name="Test University", country="United Kingdom", qs_ranking=350, annual_living_cost_local=12000.0)
    base.update(overrides)
    return SimpleNamespace(**base)


def _make_acad(**overrides):
    base = dict(
        highest_qualification="B.Tech",
        completion_year=2027,
        stream_specialisation="Computer Science",
        undergraduate_percentage=80.0,
        undergraduate_gpa=8.0,
        undergraduate_scale=10.0,
        active_backlogs=0,
        total_backlogs_history=0,
        core_cs_backlogs=0,
        last_2yr_pct=None,
        academic_status=None,
        academic_gap_years=0.0,
        gap_explanation=None,
        work_experience_months=0,
        work_experience_details=None,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def test_resolve_academic_status_priority():
    assert EligibilityEngine.resolve_academic_status(_make_acad(academic_status="PURSUING", completion_year=2026)) == "PURSUING"
    assert EligibilityEngine.resolve_academic_status(_make_acad(academic_status="COMPLETED", completion_year=2028)) == "COMPLETED"
    assert EligibilityEngine.resolve_academic_status(_make_acad(work_experience_details="UG: Pursuing", completion_year=2026)) == "PURSUING"
    assert EligibilityEngine.resolve_academic_status(_make_acad(completion_year=2027)) == "PURSUING"
    assert EligibilityEngine.resolve_academic_status(_make_acad(completion_year=2025)) == "COMPLETED"


def test_pursuing_grad_after_intake_blocked():
    acad = _make_acad(academic_status="PURSUING", completion_year=2028)
    prefs = SimpleNamespace(target_intake_season="FALL", target_intake_year=2027)
    passed, score, notes, gaps = EligibilityEngine._evaluate_academics(
        acad, _make_course(), _make_uni(), track="POSTGRADUATE", preferences=prefs
    )
    assert not passed
    assert any("GRAD_AFTER_INTAKE" in g for g in gaps)


def test_pursuing_spring_same_year_flagged_conditional():
    acad = _make_acad(academic_status="PURSUING", completion_year=2027)
    prefs = SimpleNamespace(target_intake_season="SPRING", target_intake_year=2027)
    passed, score, notes, gaps = EligibilityEngine._evaluate_academics(
        acad, _make_course(), _make_uni(), track="POSTGRADUATE", preferences=prefs
    )
    assert not passed
    assert any("FINAL_YEAR_SPRING_RISK" in g for g in gaps)


def test_pursuing_fall_same_year_passes_with_conditional_offer_note():
    acad = _make_acad(academic_status="PURSUING", completion_year=2027)
    prefs = SimpleNamespace(target_intake_season="FALL", target_intake_year=2027)
    passed, score, notes, gaps = EligibilityEngine._evaluate_academics(
        acad, _make_course(), _make_uni(), track="POSTGRADUATE", preferences=prefs
    )
    assert passed
    assert "Conditional Offer basis" in notes
    assert not gaps


def test_pursuing_pregrad_work_exp_does_not_satisfy_postgrad_mba():
    acad = _make_acad(academic_status="PURSUING", completion_year=2027, work_experience_months=24)
    prefs = SimpleNamespace(target_intake_season="FALL", target_intake_year=2027)
    course = _make_course(course_name="Master of Business Administration (MBA)", work_experience_min_months=24)
    passed, score, notes, gaps = EligibilityEngine._evaluate_academics(
        acad, course, _make_uni(), track="MBA", preferences=prefs
    )
    assert not passed
    assert any("current degree still in progress" in g.lower() for g in gaps)


def test_completed_passed_out_unconditional_and_counts_gap():
    acad_clean = _make_acad(academic_status="COMPLETED", completion_year=2026)
    prefs = SimpleNamespace(target_intake_season="FALL", target_intake_year=2027)
    passed, score, notes, gaps = EligibilityEngine._evaluate_academics(
        acad_clean, _make_course(), _make_uni(), track="POSTGRADUATE", preferences=prefs
    )
    assert passed
    assert "Passed Out" in notes and "Unconditional Offer" in notes

    acad_gap = _make_acad(academic_status="COMPLETED", completion_year=2021, work_experience_months=0)
    passed2, _, _, gaps2 = EligibilityEngine._evaluate_academics(
        acad_gap, _make_course(), _make_uni(), track="POSTGRADUATE", preferences=prefs
    )
    assert not passed2
    assert any("CRITICAL_GAP_RISK" in g for g in gaps2)
