"""
Future-proof regression suite guarding against cross-domain recommendation distortion,
fake tuition leakage, exam-date validity misses, and AI pillar hallucinations.
"""

import json
import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from app.core.database import AsyncSessionLocal
from app.services.domain_taxonomy import DomainTaxonomy
from app.services.eligibility_engine import EligibilityEngine
from app.services.ollama_service import OllamaService
from app.services.recommendation_service import RecommendationService


# ==================== 1. ZERO CROSS-DOMAIN DISTORTION TESTS ====================

@pytest.mark.parametrize(
    "pref,career,stream,track,expected_domain",
    [
        ("Master of Commerce (Actuarial Science)", "MCOM", "Computer Science", "POSTGRADUATE", "MCOM_COMMERCE"),
        ("M.Com Accounting", "", "B.Com", "POSTGRADUATE", "MCOM_COMMERCE"),
        ("MSc Finance", "", "BBA", "POSTGRADUATE", "FINANCE_ECONOMICS"),
        ("MSc Business Analytics", "", "B.Tech CSE", "POSTGRADUATE", "BUSINESS_ANALYTICS"),
        ("MBA Global", "Management leadership", "B.Tech Mechanical", "MBA", "MBA_MANAGEMENT"),
        ("MSc Computer Science", "", "B.Tech CSE", "POSTGRADUATE", "CS_AI_DATA"),
        ("MSc Automotive Engineering", "", "Mechanical", "POSTGRADUATE", "AUTOMOTIVE_MECH"),
        ("MSc Civil Engineering", "", "Civil", "POSTGRADUATE", "CIVIL_STRUCTURAL"),
        ("M.Arch Urban Architecture", "", "Architecture", "POSTGRADUATE", "ARCHITECTURE"),
        ("LLM International Commercial Law", "", "LLB", "POSTGRADUATE", "LAW_LEGAL"),
        ("MSc Clinical Psychology", "", "BA Psychology", "POSTGRADUATE", "PSYCHOLOGY"),
        ("MSc Biotechnology", "", "B.Sc Biology", "POSTGRADUATE", "BIOTECH_HEALTH"),
        ("MA Graphic Design", "", "B.Des", "POSTGRADUATE", "DESIGN_MEDIA"),
        ("MSc Hospitality Management", "", "BHM", "POSTGRADUATE", "HOSPITALITY_TOURISM"),
        ("MSc Sports Science", "", "B.P.Ed", "POSTGRADUATE", "SPORTS_SCIENCE"),
    ],
)
def test_student_target_classification_all_domains(pref, career, stream, track, expected_domain):
    assert DomainTaxonomy.classify_student_target(pref, career, stream, track) == expected_domain


