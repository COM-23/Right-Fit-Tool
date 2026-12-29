"""
Mandatory regression suite for the 7-stage deterministic Right Fit pipeline
and Jonathan Sam's benchmark profile (68% B.Tech CS, 2 cleared core CS backlogs,
12 mo exp, GRE Q153/V147, TOEFL 110).
"""

import json
import sqlite3
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services.eligibility_engine import EligibilityEngine
from app.services.visa_floors import COUNTRY_VISA_FLOORS, get_visa_floor_annual_local

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_DB = REPO_ROOT / "rightfit.db"


def _jonathan_sam(
    core_cs_backlogs: int = 2,
    total_budget_inr: float = 2500000.0,
    annual_budget_inr: float = 1750000.0,
    gre_quant: int = 153,
):
    acad = SimpleNamespace(
        highest_qualification="Bachelor of Technology (B.Tech)",
        completion_year=2025,
        stream_specialisation="Computer Science",
        tenth_percentage=88.0,
        twelfth_percentage=76.0,
        undergraduate_gpa=6.8,
        undergraduate_scale=10.0,
        undergraduate_percentage=68.0,
        postgraduate_gpa=None,
        postgraduate_percentage=None,
        active_backlogs=0,
        total_backlogs_history=2,
        core_cs_backlogs=core_cs_backlogs,
        last_2yr_pct=68.0,
        academic_gap_years=0.0,
        gap_explanation=None,
        work_experience_months=12,
        work_experience_details="12m software role",
    )
    exams = [
        SimpleNamespace(
            exam_type="TOEFL", status="COMPLETED", exam_date=date(2026, 12, 15),
            overall_score=110.0, score_sub_reading=28.0, score_sub_writing=28.0,
            score_sub_listening=27.0, score_sub_speaking=27.0,
            score_sub_quant=None, score_sub_verbal=None, score_sub_awa=None,
        ),
        SimpleNamespace(
            exam_type="GRE", status="COMPLETED", exam_date=date(2026, 12, 1),
            overall_score=float(gre_quant + 147), score_sub_reading=None, score_sub_writing=None,
            score_sub_listening=None, score_sub_speaking=None,
            score_sub_quant=gre_quant, score_sub_verbal=147, score_sub_awa=3.5,
        ),
    ]
    prefs = SimpleNamespace(
        preferred_course="MSc Computer Science / Artificial Intelligence",
        preferred_specialisation="Artificial Intelligence",
        career_objectives="AI and Machine Learning Engineer",
        target_intake_season="FALL",
        target_intake_year=2027,
        preferred_countries=["AUTO"],
        preferred_cities=[],
        preferred_university_type="ANY",
        preferred_course_duration="ANY",
        part_time_work_required=True,
        post_study_work_priority="HIGH",
    )
    fin = SimpleNamespace(
        total_family_budget_inr=total_budget_inr,
        annual_budget_inr=annual_budget_inr,
        loan_required=True,
        loan_amount_needed_inr=0.0,
        loan_eligibility_status="PRE_APPROVED",
        financial_sponsor="MIXED",
        sponsorship_capacity_inr=0.0,
        has_property_collateral=True,
        is_orphan_applicant=False,
        student_co_applicant_status="PARENTS_AVAILABLE",
        is_currently_salaried=False,
        monthly_salary_inr=0.0,
    )
    return SimpleNamespace(
        id="jonathan-sam-test",
        crm_lead_id="LO-2027-6103",
        first_name="Jonathan",
        last_name="Sam",
        passport_status="VALID",
        passport_validity="VALID_5_10Y",
        academics=acad,
        examinations=exams,
        preferences=prefs,
        financials=fin,
    )


