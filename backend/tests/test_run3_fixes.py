from datetime import date

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, text

from app.schemas.student import ExamScore
from app.services.domain_taxonomy import DomainTaxonomy
from app.services.export_qa_gate import (
    ExportBlockedError,
    LLMTamperError,
    assert_export_ready,
    build_llm_payload,
    merge_and_verify_llm_output,
)


def test_canonical_dedup_collapses_run3_duplicates():
    # MDH alias duplicates
    assert (
        DomainTaxonomy.canonicalize_university("Media Design University of Applied Sciences")
        == DomainTaxonomy.canonicalize_university("MDH University of Applied Sciences")
    )
    # SRH multi-campus
    srh_keys = {
        DomainTaxonomy.canonicalize_university(n)
        for n in [
            "SRH University – Berlin Campus",
            "SRH University – Dresden Campus",
            "SRH University – Leipzig Campus",
            "SRH University – Heidelberg Campus",
            "SRH University Berlin",
        ]
    }
    assert len(srh_keys) == 1
    # ATU multi-campus
    atu_keys = {
        DomainTaxonomy.canonicalize_university(n)
        for n in [
            "Atlantic Technological University",
            "Atlantic Technological University : Galway-Mayo",
            "Atlantic Technological University : Letterkenny",
            "Atlantic Technological University Sligo",
        ]
    }
    assert len(atu_keys) == 1
    # Loughborough, Huddersfield, Lakehead, UOW, Curtin
    assert DomainTaxonomy.canonicalize_university("Loughborough University, London") == DomainTaxonomy.canonicalize_university("Loughborough University")
    assert DomainTaxonomy.canonicalize_university("University of Huddersfield, London") == DomainTaxonomy.canonicalize_university("University of Huddersfield")
    assert DomainTaxonomy.canonicalize_university("Lakehead University - Barrie STEM Hub") == DomainTaxonomy.canonicalize_university("Lakehead University - Thunder Bay Campus")
    assert DomainTaxonomy.canonicalize_university("University of Wollongong - Dubai") == DomainTaxonomy.canonicalize_university("University of Wollongong in Dubai")
    assert DomainTaxonomy.canonicalize_university("University of Wollongong - Dubai") != DomainTaxonomy.canonicalize_university("University of Wollongong")
    assert DomainTaxonomy.canonicalize_university("Curtin University Dubai") != DomainTaxonomy.canonicalize_university("Curtin University")


def test_clean_program_title_strips_scraper_noise():
    raw = "M.Sc in Computer Science - Big Data | 120 ECTS (Dual Degree) - Leipzig Campus (APS required)"
    assert DomainTaxonomy.clean_program_title(raw) == "M.Sc in Computer Science - Big Data"
    raw2 = "MEng Edge Computing (ILEP: 0086/0433)"
    assert DomainTaxonomy.clean_program_title(raw2) == "MEng Edge Computing"


def test_export_qa_gate_allows_same_day_reexport_and_blocks_bad_rows():
    eng = create_engine("sqlite:///:memory:")
    good = [{
        "program_id": "p1",
        "university_name": "University of York",
        "program_title": "MSc Advanced Computer Science",
        "verification_status": "VERIFIED_2027",
        "loan_label": "WITHIN_SELF_BUDGET",
        "fx_rate_used": 119.32,
        "final_deadline": "2027-06-30",
    }]
    with eng.begin() as conn:
        # Two exports on the exact same day must NOT collide on PK
        assert_export_ready("stu_1", good, as_of=date(2026, 12, 28), sync_conn=conn)
        assert_export_ready("stu_1", good, as_of=date(2026, 12, 28), sync_conn=conn)
        cnt = conn.execute(text("SELECT COUNT(*) FROM export_audit_log")).scalar()
        assert cnt == 2

    # Duplicate canonical institution + blank loan + leaked tag + passed deadline -> blocked
    bad = [
        {
            "program_id": "p1",
            "university_name": "Media Design University of Applied Sciences",
            "program_title": "MSc AI (ILEP: 1234)",
            "verification_status": "VERIFIED_2027",
            "loan_label": "",
            "fx_rate_used": 99.88,
            "final_deadline": "2026-12-01",
        },
        {
            "program_id": "p2",
            "university_name": "MDH University of Applied Sciences",
            "program_title": "MSc AI",
            "verification_status": "VERIFIED_2027",
            "loan_label": "WITHIN_SELF_BUDGET",
            "fx_rate_used": 0.0,
            "final_deadline": "",
        },
    ]
    with pytest.raises(ExportBlockedError) as exc:
        assert_export_ready("stu_1", bad, as_of=date(2026, 12, 28))
    joined = " ".join(exc.value.violations)
    assert "duplicate canonical institution" in joined
    assert "blank loan_label" in joined
    assert "leaked scraper tag" in joined
    assert "passed final_deadline" in joined
    assert "missing fx_rate_used" in joined


def test_llm_tamper_guard():
    rows = [{
        "program_id": "p1",
        "program_title": "MS CS",
        "tier": "AMBITIOUS",
        "status": "DIRECT",
        "annual_tuition_local": 32462.0,
        "yr1_total_inr": 4500000,
        "full_program_total_inr": 9000000,
        "yr1_loan_inr": 2000000,
        "full_program_loan_inr": 6500000,
        "loan_label": "COLLATERAL_LOAN",
        "fx_rate_used": 93.49,
        "fx_date": "2026-12-28",
        "priority_deadline": "2027-01-31",
        "final_deadline": "2027-04-15",
        "flags": [],
    }]
    payload = build_llm_payload(rows)
    assert payload[0]["tier"] == "AMBITIOUS"
    # Legitimate rationale update passes
    updated = merge_and_verify_llm_output(rows, [{"program_id": "p1", "llm_rationale": "Strong systems fit."}])
    assert updated[0]["llm_rationale"] == "Strong systems fit."
    # Mutating locked tier raises LLMTamperError
    with pytest.raises(LLMTamperError):
        merge_and_verify_llm_output(rows, [{"program_id": "p1", "tier": "SAFE"}])


def test_gmat_scale_accepts_classic_and_focus_rejects_invalid():
    assert ExamScore(exam_type="GMAT", status="COMPLETED", overall_score=700).overall_score == 700.0
    assert ExamScore(exam_type="GMAT", status="COMPLETED", overall_score=545).overall_score == 545.0
    with pytest.raises(ValidationError, match="Invalid GMAT score"):
        ExamScore(exam_type="GMAT", status="COMPLETED", overall_score=153)
    with pytest.raises(ValidationError, match="Invalid GMAT score"):
        ExamScore(exam_type="GMAT", status="COMPLETED", overall_score=642)