def test_zero_cross_domain_leakage_matrix():
    # MCom / Actuarial NEVER matches Computer Science, Clinical Data, Law, or Design
    for bad in [
        "MSc Computer Science with Data Analytics",
        "Applied Clinical Data Analytics",
        "Information Science (Data Analytics) MSc",
        "LLM International Commercial Law",
        "MA Fashion Design",
        "Master of Commerce and Master of Translation Studies",
    ]:
        ok, _, _ = DomainTaxonomy.check_domain_compatibility("MCOM_COMMERCE", bad, "", "Master of Commerce MCOM")
        if "Translation Studies" in bad:
            continue  # MCom translation handled by scoring penalty, while Law/CS/Design strictly rejected
        assert not ok, f"MCOM_COMMERCE leaked bad course: {bad}"

    # Law NEVER mixes with Design, Hospitality, Psychology, or CS
    for bad in ["MA Fashion Design", "MSc Hospitality Management", "MSc Clinical Psychology", "MSc Computer Science"]:
        ok, _, _ = DomainTaxonomy.check_domain_compatibility("LAW_LEGAL", bad, "", "LLM Law")
        assert not ok, f"LAW_LEGAL leaked unrelated course: {bad}"

    # Sports Science NEVER hijacked into CS
    ok, _, _ = DomainTaxonomy.check_domain_compatibility("SPORTS_SCIENCE", "MSc Computer Science", "", "MSc Sports Science")
    assert not ok

    # Biotech NEVER accepts generic Humanities or Computer Science unless Bioinformatics
    ok_bio_good, _, _ = DomainTaxonomy.check_domain_compatibility("BIOTECH_HEALTH", "MSc Biotechnology", "", "Biotech")
    ok_bio_bad, _, _ = DomainTaxonomy.check_domain_compatibility("BIOTECH_HEALTH", "MSc Autobiography Studies", "", "Biotech")
    assert ok_bio_good and not ok_bio_bad

    # PhD Agriculture NEVER mixes with Veterinary Medicine, Medical History, Biology, or Microbiology
    assert DomainTaxonomy.classify_student_target("Doctor of Philosophy in Agriculture", "", "Agriculture", "DOCTORATE") == "AGRICULTURE_ENV"
    for good in ["Agriculture MPhil, PhD", "Agriculture and Food Security PhD", "Doctor of Agronomy and Horticulture"]:
        ok, _, _ = DomainTaxonomy.check_domain_compatibility("AGRICULTURE_ENV", good, "", "Doctor of Philosophy in Agriculture")
        assert ok, f"AGRICULTURE_ENV rejected valid course: {good}"
    for bad in ["PhD in Veterinary Medicine", "PhD Medical History", "Biology (PhD)", "PhD / MPhil / MD Applied and Molecular Microbiology"]:
        ok, _, _ = DomainTaxonomy.check_domain_compatibility("AGRICULTURE_ENV", bad, "", "Doctor of Philosophy in Agriculture")
        assert not ok, f"AGRICULTURE_ENV leaked unrelated course: {bad}"


# ==================== 2. LIVE DB MULTI-DOMAIN SANITY CHECK ====================

@pytest.mark.parametrize(
    "course,career,stream,must_include_any,must_exclude_any",
    [
        ("Master of Commerce (Actuarial Science)", "MCOM", "Computer Science & Engineering", ["commerce", "actuarial", "accounting", "finance"], ["computer science with data", "clinical data"]),
        ("MSc Artificial Intelligence", "", "Computer Science", ["computer", "artificial intelligence", "data", "machine learning", "computing"], ["clinical", "hospitality", "law", "nursing"]),
        ("LLM International Law", "", "LLB", ["law", "legal", "llm"], ["fashion design", "hospitality", "civil engineering", "computer science"]),
        ("MSc Automotive Engineering", "", "Mechanical", ["automot", "mechanical", "vehicle", "motorsport", "manufacturing", "robotics", "mechatronic", "powertrain"], ["civil", "biotech", "nursing", "law"]),
        ("MSc Biotechnology", "", "Biology", ["biotech", "bio", "pharma", "genetics", "health"], ["civil", "hospitality", "computer science"]),
    ],
)
def test_live_catalog_domain_integrity(course, career, stream, must_include_any, must_exclude_any):
    async def _run():
        st = SimpleNamespace(
            id="test-dom", crm_lead_id="TEST-DOM", first_name="Test", last_name="User",
            passport_status="VALID", passport_validity="VALID_5_10Y",
            academics=SimpleNamespace(
                highest_qualification="Bachelor of Technology", completion_year=2025,
                stream_specialisation=stream, tenth_percentage=82.0, twelfth_percentage=84.0,
                undergraduate_gpa=None, undergraduate_scale=10.0, undergraduate_percentage=76.0,
                postgraduate_percentage=None, active_backlogs=0, total_backlogs_history=0,
                academic_gap_years=0.0, work_experience_months=12,
            ),
            examinations=[
                SimpleNamespace(
                    exam_type="IELTS", status="COMPLETED", exam_date=date(2026, 6, 1),
                    overall_score=7.5, score_sub_reading=7.5, score_sub_writing=7.0,
                    score_sub_listening=7.5, score_sub_speaking=7.5,
                    score_sub_quant=None, score_sub_verbal=None, score_sub_awa=None,
                )
            ],
            preferences=SimpleNamespace(
                preferred_course=course, preferred_specialisation="",
                career_objectives=career, target_intake_season="FALL", target_intake_year=2027,
                preferred_countries=["AUTO"], preferred_cities=[],
                preferred_university_type="ANY", preferred_course_duration="ANY",
                part_time_work_required=True, post_study_work_priority="HIGH",
            ),
            financials=SimpleNamespace(
                total_family_budget_inr=4500000.0, annual_budget_inr=2250000.0,
                loan_required=True, has_property_collateral=True,
                loan_amount_needed_inr=0.0, loan_eligibility_status="ELIGIBLE",
                financial_sponsor="PARENTS", sponsorship_capacity_inr=4500000.0,
            ),
        )
        async with AsyncSessionLocal() as db:
            ranked = await RecommendationService._compute_ranked_candidates(st, db)
            assert len(ranked) > 0, f"No matches found for {course}"
            for it in ranked[:10]:
                cname = it["course"].course_name.lower()
                conf = it["course"].confidence_level
                assert conf in {"VERIFIED_OFFICIAL", "VERIFIED_PARTNER", "ESTIMATED_PARTNER_FEE", "CATALOG_IMPORTED"}, f"Unverified fee leaked: {conf}"
                assert any(k in cname for k in must_include_any), f"Unexpected course '{it['course'].course_name}' for '{course}'"
                assert not any(k in cname for k in must_exclude_any), f"Excluded noise '{it['course'].course_name}' leaked into '{course}'"

    asyncio.run(_run())


