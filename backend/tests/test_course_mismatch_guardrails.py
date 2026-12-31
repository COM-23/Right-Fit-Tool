from types import SimpleNamespace

import pytest

from app.services.domain_taxonomy import DomainTaxonomy
from app.services.eligibility_engine import EligibilityEngine


def _make_student(
    qual="Bachelor of Business Administration (BBA)",
    stream="Finance",
    pct=82.5,
    work_exp_mo=12,
    target="International Business",
    career="Business Management",
    ielts=8.0,
    budget=2500000.0,
    status="COMPLETED",
):
    return SimpleNamespace(
        academics=SimpleNamespace(
            highest_qualification=qual,
            completion_year=2025 if status == "COMPLETED" else 2027,
            stream_specialisation=stream,
            undergraduate_percentage=pct,
            undergraduate_gpa=pct / 10.0,
            undergraduate_scale=10.0,
            active_backlogs=0,
            total_backlogs_history=0,
            core_cs_backlogs=0,
            last_2yr_pct=None,
            academic_status=status,
            academic_gap_years=0.0,
            gap_explanation=None,
            work_experience_months=work_exp_mo,
            work_experience_details=None,
        ),
        examinations=[
            SimpleNamespace(
                exam_type="IELTS",
                status="COMPLETED",
                overall_score=ielts,
                score_sub_reading=8.0,
                score_sub_writing=7.5,
                score_sub_listening=8.5,
                score_sub_speaking=8.0,
                score_sub_quant=None,
                score_sub_verbal=None,
                score_sub_awa=None,
                exam_date=None,
            )
        ],
        preferences=SimpleNamespace(
            preferred_course=target,
            preferred_specialisation="",
            career_objectives=career,
            target_intake_season="FALL",
            target_intake_year=2027,
            preferred_countries=["AUTO"],
            preferred_cities=[],
            preferred_course_duration="ANY",
            preferred_university_type="ANY",
            part_time_work_required=True,
            post_study_work_priority="HIGH",
        ),
        financials=SimpleNamespace(
            total_family_budget_inr=budget,
            annual_budget_inr=budget,
            loan_required=True,
            loan_amount_needed_inr=0.0,
            has_property_collateral=True,
            loan_eligibility_status="ELIGIBLE",
        ),
    )


def _make_course(
    name,
    uni_name="Test University",
    country="United Kingdom",
    is_conversion=0,
    spec="",
    tags=None,
    fee_inr=2500000.0,
    fee_curr="GBP",
    fee_amt=22000.0,
    source_url="https://test.ac.uk/pg",
    qs=220,
):
    c = SimpleNamespace(
        id="cid",
        course_name=name,
        specialisation=spec,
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
        min_gre_quant=None,
        gre_admitted_q_avg=None,
        gre_advisory_note=None,
        gmat_required=False,
        tuition_fee_currency=fee_curr,
        annual_tuition_fee=fee_amt,
        annual_tuition_fee_inr=fee_inr,
        spring_tuition_fee=None,
        initial_deposit_required=2000.0,
        verification_status="VERIFIED_2026_REF",
        fee_academic_year="2026-27",
        fee_basis="ANNUAL",
        delivery_mode="ON_CAMPUS",
        visa_eligible=1,
        is_conversion=is_conversion,
        awarding_body_type="DEGREE_GRANTING",
        admission_pathways_json=None,
        max_cleared_backlogs=None,
        core_cs_backlog_cap=None,
        min_last_2yr_pct=None,
        subfield_tags=tags,
        priority_deadline=None,
        final_deadline=None,
        selectivity_band="MID",
        source_url=source_url,
        application_deadline_fall=None,
        application_deadline_spring=None,
        min_toefl_overall=None,
        min_pte_overall=None,
        min_duolingo_overall=None,
        accepts_det=False,
        is_moi_waiver=False,
        accepts_any_background=False,
        is_pathway_program=False,
        tuition_tbd=False,
        intake_status="OPEN",
        intake_availability=["FALL"],
        application_fee_amount=None,
        application_fee_currency=None,
        app_fee_waiver_available=False,
        min_10th_pct=None,
        min_12th_pct=None,
        min_pg_pct=None,
        confidence_level="HIGH",
    )
    u = SimpleNamespace(
        name=uni_name,
        country=country,
        city="London",
        qs_ranking=qs,
        annual_living_cost_local=12000.0,
        accreditations=[],
        campus_setting="URBAN",
        official_website="https://test.ac.uk",
    )
    c.university = u
    return c, u