def _fetch_course(uni_like: str, course_like: str, country: str | None = None):
    con = sqlite3.connect(str(MAIN_DB))
    con.row_factory = sqlite3.Row
    try:
        sql = """
            SELECT c.*, u.name AS u_name, u.country AS u_country, u.city AS u_city,
                   u.qs_ranking AS u_qs, u.official_website AS u_site,
                   u.accreditations AS u_acc, u.campus_setting AS u_campus,
                   u.annual_accommodation_local AS u_acc_local,
                   u.accommodation_currency AS u_acc_curr
            FROM courses c JOIN universities u ON c.university_id = u.id
            WHERE lower(u.name) LIKE ? AND lower(c.course_name) LIKE ?
        """
        params = [uni_like.lower(), course_like.lower()]
        if country:
            sql += " AND lower(u.country) = ?"
            params.append(country.lower())
        sql += " LIMIT 1"
        row = con.execute(sql, params).fetchone()
        assert row is not None, f"Row not found in rightfit.db: {uni_like} / {course_like}"
        d = dict(row)
        uni = SimpleNamespace(
            name=d["u_name"], country=d["u_country"], city=d["u_city"],
            qs_ranking=d["u_qs"], official_website=d["u_site"],
            accreditations=json.loads(d["u_acc"]) if isinstance(d["u_acc"], str) and d["u_acc"] else [],
            campus_setting=d["u_campus"],
            annual_accommodation_local=d["u_acc_local"],
            accommodation_currency=d["u_acc_curr"],
        )
        course = SimpleNamespace(**{k: v for k, v in d.items() if not k.startswith("u_")}, university=uni)
        return course, uni
    finally:
        con.close()


def _mk_pair(uni_name, country, city, course_name, fee, curr, dur=12, **kw):
    uni = SimpleNamespace(
        name=uni_name, country=country, city=city, qs_ranking=kw.pop("qs_ranking", 300),
        official_website=kw.pop("official_website", "https://example.edu"),
        accreditations=[], campus_setting="URBAN",
        annual_accommodation_local=None, accommodation_currency=None,
    )
    defaults = dict(
        id="test-c", course_name=course_name, degree_level="POSTGRADUATE",
        specialisation="", duration_months=dur, tuition_fee_currency=curr,
        annual_tuition_fee=fee, annual_tuition_fee_inr=fee * 90.0, spring_tuition_fee=None,
        initial_deposit_required=0.0, min_ug_percentage=60.0, min_ielts_overall=6.5,
        min_ielts_subscore=6.0, min_toefl_overall=90, min_pte_overall=59,
        min_duolingo_overall=120, accepts_det=False, is_moi_waiver=False,
        gre_required=False, min_gre_quant=None, gmat_required=False,
        max_backlogs_allowed=10, max_academic_gap_years=5.0, work_experience_min_months=0,
        accepts_any_background=False, is_pathway_program=False, tuition_tbd=False,
        application_deadline_fall=None, application_deadline_spring=None,
        intake_availability=["FALL"], intake_status="OPEN",
        source_url="https://example.edu/course", confidence_level="VERIFIED_OFFICIAL",
        verification_status="VERIFIED_2027", is_conversion=0,
        awarding_body_type="DEGREE_GRANTING", subfield_tags=["ai_ml", "core_cs"],
        admission_pathways_json=None, max_cleared_backlogs=None, core_cs_backlog_cap=None,
        min_last_2yr_pct=None, min_ug_gpa_4=None, gre_policy="OPTIONAL",
        gre_quant_min=None, gre_verbal_min=None, gre_awa_min=None,
        fee_academic_year="2027-28", fee_basis="ANNUAL",
        priority_deadline=None, final_deadline=None, selectivity_band="MID",
        university=uni,
    )
    defaults.update(kw)
    return SimpleNamespace(**defaults), uni


def test_windsor_mac_rejected_on_core_cs_backlog_cap():
    course, uni = _fetch_course("%university of windsor%", "%master of applied computing%", "Canada")
    res = EligibilityEngine.evaluate_course_match(_jonathan_sam(core_cs_backlogs=2), course, uni)
    assert res["category"] == "INELIGIBLE", res["missing_requirements"]
    assert any("backlog" in m.lower() or "cap" in m.lower() for m in res["missing_requirements"])