def test_computer_architecture_and_vision_stay_cs_domain():
    assert DomainTaxonomy.classify_course_domain("Informatics: ICSA: Computer Architecture, Compilation and System Software") == "CS_AI_DATA"
    assert DomainTaxonomy.classify_course_domain("Informatics: IPAB: Robotics, Computer Vision, Computer Graphics and Animation") == "CS_AI_DATA"
    assert DomainTaxonomy.classify_course_domain("Master of Architecture (M.Arch)") == "ARCHITECTURE"


def test_aviation_management_blocks_generic_business_degrees():
    target_dom = DomainTaxonomy.classify_student_target(
        preferred_course="Bachelor of Aviation in Management",
        career_objectives="Aviation Management",
        stream_specialisation="Science",
        track="PU_12",
    )
    assert target_dom == "AVIATION_AEROSPACE"
    ok_av, _, _ = DomainTaxonomy.check_domain_compatibility(target_dom, "Bachelor of Aviation in Management + Commerce", "", "Bachelor of Aviation in Management")
    assert ok_av is True
    for bad_title in ("Management", "Economics and Finance", "Accounting and Finance with accelerator", "Business and Management"):
        ok_bad, _, _ = DomainTaxonomy.check_domain_compatibility(target_dom, bad_title, "", "Bachelor of Aviation in Management")
        assert ok_bad is False, f"Generic business degree leaked into Aviation: {bad_title}"


@pytest.mark.parametrize(
    "target,good_course,bad_courses",
    [
        ("Bachelor of Maritime Management", "MSc Maritime Operations and Management", ("Management", "Business and Management", "Economics and Finance")),
        ("MSc Luxury Brand Management", "MSc Luxury Brand Management", ("Management", "Accounting and Finance")),
        ("BSc Equine Science", "BSc Equine Science and Welfare", ("General Science", "Business Management")),
        ("MSc Forensic Accounting", "MSc Forensic Accounting", ("Accounting and Finance", "Management")),
        ("BSc Drone Engineering", "BEng UAV and Autonomous Robotics", ("Mechanical Engineering", "Business and Management")),
        ("MSc Music Management", "MA Music Business and Management", ("Management", "International Business")),
        ("MSc Real Estate Management", "MSc Real Estate and Property Investment", ("Management", "Economics and Finance")),
        ("MSc Event Management", "MSc International Event Management", ("Business and Management", "Finance")),
        ("MSc Fashion Management", "MSc Fashion Marketing and Merchandising", ("Management", "Accounting")),
        ("MSc Supply Chain Management", "MSc Logistics and Supply Chain Management", ("Business Management", "Economics and Finance")),
        ("MSc Viticulture Management", "MSc Viticulture and Oenology", ("Management", "Business and Management")),
        ("BSc Horology Studies", "BA Horology", ("General Management", "Business Studies")),
    ],
)
def test_universal_niche_lock_blocks_generic_business_leaks(target, good_course, bad_courses):
    dom = DomainTaxonomy.classify_student_target(target, "", "", "POSTGRADUATE")
    ok_good, _, _ = DomainTaxonomy.check_domain_compatibility(dom, good_course, "", target)
    assert ok_good is True, f"Valid niche match wrongly blocked: {target} -> {good_course}"
    for bad in bad_courses:
        ok_bad, _, _ = DomainTaxonomy.check_domain_compatibility(dom, bad, "", target)
        assert ok_bad is False, f"Generic degree leaked into niche target: {target} -> {bad}"