@pytest.mark.parametrize(
    "bad_course,uni_name,country,is_conv",
    [
        ("Hdip Business Studies", "University of Galway", "Ireland", 0),
        ("Higher Diploma in International Business", "Test College", "Ireland", 0),
        ("Master in Business Administration (MBA) in Sustainable Innovation (Optional Co-op) - Weekend Classes", "University of Victoria", "Canada", 0),
        ("Executive M.S. in Construction Management", "University of Miami", "United States", 0),
        ("M.S. in Construction Management", "Colorado State University", "United States", 0),
        ("Master of Marine Management (MMM)", "Dalhousie University", "Canada", 0),
        ("MSc Sports Management", "Loughborough University", "United Kingdom", 0),
        ("MSc Hospitality and Tourism Management", "University of Surrey", "United Kingdom", 0),
        ("MSc International Financial Management (Conversion)", "Queen Mary, University of London", "United Kingdom", 1),
        ("M.S. in Digital Marketing and Media", "Yeshiva University", "United States", 0),
        ("Master of Business in Marketing", "Deakin University", "Australia", 0),
        ("M.S. in Project Management", "Northeastern University", "United States", 0),
        ("MSc Business Analytics", "University of Limerick", "Ireland", 0),
        ("MSc in Business Analytics and AI for Management", "Trinity College Dublin", "Ireland", 0),
        ("Master of Financial Management", "Australian National University", "Australia", 0),
        ("Master of Business, Entrepreneurship and Technology", "University of Waterloo", "Canada", 0),
        ("Professional Science Master's (PSM) in Zoo, Aquarium, and Animal Shelter Management", "Colorado State University", "United States", 0),
        ("Master of Resource & Environmental Management (MREM)", "Dalhousie University", "Canada", 0),
        ("M.S. in Management of Technology", "University of Miami (College of Engineering)", "United States", 0),
        ("M.S. in Product Management - Product Innovation Management", "Northeastern University", "United States", 0),
        ("Master of Science in Entrepreneurship and Innovation", "Trinity College Dublin", "Ireland", 0),
        ("M.S. in Extended Realities (D'Amore-McKim School of Business) (Boston, Massachusetts)", "Northeastern University", "United States", 0),
        ("M.S. in Quantum Business Systems", "Example University", "United States", 0),
    ],
)
def test_rahul_intl_biz_blocks_mismatches(bad_course, uni_name, country, is_conv):
    st = _make_student()
    c, u = _make_course(bad_course, uni_name=uni_name, country=country, is_conversion=is_conv)
    ok, _, reason, _ = EligibilityEngine._evaluate_domain_compatibility(st, c, track="POSTGRADUATE", university_name=uni_name)
    assert not ok, f"Expected '{bad_course}' to be blocked, got ok=True ({reason})"


@pytest.mark.parametrize(
    "good_course,uni_name,country",
    [
        ("MSc International Business", "University of Glasgow", "United Kingdom"),
        ("Master of International Business", "University of Melbourne", "Australia"),
        ("MSc International Business and Strategy", "University of Bristol", "United Kingdom"),
        ("MSc International Management", "University of Galway", "Ireland"),
        ("MSc Development and International Business", "Queen Mary, University of London", "United Kingdom"),
        ("MSc International Sustainable Business", "University College Cork", "Ireland"),
        ("Master of Global Business", "University of Victoria", "Canada"),
        ("MSc in Quantitative Economics for International Business and Management", "Dublin City University", "Ireland"),
    ],
)
def test_rahul_intl_biz_keeps_valid_courses(good_course, uni_name, country):
    st = _make_student()
    c, u = _make_course(good_course, uni_name=uni_name, country=country)
    ok, _, reason, _ = EligibilityEngine._evaluate_domain_compatibility(st, c, track="POSTGRADUATE", university_name=uni_name)
    assert ok, f"Expected '{good_course}' to pass, got blocked: {reason}"