def test_uk_conversion_msc_cs_excluded_for_cs_grad():
    stu = _jonathan_sam()
    for uni_pat, c_pat in [
        ("%university of bath%", "computer science msc"),
        ("%newcastle university%", "msc computer science"),
    ]:
        course, uni = _fetch_course(uni_pat, c_pat, "United Kingdom")
        res = EligibilityEngine.evaluate_course_match(stu, course, uni)
        assert res["category"] == "INELIGIBLE", f"{uni.name}: {res['category']}"
        assert any("conversion" in m.lower() for m in res["missing_requirements"])
    # Also Exeter conversion title
    c_ex, u_ex = _mk_pair(
        "University of Exeter", "United Kingdom", "Exeter", "Computer Science (1 Year)",
        30100, "GBP", is_conversion=1, qs_ranking=136,
        official_website="https://www.exeter.ac.uk", source_url="https://www.exeter.ac.uk/msc-cs",
    )
    res_ex = EligibilityEngine.evaluate_course_match(stu, c_ex, u_ex)
    assert res_ex["category"] == "INELIGIBLE"


def test_memphis_ms_cs_eligible_with_q153():
    course, uni = _fetch_course("%university of memphis%", "%m.s. in computer science%", "United States")
    res = EligibilityEngine.evaluate_course_match(_jonathan_sam(gre_quant=153), course, uni)
    assert res["category"] in {"SAFE", "MODERATE", "AMBITIOUS"}, res["missing_requirements"]
    assert not res["is_conditional"]
    assert "GRE Quant 153 meets requirement of 153" in res["eligibility_explanation"]


def test_missouri_st_conditional_deficit_2_not_7():
    course, uni = _fetch_course("%missouri university of science%", "%m.s. in computer science%", "United States")
    res = EligibilityEngine.evaluate_course_match(_jonathan_sam(gre_quant=153), course, uni)
    assert res["category"] == "POTENTIALLY_ELIGIBLE"
    assert res["is_conditional"] is True
    assert any("deficit: 2" in m for m in res["missing_requirements"]), res["missing_requirements"]
    assert not any("160" in m for m in res["missing_requirements"])


def test_tu_dublin_matches_pathway_1_without_24mo_exp():
    course, uni = _fetch_course("%technological university dublin%", "%advanced software development%", "Ireland")
    res = EligibilityEngine.evaluate_course_match(_jonathan_sam(), course, uni)
    assert res["category"] in {"SAFE", "MODERATE", "AMBITIOUS"}, res["missing_requirements"]
    assert "Matched admission pathway" in res["eligibility_explanation"]
    # TOTAL_PROGRAM EUR 21,750 over 18m must convert to ANNUAL EUR 14,500
    assert abs(res["annual_tuition_fee_local"] - 14500.0) < 1.0


def test_wpi_and_suny_buffalo_gre_optional_and_priority_closed():
    stu = _jonathan_sam(gre_quant=153)
    c_wpi, u_wpi = _fetch_course("%worcester polytechnic%", "%computer science%", "United States")
    r_wpi = EligibilityEngine.evaluate_course_match(stu, c_wpi, u_wpi)
    assert "DO_NOT_SUBMIT_GRE" in r_wpi["eligibility_explanation"]

    c_ub, u_ub = _fetch_course("%new york at buffalo%", "%m.s. in computer science and engineering%", "United States")
    r_ub = EligibilityEngine.evaluate_course_match(stu, c_ub, u_ub)
    assert "DO_NOT_SUBMIT_GRE" in r_ub["eligibility_explanation"]
    assert r_ub["deadline_status"] == "PRIORITY_CLOSED"
    assert "PRIORITY_CLOSED" in r_ub["eligibility_explanation"]


