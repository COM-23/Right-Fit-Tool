from types import SimpleNamespace
from app.services.evaluation_snapshot import ENGINE_VERSION, build_evaluation_snapshot


def _make_rec(category, uni_name, country, course_name, fee=20000.0, curr="GBP", fee_inr=2400000.0, year="2026-27", dur=12):
    uni = SimpleNamespace(name=uni_name, country=country, city="London")
    course = SimpleNamespace(
        course_name=course_name,
        university=uni,
        visa_eligible=1,
        delivery_mode="ON_CAMPUS",
        annual_tuition_fee=fee,
        tuition_fee_currency=curr,
        annual_tuition_fee_inr=fee_inr,
        duration_months=dur,
        fee_academic_year=year,
    )
    return SimpleNamespace(category=category, course=course, missing_requirements=[])


def _make_student(ug_pct=59.0, ielts=6.0, w=5.5, married=True, p_val="VALID_1_2Y"):
    acad = SimpleNamespace(
        highest_qualification="Bachelor of Commerce (B.Com)",
        stream_specialisation="Accounting",
        undergraduate_percentage=ug_pct,
        twelfth_percentage=60.0,
        tenth_percentage=88.0,
        academic_status="COMPLETED",
        completion_year=2024,
        work_experience_months=12,
        work_experience_details="Professional",
        active_backlogs=0,
        total_backlogs_history=0,
        academic_gap_years=1.0,
        gap_explanation=None,
    )
    ex = SimpleNamespace(
        exam_type="IELTS",
        status="COMPLETED",
        overall_score=ielts,
        score_sub_listening=6.0,
        score_sub_reading=6.0,
        score_sub_writing=w,
        score_sub_speaking=6.0,
    )
    prefs = SimpleNamespace(preferred_course="Master of Business Administration (MBA)", preferred_countries=["AUTO"])
    fin = SimpleNamespace(total_family_budget_inr=2500000.0, annual_budget_inr=1750000.0, loan_required=True, has_property_collateral=True, loan_plan_details=None, loan_amount_needed_inr=0.0)
    return SimpleNamespace(
        academics=acad,
        examinations=[ex],
        preferences=prefs,
        financials=fin,
        marital_status="MARRIED" if married else "SINGLE",
        passport_status="VALID",
        passport_validity=p_val,
    )


def test_snapshot_detects_stale_assessment_and_builds_structured_alerts():
    st = _make_student()
    recs = [
        _make_rec("SAFE", "Middlesex University", "United Kingdom", "MBA", 19200.0, "GBP", 2290000.0),
        _make_rec("SAFE", "Middlesex University - Dubai", "United Arab Emirates", "MBA (General)", 84872.0, "AED", 2160000.0),
        _make_rec("POTENTIALLY_ELIGIBLE", "RMIT University", "Australia", "Master of Finance", 50880.0, "AUD", 3098000.0, dur=24),
    ]
    stale_ass = SimpleNamespace(strengths_analysis=["a", "b"], weaknesses_analysis=["c"], roadmap_analysis={"critical_path": "old"})
    deduped, snap = build_evaluation_snapshot(st, recs, stale_ass)

    assert len(deduped) == 3  # keeps UK and Dubai distinct
    assert snap["engine_version"] == ENGINE_VERSION
    assert snap["is_assessment_stale"] is True
    assert snap["tier_counts"] == {"safe": 2, "moderate": 0, "ambitious": 0, "conditional": 1, "total": 3}
    assert snap["match_badge"]["label"] == "Accessible Matches"
    assert snap["loan_benchmark"]["university_name"] != "RMIT University"  # never picks Conditional over Safe
    codes = {a["code"] for a in snap["structured_alerts"]}
    assert {"IELTS_SUBSCORE_LOW", "UG_BELOW_60", "PASSPORT_VALID_1_2Y", "MARRIED_DEPENDENT_RISK"} <= codes


def test_snapshot_marks_current_version_not_stale_and_strong_matches_when_qualified():
    st = _make_student(ug_pct=82.0, ielts=7.5, w=7.0, married=False, p_val="VALID_5_10Y")
    recs = [_make_rec("SAFE", "University of Leeds", "United Kingdom", "MBA", 30000.0, "GBP", 3600000.0, year="2027-28")]
    fresh_ass = SimpleNamespace(strengths_analysis=["a", "b", "c"], weaknesses_analysis=[], roadmap_analysis={"engine_version": ENGINE_VERSION})
    _, snap = build_evaluation_snapshot(st, recs, fresh_ass)

    assert snap["is_assessment_stale"] is False
    assert snap["match_badge"]["label"] == "Strong Matches"
    assert snap["fee_verification"] == {"verified_2027": 1, "prior_ref": 0, "total": 1}
    assert snap["structured_alerts"] == []