def test_explicit_sector_request_is_still_allowed():
    st_const = _make_student(qual="B.Tech", stream="Civil Engineering", target="Construction Management", career="Construction")
    c_const, _ = _make_course("M.S. in Construction Management", uni_name="Colorado State University", country="United States", fee_curr="USD", fee_amt=33000.0)
    ok, _, reason, _ = EligibilityEngine._evaluate_domain_compatibility(st_const, c_const, track="POSTGRADUATE", university_name="Colorado State University")
    assert ok, f"Explicit Construction Management request should pass, got: {reason}"

    st_marine = _make_student(qual="B.Sc", stream="Marine Biology", target="Marine Management", career="Marine Conservation")
    c_marine, _ = _make_course("Master of Marine Management (MMM)", uni_name="Dalhousie University", country="Canada", fee_curr="CAD", fee_amt=32000.0)
    ok2, _, reason2, _ = EligibilityEngine._evaluate_domain_compatibility(st_marine, c_marine, track="POSTGRADUATE", university_name="Dalhousie University")
    assert ok2, f"Explicit Marine Management request should pass, got: {reason2}"


def test_cs_ai_diya_non_regression():
    st = _make_student(
        qual="Bachelor of Technology (B.Tech)",
        stream="Computer Science",
        pct=85.0,
        work_exp_mo=0,
        target="Master of Machine Learning and Computer Vision",
        career="Computer Science",
        status="PURSUING",
    )
    c_align, _ = _make_course("M.S. in Computer Science (Align)", uni_name="Northeastern University", country="United States", is_conversion=1)
    ok_align, _, _, _ = EligibilityEngine._evaluate_domain_compatibility(st, c_align, track="POSTGRADUATE", university_name="Northeastern University")
    assert not ok_align

    c_ai_sci, _ = _make_course("MSc Artificial Intelligence for Science", uni_name="University of Sheffield", country="United Kingdom", is_conversion=1)
    ok_sci, _, _, _ = EligibilityEngine._evaluate_domain_compatibility(st, c_ai_sci, track="POSTGRADUATE", university_name="University of Sheffield")
    assert not ok_sci

    c_tcd, _ = _make_course("MSc Computer Science - Intelligent Systems", uni_name="Trinity College Dublin", country="Ireland", is_conversion=0, tags='["ai_ml","core_cs"]')
    ok_tcd, _, r_tcd, _ = EligibilityEngine._evaluate_domain_compatibility(st, c_tcd, track="POSTGRADUATE", university_name="Trinity College Dublin")
    assert ok_tcd, f"TCD Intelligent Systems should pass: {r_tcd}"


def test_domain_taxonomy_intl_biz_firewall_direct():
    ok, _, msg = DomainTaxonomy.check_domain_compatibility(
        student_domain="MBA_MANAGEMENT",
        course_name="M.S. in Construction Management",
        specialisation="",
        target_signal="international business",
        student_stream="finance",
    )
    assert not ok and "Construction" in msg

    ok2, _, msg2 = DomainTaxonomy.check_domain_compatibility(
        student_domain="MBA_MANAGEMENT",
        course_name="MSc Business Analytics",
        specialisation="",
        target_signal="international business",
        student_stream="finance",
    )
    assert not ok2 and "Sub-Specialty Mismatch" in msg2


def test_executive_allowed_with_36_plus_months_exp():
    st_sr = _make_student(work_exp_mo=48, target="MBA", career="Leadership")
    c_exec, _ = _make_course("Executive MBA", uni_name="Test Business School", country="United Kingdom")
    ok, _, reason, _ = EligibilityEngine._evaluate_domain_compatibility(st_sr, c_exec, track="MBA", university_name="Test Business School")
    assert ok, f"Senior candidate (48 mo exp) should not hit Executive <36m block: {reason}"

    st_jr = _make_student(work_exp_mo=12, target="MBA", career="Leadership")
    ok_jr, _, reason_jr, _ = EligibilityEngine._evaluate_domain_compatibility(st_jr, c_exec, track="MBA", university_name="Test Business School")
    assert not ok_jr and "Executive" in reason_jr


@pytest.mark.parametrize(
    "bad_mba_course,uni_name,country",
    [
        ("MSc Management of Intellectual Property", "Queen Mary, University of London", "United Kingdom"),
        ("MSc International Management and Design Innovation", "University of Glasgow", "United Kingdom"),
        ("MA Cross-Cultural Communication and International Management", "Newcastle University", "United Kingdom"),
    ],
)
def test_mba_blocks_ip_design_and_cross_cultural_drift(bad_mba_course, uni_name, country):
    st = _make_student(target="MBA Master of Business Administration", career="Business Management", work_exp_mo=12)
    c, _ = _make_course(bad_mba_course, uni_name=uni_name, country=country)
    ok, _, reason, _ = EligibilityEngine._evaluate_domain_compatibility(st, c, track="MBA", university_name=uni_name)
    assert not ok, f"Expected '{bad_mba_course}' to be blocked for MBA target, got ok=True ({reason})"


