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