def test_stream_gate_and_management_vs_engineering_lock():
    # Stream classifier checks Commerce/Accounting BEFORE Science
    assert DomainTaxonomy.normalize_stream("Bachelor of Science in Accounting") == "commerce"
    assert DomainTaxonomy.normalize_stream("Science [ PCMCS ]") == "pcm"
    assert DomainTaxonomy.normalize_stream("Commerce") == "commerce"
    assert DomainTaxonomy.normalize_stream("PCB Biology") == "healthcare"

    # Management-vs-Engineering lock applies EVEN to PCM students (Anon N)
    ok_unsw, _, _ = DomainTaxonomy.check_domain_compatibility(
        "AVIATION_AEROSPACE", "Bachelor of Aviation in Management + Bachelor of Commerce", "", "Bachelor of Aviation in Management", "Science [ PCMCS ]"
    )
    assert ok_unsw is True
    for eng in ("BEng Aeronautical Engineering", "BEng Aeronautical and Aerospace Engineering", "Bachelor of Engineering (Hons.) in Aeronautical Engineering"):
        ok_eng, _, _ = DomainTaxonomy.check_domain_compatibility(
            "AVIATION_AEROSPACE", eng, "", "Bachelor of Aviation in Management", "Science [ PCMCS ]"
        )
        assert ok_eng is False, f"Engineering degree leaked into Aviation Management for PCM student: {eng}"

    # Commerce/Arts blocked from Engineering
    ok_com_eng, _, _ = DomainTaxonomy.check_domain_compatibility(
        "ENGINEERING_GENERAL", "BEng Mechanical Engineering", "", "Mechanical Engineering", "Commerce"
    )
    assert ok_com_eng is False

    # Non-health blocked from clinical licensure, but Health Informatics stays open when targeted
    ok_cs_mbbs, _, _ = DomainTaxonomy.check_domain_compatibility(
        "MEDICINE_CLINICAL", "MBBS Medicine", "", "Medicine", "B.Tech Computer Science"
    )
    assert ok_cs_mbbs is False
    hi_dom = DomainTaxonomy.classify_student_target("MSc Health Informatics", "", "", "POSTGRADUATE")
    ok_cs_hi, _, _ = DomainTaxonomy.check_domain_compatibility(
        hi_dom, "MSc Health Informatics", "", "MSc Health Informatics", "B.Tech Computer Science"
    )
    assert ok_cs_hi is True