def test_post_exp_mba_min_work_guards():
    assert EligibilityEngine.effective_mba_min_work_months("Master of Business Administration (MBA) - Intensive program", 0, "University of Ottawa") >= 24
    assert EligibilityEngine.effective_mba_min_work_months("Global Master of Business Administration", 0, "La Trobe University, Melbourne") >= 24
    assert EligibilityEngine.effective_mba_min_work_months("Professional Masters of Business Administration (MBA)", 0, "University of California Riverside Graduate School of Business") >= 24
    assert EligibilityEngine.effective_mba_min_work_months("Master of Business Administration (International)", 0, "Deakin University") == 0


def test_clean_program_title_deduplicates_mba_mim():
    assert DomainTaxonomy.clean_program_title("MBA Master of Business Administration") == "Master of Business Administration (MBA)"
    assert DomainTaxonomy.clean_program_title("Master of Business Administration MBA") == "Master of Business Administration (MBA)"
    assert DomainTaxonomy.clean_program_title("MIM Master in Management") == "Master in Management (MiM)"
    assert DomainTaxonomy.clean_program_title("MBA Business Administration  (Brunel Business School)") == "Master of Business Administration (MBA) (Brunel Business School)"


def test_rmit_not_misclassified_as_mit():
    assert not EligibilityEngine.is_ultra_elite_university("RMIT University", 119)
    assert EligibilityEngine.is_ultra_elite_university("MIT Sloan School of Management", 1)
    assert EligibilityEngine.is_ultra_elite_university("Massachusetts Institute of Technology", 1)
    c, u = _make_course("Master of Finance", uni_name="RMIT University", country="Australia", fee_curr="AUD", fee_amt=50880.0, qs=119)
    eff_pct, _, _ = EligibilityEngine._effective_academic_cutoff(c, u)
    assert eff_pct == 60.0, f"RMIT Master of Finance should stay at 60.0%, got {eff_pct}%"


def test_unb_not_misclassified_as_unsw_and_northeastern_mba_post_exp():
    assert not EligibilityEngine.is_post_exp_mba_university("University of New Brunswick - UNB")
    assert EligibilityEngine.is_post_exp_mba_university("University of New South Wales (UNSW)")
    assert EligibilityEngine.effective_mba_min_work_months("Master of Business Administration - MBA (Full-Time)", 0, "Northeastern University") >= 24
    assert EligibilityEngine.effective_mba_min_work_months("Master of Business Administration (MBA)", 0, "University of New Brunswick - UNB") == 0


def test_hybrid_special_session_and_urban_design_for_civil_blocked():
    st_cs = _make_student(qual="B.Tech", stream="Computer Science", pct=65.0, target="Master of Artificial Intelligence", career="AI")
    c_hyb, _ = _make_course("M.S. in Applied Data Intelligence (Hybrid-Special Session)", uni_name="San Jose State University", country="United States")
    ok, _, reason, _ = EligibilityEngine._evaluate_domain_compatibility(st_cs, c_hyb, track="POSTGRADUATE", university_name="San Jose State University")
    assert not ok and ("hybrid" in reason.lower() or "non-full-time" in reason.lower())

    ok_civ, _, msg_civ = DomainTaxonomy.check_domain_compatibility(
        student_domain="CIVIL_STRUCTURAL",
        course_name="Masters of Urban Design",
        specialisation="",
        target_signal="master of civil engineering",
        student_stream="civil",
    )
    assert not ok_civ and "Urban Design" in msg_civ