def test_uottawa_borderline_68_vs_70_flagged():
    c_ott, u_ott = _mk_pair(
        "University of Ottawa", "Canada", "Ottawa", "MCS Applied AI",
        24000, "CAD", dur=24, min_ug_percentage=70.0, min_last_2yr_pct=70.0,
        qs_ranking=189, official_website="https://www.uottawa.ca",
        source_url="https://www.uottawa.ca/mcs", fee_basis="ANNUAL",
    )
    res = EligibilityEngine.evaluate_course_match(_jonathan_sam(), c_ott, u_ott)
    assert res["category"] == "POTENTIALLY_ELIGIBLE"
    assert res["is_conditional"] is True
    assert res["yr1_total_inr"] > 0 and res["full_course_total_inr"] > res["yr1_total_inr"]


def test_subfield_and_franchise_exclusions():
    stu = _jonathan_sam()
    c_pol, u_pol = _mk_pair(
        "Media University", "Germany", "Berlin", "MA AI & Societies",
        12000, "EUR", subfield_tags=["policy"], official_website="https://example.de",
        source_url="https://example.de/ma-ai",
    )
    assert EligibilityEngine.evaluate_course_match(stu, c_pol, u_pol)["category"] == "INELIGIBLE"

    c_dev, u_dev = _fetch_course("%atlantic technological%", "%devops%", "Ireland")
    assert EligibilityEngine.evaluate_course_match(stu, c_dev, u_dev)["category"] == "INELIGIBLE"

    c_bsbi, u_bsbi = _mk_pair(
        "Berlin School of Business and Innovation (BSBI)", "Germany", "Berlin",
        "MSc Artificial Intelligence", 12000, "EUR",
        awarding_body_type="PARTNER_FRANCHISE", official_website="https://example.de",
        source_url="https://example.de/bsbi",
    )
    assert EligibilityEngine.evaluate_course_match(stu, c_bsbi, u_bsbi)["category"] == "INELIGIBLE"
    assert EligibilityEngine.evaluate_course_match(stu, c_bsbi, u_bsbi, opt_in_franchise=True)["category"] != "INELIGIBLE"


def test_loan_labels_and_24m_cost_math():
    c_de, u_de = _mk_pair(
        "TU Munich", "Germany", "Munich", "MSc Artificial Intelligence",
        0.0, "EUR", dur=24, qs_ranking=28,
        official_website="https://www.tum.de", source_url="https://www.tum.de/msc-ai",
    )
    res_self = EligibilityEngine.evaluate_course_match(_jonathan_sam(total_budget_inr=3200000.0), c_de, u_de)
    assert res_self["yr1_total_inr"] > 0
    assert res_self["full_course_total_inr"] == res_self["yr1_total_inr"] * 2
    assert res_self["loan_label"] == "WITHIN_SELF_BUDGET"

    res_buf = EligibilityEngine.evaluate_course_match(_jonathan_sam(total_budget_inr=res_self["full_course_total_inr"] - 50000.0), c_de, u_de)
    assert res_buf["loan_label"] == "SELF_BUDGET_BUFFER"


def test_dec_2026_visa_floors_and_toefl_2026_scale():
    assert get_visa_floor_annual_local("United Kingdom", "London") == 14130.0
    assert get_visa_floor_annual_local("United Kingdom", "Manchester") == 10827.0
    assert get_visa_floor_annual_local("Canada", "Toronto") == 23448.0
    assert get_visa_floor_annual_local("Australia", "Sydney") == 29710.0
    assert get_visa_floor_annual_local("Germany", "Berlin") == 11904.0
    assert get_visa_floor_annual_local("Ireland", "Dublin") == 10000.0
    assert COUNTRY_VISA_FLOORS["Ireland"]["upfront_tuition_min_local"] == 6000.0

    assert EligibilityEngine.toefl_120_to_band_2026(110) == 5.5
    assert EligibilityEngine.toefl_120_to_band_2026(100) == 5.0
    assert EligibilityEngine.toefl_120_to_band_2026(90) == 4.5
    assert EligibilityEngine.toefl_120_to_band_2026(80) == 4.0

    # Exam validity checked against intake start date (Sep 2027)
    valid, exp_msg, _ = EligibilityEngine._exam_validity_status("TOEFL", date(2025, 6, 1), reference_date=date(2027, 9, 1))
    assert not valid and "before intake start" in exp_msg