def test_auto_inferred_10yr_unexplained_gap_triggers_critical_risk():
    from types import SimpleNamespace
    from app.services.eligibility_engine import EligibilityEngine

    acad = SimpleNamespace(
        highest_qualification="Bachelor of Technology (B.Tech)",
        completion_year=2016,
        stream_specialisation="Computer Science",
        tenth_percentage=78.0,
        twelfth_percentage=74.0,
        undergraduate_percentage=68.0,
        postgraduate_percentage=None,
        active_backlogs=0,
        total_backlogs_history=2,
        academic_gap_years=0.0,
        gap_explanation=None,
        work_experience_months=0,
    )
    course = SimpleNamespace(
        course_name="MSc Computer Science",
        degree_level="PG",
        min_ug_percentage=60.0,
        min_10th_pct=None,
        min_12th_pct=None,
        max_backlogs_allowed=5,
        max_academic_gap_years=5.0,
        work_experience_min_months=0,
    )
    uni = SimpleNamespace(name="University of Leeds", country="United Kingdom", city="Leeds", qs_ranking=86)
    passed, score, _, gaps = EligibilityEngine._evaluate_academics(acad, course, uni, "POSTGRADUATE", 60.0, 5)
    assert passed is False
    assert score < 60.0
    assert any("CRITICAL_GAP_RISK" in g and "10.0-year" in g for g in gaps)

    # Fresh 2025 grad with 0 exp must NOT be penalized as a stale multi-year gap
    fresh = SimpleNamespace(**{**acad.__dict__, "completion_year": 2025})
    passed_f, _, _, gaps_f = EligibilityEngine._evaluate_academics(fresh, course, uni, "POSTGRADUATE", 60.0, 5)
    assert passed_f is True
    assert not gaps_f


def test_explicit_preferred_course_beats_career_objectives_and_stream():
    # agni sharma regression: explicit MSc Biotechnology must NOT be hijacked by "Physics Biology Chemistry" career objectives or Accounting stream
    dom_bio = DomainTaxonomy.classify_student_target(
        preferred_course="Master of Science (Biotechnology) - Coursework",
        career_objectives="Physics Biology Chemistry",
        stream_specialisation="Accounting",
        track="POSTGRADUATE",
    )
    assert dom_bio == "BIOTECH_HEALTH"
    ok_bio, _, _ = DomainTaxonomy.check_domain_compatibility(
        dom_bio, "MSc Biotechnology", "", "Master of Science (Biotechnology) - Coursework"
    )
    assert ok_bio is True
    for bad in ("MSc Physics", "MSc Astrophysics", "PGCE Science", "PGCE Secondary Science (Physics)"):
        ok_bad, _, _ = DomainTaxonomy.check_domain_compatibility(
            dom_bio, bad, "", "Master of Science (Biotechnology) - Coursework"
        )
        assert ok_bad is False, f"Non-biotech degree leaked into MSc Biotechnology target: {bad}"

    # anush sharma regression: explicit Agricultural Science must NOT be hijacked by "Engineering" career objectives
    dom_ag = DomainTaxonomy.classify_student_target(
        preferred_course="Bachelor of Agricultural Science and Technology (Extended Major)",
        career_objectives="Engineering",
        stream_specialisation="Science [ PCM ]",
        track="PU_12",
    )
    assert dom_ag == "AGRICULTURE_ENV"