@pytest.mark.parametrize(
    "bad_ee_course",
    [
        "MSc Biotechnology and Bioinformatics",
        "MSc Digital Chemistry: AI, Machine Learning, Automation and Robotics",
        "Informatics: IPAB: Robotics, Computer Vision, Computer Graphics and Animation",
    ],
)
def test_ece_blocks_biotech_digital_chemistry_and_ipab_graphics(bad_ee_course):
    ok, _, reason = DomainTaxonomy.check_domain_compatibility(
        student_domain="ECE_EMBEDDED",
        course_name=bad_ee_course,
        specialisation="",
        target_signal="master of science (electrical engineering)",
        student_stream="electronics / electrical",
    )
    assert not ok, f"Expected '{bad_ee_course}' to be blocked for ECE_EMBEDDED, got ok=True ({reason})"


def test_ece_keeps_true_iot_and_electrical_degrees():
    ok_ee, _, _ = DomainTaxonomy.check_domain_compatibility(
        student_domain="ECE_EMBEDDED",
        course_name="MSc Electrical Power and Smart Grids",
        specialisation="",
        target_signal="master of science (electrical engineering)",
        student_stream="electronics / electrical",
    )
    assert ok_ee
    ok_iot, _, _ = DomainTaxonomy.check_domain_compatibility(
        student_domain="ECE_EMBEDDED",
        course_name="MSc Embedded Systems and IoT",
        specialisation="",
        target_signal="master of science (electrical engineering)",
        student_stream="electronics / electrical",
    )
    assert ok_iot
    assert DomainTaxonomy.classify_course_domain("MSc Biotechnology and Bioinformatics") == "BIOTECH_HEALTH"


@pytest.mark.parametrize(
    "bad_ce_course",
    [
        "MSc Geoinformation Technology & Cartography",
        "MSc Geoinformatics",
        "MSc Data and Decision Analytics",
        "MSc Computational Mathematics and Data Analysis",
        "MSc Computer Game Engineering",
        "MSc Computer Games Technology",
        "Visual and Interactive Computing",
        "(MSc) Computing",
        "Computing",
        "M.S. in Electrical & Computer Engineering Leadership (Boston, Massachusetts)",
        "Master of Professional Engineering (Accelerated) in Software Engineering",
        "MSc Cyber Resilience",
    ],
)
def test_computer_eng_blocks_gis_games_analytics_and_leadership_leaks(bad_ce_course):
    ok, _, reason = DomainTaxonomy.check_domain_compatibility(
        student_domain="CS_AI_DATA",
        course_name=bad_ce_course,
        specialisation="",
        target_signal="Master of Science (Computer Engineering)",
        student_stream="Computer Science",
    )
    assert not ok, f"Expected '{bad_ce_course}' to be blocked for Computer Engineering, got ok=True ({reason})"


@pytest.mark.parametrize(
    "good_ce_course",
    [
        "MSc Electronic and Computer Engineering",
        "MEngSc Electronic and Computer Engineering",
        "Master of Engineering (Computer Control Engineering)",
        "Master of Engineering (Computer Engineering)",
        "M.E. in Computer Engineering",
        "ME Electronic & Computer Engineering",
        "MSc in Electrical & Computer Engineering",
        "MEng in Electronic and Computer Engineering (Sep. intake)",
        "Cyber Physical Systems MSc",
    ],
)
def test_computer_eng_keeps_core_programs(good_ce_course):
    ok, _, reason = DomainTaxonomy.check_domain_compatibility(
        student_domain="CS_AI_DATA",
        course_name=good_ce_course,
        specialisation="",
        target_signal="Master of Science (Computer Engineering)",
        student_stream="Computer Science",
    )
    assert ok, f"Expected '{good_ce_course}' to pass for Computer Engineering, got blocked ({reason})"
    assert DomainTaxonomy.clean_program_title("(MSc) Computing") == "MSc Computing"


def test_commerce_student_flagged_and_blocked_from_non_conversion_computer_eng():
    mismatch, msg = DomainTaxonomy.check_background_mismatch(
        "Accounting",
        "Master of Science (Computer Engineering)",
        "POSTGRADUATE",
    )
    assert mismatch and "computer / electrical engineering" in msg.lower()

    st_bcom = _make_student(
        qual="Bachelor of Commerce (B.Com)",
        stream="Accounting",
        pct=82.0,
        work_exp_mo=0,
        target="Master of Science (Computer Engineering)",
        career="Computer Engineering",
        status="PURSUING",
    )
    for strict_course, uni_name, country in [
        ("MSc Electronic and Computer Engineering", "University of Birmingham, UK", "United Kingdom"),
        ("M.E. in Computer Engineering", "Colorado State University", "United States"),
        ("Cyber Physical Systems MSc", "University of Nottingham", "United Kingdom"),
        ("Master of Professional Engineering (Accelerated) in Software Engineering", "The University of Sydney", "Australia"),
    ]:
        c_strict, _ = _make_course(strict_course, uni_name=uni_name, country=country, is_conversion=0)
        ok, _, reason, _ = EligibilityEngine._evaluate_domain_compatibility(st_bcom, c_strict, track="POSTGRADUATE", university_name=uni_name)
        assert not ok and "Prerequisite Mismatch" in reason, f"Expected '{strict_course}' blocked for B.Com, got ok={ok} ({reason})"