def test_three_year_degree_detection_and_alert():
    from app.services.evaluation_snapshot import detect_three_year_degree

    assert detect_three_year_degree("Bachelor of Computer Applications (BCA)") == "BCA"
    assert detect_three_year_degree("B.Com") == "B.Com"
    assert detect_three_year_degree("B.Sc Computer Science") == "B.Sc"
    assert detect_three_year_degree("B.Sc (Hons) Computer Science") is None
    assert detect_three_year_degree("B.Tech Computer Science") is None
    assert detect_three_year_degree("M.Sc Data Science") is None

    st = _make_student(ug_pct=78.0, ielts=8.0, w=7.5, married=False, p_val="VALID_5_10Y")
    st.academics.highest_qualification = "Bachelor of Computer Applications (BCA)"
    recs = [
        _make_rec("MODERATE", "University of Ottawa", "Canada", "MSc CS", 21329.0, "CAD", 1387001.0, dur=24),
        _make_rec("SAFE", "University of Leeds", "United Kingdom", "MSc CS", 30000.0, "GBP", 3600000.0),
    ]
    _, snap = build_evaluation_snapshot(st, recs, None)
    alerts = {a["code"]: a["text"] for a in snap["structured_alerts"]}
    assert "THREE_YEAR_DEGREE_CHECK" in alerts
    assert "BCA" in alerts["THREE_YEAR_DEGREE_CHECK"]
    assert "Canada" in alerts["THREE_YEAR_DEGREE_CHECK"]


def test_submission_window_ignores_conditional_when_direct_exists():
    from datetime import date
    from app.services.dynamic_rules import compute_submission_window

    rows = [
        {"category": "POTENTIALLY_ELIGIBLE", "final_deadline": "2027-01-15"},
        {"category": "MODERATE", "final_deadline": "2027-02-01"},
        {"category": "AMBITIOUS", "priority_deadline": "2027-02-04"},
    ]
    win = compute_submission_window(rows, as_of=date(2026, 12, 31))
    assert win["earliest_deadline"] == "2027-02-01"
    assert win["urgency"] == "NORMAL"
    assert win["is_conditional_only"] is False

    # Falls back to conditional when ALL rows are conditional
    win_cond = compute_submission_window([rows[0]], as_of=date(2026, 12, 31))
    assert win_cond["earliest_deadline"] == "2027-01-15"
    assert win_cond["urgency"] == "URGENT"
    assert win_cond["is_conditional_only"] is True


def test_loan_cap_ssot_and_testas_possible_cleaner():
    from app.services.dynamic_rules import compute_loan_cap_inr, LOAN_CAP_SECURED_YR1_INR, LOAN_CAP_UNSECURED_YR1_INR
    from app.services.domain_taxonomy import DomainTaxonomy

    assert compute_loan_cap_inr(True, True) == LOAN_CAP_SECURED_YR1_INR
    assert compute_loan_cap_inr(False, True) == LOAN_CAP_UNSECURED_YR1_INR
    assert compute_loan_cap_inr(True, False) == 0.0

    cleaned = DomainTaxonomy.clean_program_title(
        "Bachelor of Arts in Digital Product Management (TestAS waiver possible, APS required)",
        "University of Europe for Applied Sciences",
    )
    assert "TestAS" not in cleaned
    assert "APS required" not in cleaned
    assert cleaned == "Bachelor of Arts in Digital Product Management"


def test_pdf_without_roadmap_does_not_crash():
    from app.services.pdf_service import PDFService

    st = _make_student(ug_pct=78.0, ielts=7.5, w=7.0, married=False, p_val="VALID_5_10Y")
    st.first_name = "Test"
    st.last_name = "NoRoadmap"
    st.crm_lead_id = "TEST-NO-RM"
    st.academics.highest_qualification = "Bachelor of Technology (B.Tech)"
    st.academics.stream_specialisation = "Computer Science"
    st.preferences.preferred_course = "MSc Computer Science"
    st.preferences.target_intake_season = "FALL"
    st.preferences.target_intake_year = 2027
    st.preferences.post_study_work_priority = "HIGH"
    st.examinations[0].exam_date = None
    rec = _make_rec("SAFE", "University of Leeds", "United Kingdom", "MSc CS", 30000.0, "GBP", 3600000.0, year="2027-28")
    rec.missing_requirements = []
    rec.course.priority_deadline = None
    rec.course.final_deadline = None
    rec.course.fee_lock_deadline = None
    rec.course.gre_advisory_note = None
    ass = SimpleNamespace(
        approval_status="PENDING_REVIEW",
        strengths_analysis=["Strong 78.0% academic standing."],
        weaknesses_analysis=[],
        opportunities_analysis=[],
        risks_analysis=[],
        roadmap_analysis={"engine_version": ENGINE_VERSION},
        updated_at=None,
    )
    pdf_bytes = PDFService.generate_roadmap_pdf(
        student=st,
        roadmap=None,
        assessment=ass,
        approved_recommendations=[rec],
    )
    assert isinstance(pdf_bytes, bytes) and len(pdf_bytes) > 1000


def test_enforce_auth_blocks_unauthenticated_request(monkeypatch):
    import asyncio
    import pytest
    from fastapi import HTTPException
    from app.api.deps import get_current_user

    monkeypatch.setenv("ENFORCE_AUTH", "1")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(get_current_user(credentials=None, db=None))
    assert exc.value.status_code == 401