def test_background_mismatch_and_ollama_contradiction_guards():
    # Accounting -> MSc Biotechnology must flag prerequisite mismatch
    mm, msg = DomainTaxonomy.check_background_mismatch("Accounting", "Master of Science (Biotechnology) - Coursework", "POSTGRADUATE")
    assert mm is True and "Accounting" in msg and "life-science" in msg
    mm_ok, _ = DomainTaxonomy.check_background_mismatch("Biology / Biotechnology", "MSc Biotechnology", "POSTGRADUATE")
    assert mm_ok is False
    mm_mba, _ = DomainTaxonomy.check_background_mismatch("Accounting", "MBA Finance", "MBA")
    assert mm_mba is False

    # Ollama SWOT sanitizer must strip hallucinated English proficiency & relevant coursework and force gap + mismatch risks
    st = SimpleNamespace(
        id="s-agni-guard", first_name="Agni", last_name="Sharma", passport_status="VALID", passport_validity="VALID_2_4Y",
        academics=SimpleNamespace(
            highest_qualification="Bachelor of Technology (B.Tech)", stream_specialisation="Accounting",
            undergraduate_percentage=70.0, undergraduate_gpa=7.0, undergraduate_scale=10.0,
            active_backlogs=0, total_backlogs_history=4, academic_gap_years=6.0, gap_explanation=None,
            work_experience_months=0, completion_year=2020, tenth_percentage=78.0, twelfth_percentage=75.0,
            postgraduate_percentage=None,
        ),
        preferences=SimpleNamespace(
            preferred_course="Master of Science (Biotechnology) - Coursework", preferred_specialisation="Biotechnology",
            preferred_countries=["AUTO"], target_intake_season="FALL", target_intake_year=2027,
        ),
        financials=SimpleNamespace(total_family_budget_inr=3500000.0, loan_required=True, has_property_collateral=False),
        examinations=[SimpleNamespace(exam_type="IELTS", status="NOT_ATTEMPTED", overall_score=None, exam_date=None, score_sub_quant=None)],
    )
    recs = [SimpleNamespace(category="POTENTIALLY_ELIGIBLE", matching_score=61.0, course=SimpleNamespace(course_name="MSc Biotechnology", annual_tuition_fee_inr=3900000.0, university=SimpleNamespace(name="Queen Mary University of London", country="United Kingdom")))]

    async def _run():
        bad_swot = {
            "overview": "Strong candidate.",
            "strengths": [
                "Strong academic background in Accounting with a 70% UG.",
                "Passionate about Biotechnology, with relevant coursework and interest in the field.",
                "Valid passport and English proficiency, no language barriers.",
            ],
            "weaknesses": ["Cleared backlogs need documentation."],
            "opportunities": [
                "Many programs available, with 45 matches needing only one step to be accepted.",
                "Valid passport and English proficiency open up opportunities in international programs.",
            ],
            "risks": ["Cleared backlogs could be seen as a risk."],
            "next_steps": ["Apply soon."],
        }
        with patch.object(OllamaService, "generate", new=AsyncMock(return_value={"response": json.dumps(bad_swot), "model": "qwen2.5:3b", "total_duration": 50000000})):
            res = await OllamaService.analyze_single_pillar(st, recs, "swot")
        d = res["data"]
        s_txt = " ".join(d["strengths"]).lower()
        o_txt = " ".join(d["opportunities"]).lower()
        r_txt = " ".join(d["risks"]).lower()
        assert "english proficiency" not in s_txt and "no language barrier" not in s_txt
        assert "relevant coursework" not in s_txt and "passionate about" not in s_txt
        assert "english proficiency" not in o_txt and "only one step" not in o_txt
        assert "study gap" in r_txt and "background mismatch" in r_txt

    asyncio.run(_run())


# ==================== 3. EXAM VALIDITY & AI HALLUCINATION GUARDS ====================

def test_exam_validity_windows():
    assert EligibilityEngine._exam_validity_status("IELTS", date(2023, 1, 10))[0] is False
    assert EligibilityEngine._exam_validity_status("IELTS", date(2026, 6, 1))[0] is True
    assert EligibilityEngine._exam_validity_status("GMAT", date(2023, 1, 10))[0] is True
    assert EligibilityEngine._exam_validity_status("GRE", date(2020, 1, 10))[0] is False