def test_clean_program_title_strips_redundant_mba_suffix():
    assert DomainTaxonomy.clean_program_title("MBA (Full-time) - MBA") == "MBA (Full-time)"
    assert DomainTaxonomy.clean_program_title("MBA - MBA") == "MBA"
    assert DomainTaxonomy.clean_program_title("Master of Business Administration (MBA)") == "Master of Business Administration (MBA)"


@pytest.mark.parametrize(
    "bad_law_course",
    [
        "Master of Justice and Criminology",
        "Master of Criminology + Master of Laws",
        "Criminal Law and Criminal Justice LLM",
        "(LLM) Bar Training Course",
        "LLM Bar Vocational Studies (BVS)",
        "LLM Solicitors Practice Programme",
    ],
)
def test_business_law_llm_blocks_criminology_criminal_and_bar_vocational(bad_law_course):
    ok, _, reason = DomainTaxonomy.check_domain_compatibility(
        student_domain="LAW_LEGAL",
        course_name=bad_law_course,
        specialisation="",
        target_signal="Master of Laws LLM Law and Business: Management",
        student_stream="BBA LLB",
    )
    assert not ok, f"Expected '{bad_law_course}' blocked for Business Law LLM, got ok=True ({reason})"


def test_research_dash_suffix_blocked_for_taught_pg():
    st = _make_student(
        qual="Bachelor of Business Administration (BBA)",
        stream="BBA LLB",
        pct=89.0,
        target="Master of Laws LLM Law and Business: Management",
        career="Corporate Law",
        status="PURSUING",
    )
    c_res, _ = _make_course("Master of Law - Research", uni_name="Swinburne University of Technology", country="Australia", fee_curr="AUD", fee_amt=40400.0)
    ok, _, reason, _ = EligibilityEngine._evaluate_domain_compatibility(st, c_res, track="POSTGRADUATE", university_name="Swinburne University of Technology")
    assert not ok and "Research Track" in reason, f"Expected '- Research' blocked, got ok={ok} ({reason})"


def test_class10_blocks_pg_diploma_and_nursing_blocks_mech_biomed():
    st10 = _make_student(qual="10th Standard", stream="General", pct=72.0, target="International Foundation", career="Business", status="COMPLETED")
    for bad_10 in [
        ("Higher Diploma in Nursing", "PG"),
        ("Graduate Foundation Program", "UG"),
        ("Foundations of Cybersecurity - PG Certificate", "PG"),
    ]:
        c10, _ = _make_course(bad_10[0], uni_name="Test University", country="Ireland")
        c10.degree_level = bad_10[1]
        ok, _, _, _ = EligibilityEngine._evaluate_domain_compatibility(st10, c10, track="CLASS_10", university_name="Test University")
        assert not ok, f"Class 10 should block '{bad_10[0]}'"

    assert DomainTaxonomy.classify_course_domain("Bachelor of Applied Science (BASc) in Biomedical Mechanical Engineering") == "AUTOMOTIVE_MECH"
    assert DomainTaxonomy.classify_course_domain("Bachelor of Nursing") == "MEDICINE_CLINICAL"


def test_cs_blocks_applied_ethics_and_data_privacy():
    assert DomainTaxonomy.classify_course_domain("MA Applied Ethics and Governance of Data Privacy") == "GENERAL"
    ok, _, reason = DomainTaxonomy.check_domain_compatibility(
        student_domain="CS_AI_DATA",
        course_name="MA Applied Ethics and Governance of Data Privacy",
        specialisation="",
        target_signal="MSc Computer Science",
        student_stream="Computer Science",
    )
    assert not ok, f"Expected MA Applied Ethics blocked for MSc CS, got ok=True ({reason})"