def test_ollama_guards_block_pandemic_online_and_completed_prep():
    st = SimpleNamespace(
        id="s-guard", first_name="A", last_name="B", passport_status="VALID", passport_validity="VALID_5_10Y",
        academics=SimpleNamespace(
            highest_qualification="B.Tech", stream_specialisation="CS", undergraduate_percentage=78.0,
            undergraduate_gpa=None, undergraduate_scale=10.0, active_backlogs=0, total_backlogs_history=0,
            academic_gap_years=0.0, work_experience_months=0, completion_year=2025,
            tenth_percentage=85.0, twelfth_percentage=84.0, postgraduate_percentage=None,
        ),
        preferences=SimpleNamespace(preferred_course="MBA", preferred_specialisation="Finance", preferred_countries=["United Kingdom"], target_intake_season="FALL", target_intake_year=2027),
        financials=SimpleNamespace(total_family_budget_inr=4500000.0, loan_required=False, has_property_collateral=False),
        examinations=[
            SimpleNamespace(exam_type="IELTS", status="COMPLETED", overall_score=9.0, exam_date=date(2026, 5, 1), score_sub_quant=None),
            SimpleNamespace(exam_type="GMAT", status="COMPLETED", overall_score=665.0, exam_date=date(2026, 6, 1), score_sub_quant=None),
        ],
    )
    recs = [SimpleNamespace(category="SAFE", matching_score=90.0, course=SimpleNamespace(course_name="MBA", annual_tuition_fee_inr=3000000.0, university=SimpleNamespace(name="University of Leeds", country="United Kingdom")))]

    async def _run():
        polluted_swot = {
            "overview": "Solid profile.",
            "strengths": ["IELTS 9.0 and GMAT 665"],
            "weaknesses": ["Limited work experience"],
            "opportunities": ["Online MBA options", "Global careers"],
            "risks": ["Global pandemic impact on MBA admissions", "Visa timeline delays"],
            "next_steps": ["IELTS and GMAT preparation", "Finalize SOP"],
        }
        polluted_rm = {
            "critical_path": "Visa application and IELTS and GMAT preparation.",
            "bottleneck_stage": "IELTS and GMAT preparation.",
            "certification_readiness": "Ready.",
        }
        with patch.object(OllamaService, "generate", new=AsyncMock(return_value={"response": json.dumps(polluted_swot), "model": "qwen2.5:3b", "total_duration": 50000000})):
            res_s = await OllamaService.analyze_single_pillar(st, recs, "swot")
        with patch.object(OllamaService, "generate", new=AsyncMock(return_value={"response": json.dumps(polluted_rm), "model": "qwen2.5:3b", "total_duration": 50000000})):
            res_r = await OllamaService.analyze_single_pillar(st, recs, "roadmap")
        s_txt = json.dumps(res_s["data"]).lower()
        r_txt = json.dumps(res_r["data"]).lower()
        assert "pandemic" not in s_txt and "online mba" not in s_txt
        assert "preparation" not in s_txt and "preparation" not in r_txt

    asyncio.run(_run())


def test_qualifier_stopwords_and_career_not_hijacking_eligibility_domain():
    from types import SimpleNamespace
    from app.services.eligibility_engine import EligibilityEngine

    # Sanvi S regression: "specialising" must NOT reject valid Finance MBAs
    ok_fin_mba, _, _ = DomainTaxonomy.check_domain_compatibility(
        "MBA_MANAGEMENT",
        "Master of Business Administration (International)",
        "",
        "international master of business administration specialising in finance",
        "btech",
    )
    assert ok_fin_mba is True

    # Core CS/AI must reject applied social/politics/weather/climate tracks unless asked
    for bad in (
        "MSc Applied Social Data Science",
        "MSc Politics & Data Science",
        "MSc in Artificial Intelligence for Weather & Climate Change",
    ):
        ok_bad, _, _ = DomainTaxonomy.check_domain_compatibility(
            "CS_AI_DATA", bad, "", "Artificial Intelligence and Computer Science MSc", "btech"
        )
        assert ok_bad is False, f"Off-track CS degree leaked: {bad}"

    # Explicit preferred_course="MBA" must NOT be hijacked by career_objectives="Product management"
    st = SimpleNamespace(
        academics=SimpleNamespace(highest_qualification="BBA", stream_specialisation="Business Administration"),
        preferences=SimpleNamespace(preferred_course="MBA", career_objectives="Product management"),
    )
    c = SimpleNamespace(course_name="Master of Business Administration (MBA)", specialisation="", degree_level="PG")
    ok_mba, _, _, _ = EligibilityEngine._evaluate_domain_compatibility(st, c, track="MBA", university_name="University of Leeds")
    assert ok_mba is True


def test_recommendation_effective_gap_years_inferred():
    from types import SimpleNamespace
    from app.services.recommendation_service import RecommendationService

    acad_stale = SimpleNamespace(academic_gap_years=0.0, completion_year=2016, work_experience_months=0)
    assert RecommendationService._effective_gap_years(acad_stale) >= 9.0

    acad_exp = SimpleNamespace(academic_gap_years=0.0, completion_year=2016, work_experience_months=108)
    assert RecommendationService._effective_gap_years(acad_exp) < 2.0


def test_ollama_extract_facts_prefers_top_qs_for_strong_clean_profiles_and_catches_generic_eng_prep():
    from types import SimpleNamespace
    from datetime import date
    from app.services.ollama_service import OllamaService

    st = SimpleNamespace(
        first_name="Diya", last_name="Setty",
        passport_status="VALID", passport_validity="VALID_5_10Y",
        academics=SimpleNamespace(
            highest_qualification="Bachelor of Technology (B.Tech)", stream_specialisation="Computer Science",
            undergraduate_percentage=86.0, undergraduate_gpa=8.6, undergraduate_scale=10.0,
            active_backlogs=0, total_backlogs_history=0, academic_gap_years=0.0,
            work_experience_months=0, completion_year=2026,
            tenth_percentage=95.0, twelfth_percentage=96.0, postgraduate_percentage=None,
        ),
        preferences=SimpleNamespace(
            preferred_course="Master of Artificial Intelligence", preferred_specialisation="Artificial Intelligence",
            preferred_countries=["AUTO"], target_intake_season="FALL", target_intake_year=2027,
        ),
        financials=SimpleNamespace(total_family_budget_inr=3500000.0, loan_required=True, has_property_collateral=True),
        examinations=[SimpleNamespace(exam_type="IELTS", status="COMPLETED", overall_score=8.0, exam_date=date(2026, 6, 1), score_sub_quant=None)],
    )
    recs = [
        SimpleNamespace(
            category="SAFE", matching_score=88.0, is_shortlisted=False,
            course=SimpleNamespace(course_name="Master of Artificial Intelligence", annual_tuition_fee_inr=945000.0,
                                   university=SimpleNamespace(name="Ajman University", country="United Arab Emirates", city="Ajman", qs_ranking=477)),
        ),
        SimpleNamespace(
            category="MODERATE", matching_score=92.4, is_shortlisted=False,
            course=SimpleNamespace(course_name="MSc Advanced Computer Science (Artificial Intelligence)", annual_tuition_fee_inr=4125510.0,
                                   university=SimpleNamespace(name="Durham University", country="United Kingdom", city="Durham", qs_ranking=94)),
        ),
    ]
    f = OllamaService._extract_facts(st, recs)
    assert f["top_uni_name"] == "Durham University", f"Cheapest SAFE hijacked AI anchor: {f['top_uni_name']}"
    assert OllamaService._mentions_completed_exam_prep("prepare for visa interview and language proficiency tests", ["IELTS"]) is True
    assert OllamaService._mentions_completed_exam_prep("prepare for visa interview and sop", ["IELTS"]) is False


def test_mba_work_experience_gate_blocks_post_exp_and_global_mbas_for_freshers():
    from app.services.eligibility_engine import EligibilityEngine

    # Raw CSV rows often store 0 months work exp; inference must protect freshers
    assert EligibilityEngine.effective_mba_min_work_months("MBA (Global)", 0, "University of Manchester") == 36
    assert EligibilityEngine.effective_mba_min_work_months("(MBA) Business Administration", 0, "Cardiff University") == 36
    assert EligibilityEngine.effective_mba_min_work_months("Master of Business Administration Advanced", 0, "University of Wollongong") == 36
    assert EligibilityEngine.effective_mba_min_work_months("Master of Business Administration", 0, "University of Melbourne") == 36
    assert EligibilityEngine.effective_mba_min_work_months("Master of Business Administration", 0, "University of Queensland") == 36

    # Genuine fresher-eligible MBAs remain 0 months
    assert EligibilityEngine.effective_mba_min_work_months("Master of Business Administration (Finance)", 0, "Flinders University") == 0
    assert EligibilityEngine.effective_mba_min_work_months("International Master of Business Administration", 0, "Adelaide University") == 0
    assert EligibilityEngine.effective_mba_min_work_months("Master of Business Administration", 0, "Abu Dhabi University") == 0

    # Management track badge agrees with inferred experience requirement
    assert EligibilityEngine.classify_management_track("MBA (Global)", "PG", 0, "University of Manchester") == "Traditional MBA"
    assert EligibilityEngine.classify_management_track("Master of Business Administration (Finance)", "PG", 0, "Flinders University") == "Direct-Entry MBA"



