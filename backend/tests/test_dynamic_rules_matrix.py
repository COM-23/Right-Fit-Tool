from datetime import date

import pytest
from sqlalchemy import create_engine, text

from app.services.dynamic_rules import (
    check_test_relevance,
    classify_fee_freshness_and_loan,
    compute_submission_window,
    eval_academic_metric,
    extract_safe_domain_key,
    format_money,
    init_percentile_tables_sync,
    is_valid_gmat_score,
    normalize_toefl,
    parse_safe_date,
    resolve_score_from_percentile_sync,
)

PERSONAS = [
    {"name": "cs_ielts_no_gre", "domain": "cs_ai", "ielts": 8.0, "toefl_120": None, "gre_q": None, "gmat": 555, "budget": 2_500_000},
    {"name": "cs_toefl_old_gre", "domain": "cs_ai", "ielts": None, "toefl_120": 110, "gre_q": 153, "gmat": None, "budget": 2_500_000},
    {"name": "cs_toefl_band_new", "domain": "cs_ai", "ielts": None, "toefl_120": None, "toefl_band": 5.0, "gre_q": 167, "gmat": None, "budget": 4_000_000},
    {"name": "bba_mba_classic_gmat", "domain": "business", "ielts": 7.0, "toefl_120": None, "gre_q": None, "gmat": 700, "budget": 3_500_000},
    {"name": "low_cgpa_cond_trial", "domain": "data", "ielts": 6.5, "toefl_120": None, "gre_q": None, "gmat": None, "budget": 1_500_000},
    {"name": "bad_gmat_scale", "domain": "cs_ai", "ielts": 7.5, "toefl_120": None, "gre_q": None, "gmat": 642, "budget": 2_000_000},
]


@pytest.mark.parametrize("p", PERSONAS, ids=lambda x: x["name"])
def test_persona_invariants(p):
    if p["gmat"] == 642:
        assert not is_valid_gmat_score(p["gmat"])
    else:
        assert is_valid_gmat_score(p["gmat"])
    t120, tband = normalize_toefl(p.get("toefl_120"), p.get("toefl_band"))
    if t120 == 110:
        assert tband == 5.5
    if p.get("toefl_band") == 5.0 and t120 is None:
        assert tband == 5.0
    res = classify_fee_freshness_and_loan("2026-27", "2027-28", 2_505_000, 5_000_000, p["budget"])
    assert res["fee_flag"] == "PROVISIONAL_2026-27_FEE"
    assert res["loan_label"]
    assert "$" not in format_money("CAD", 23448)


def test_percentile_table_isolated_to_latest_period():
    eng = create_engine("sqlite:///:memory:")
    with eng.begin() as conn:
        init_percentile_tables_sync(conn)
        assert resolve_score_from_percentile_sync(conn, "GRE_QUANT", 75) == 167
        assert resolve_score_from_percentile_sync(conn, "GRE_QUANT", 50) == 160
        assert resolve_score_from_percentile_sync(conn, "GMAT_FOCUS", 47) == 555
        # Newer period with only 60th pct must NOT fall back to older period's 75th pct
        conn.execute(text("INSERT INTO exam_percentile_tables VALUES ('GRE_QUANT', 60, 165, '2026-07_2027-06')"))
        assert resolve_score_from_percentile_sync(conn, "GRE_QUANT", 60) == 165
        assert resolve_score_from_percentile_sync(conn, "GRE_QUANT", 75) is None


def test_test_relevance_gmat_vs_cs_track():
    assert check_test_relevance("cs_ai", False, 555) == ["GMAT_NOT_USED_FOR_THIS_TRACK"]
    assert check_test_relevance("business", True, 700) == []
    assert check_test_relevance("cs_ai", False, 642) == ["INVALID_GMAT_SCALE:642"]


def test_eval_academic_metric_never_fakes_70_pct():
    st, delta, msg = eval_academic_metric({"overall_pct": 68.0}, {"metric_type": "LAST_2YR_PCT", "min_value": 70.0})
    assert st == "VERIFY" and delta is None and "LAST_2YR_PCT" in msg
    st2, delta2, _ = eval_academic_metric({"last_2yr_pct": 74.0, "work_exp_months": 6}, {"metric_type": "LAST_2YR_PCT", "min_value": 70.0})
    assert st2 == "DIRECT" and delta2 == 4.0


def test_fee_freshness_edge_cases():
    assert classify_fee_freshness_and_loan("", "2027-28", 100, 200, 500)["fee_flag"] == "FEE_CYCLE_UNKNOWN"
    assert classify_fee_freshness_and_loan("2027", "2027-28", 100, 200, 500)["fee_flag"] == "CURRENT_CYCLE_FEE"
    assert classify_fee_freshness_and_loan("2027-28", "2027-28", 2_510_000, 5_000_000, 2_500_000)["loan_label"] == "SELF_BUDGET_BUFFER_YR1"
    assert classify_fee_freshness_and_loan("2027-28", "2027-28", 2_500_000, 2_550_000, 2_500_000)["loan_label"] == "SELF_BUDGET_BUFFER"


def test_safe_date_and_dynamic_submission_window():
    assert parse_safe_date("Rolling") is None
    assert parse_safe_date("Jan 15, 2027") == date(2027, 1, 15)
    win = compute_submission_window(
        [{"fee_lock_deadline": "2027-01-10"}, {"priority_deadline": "Jan 15, 2027"}, {"final_deadline": "Rolling"}],
        as_of=date(2026, 12, 28),
    )
    assert win["earliest_deadline"] == "2027-01-10"
    assert win["end"] == "2027-01-07"
    assert win["urgency"] == "URGENT"


def test_safe_domain_key_blocks_shared_placeholders():
    assert extract_safe_domain_key("https://www.learnoverseas.com/foo", "United States") is None
    assert extract_safe_domain_key("https://www.calstate.edu", "United States") is None
    assert extract_safe_domain_key("", "Ireland") is None
    assert extract_safe_domain_key("https://www.griffith.ie/courses", "Ireland") == ("griffith.ie", "IRELAND")
    assert extract_safe_domain_key("https://curtin.edu.au", "Australia") != extract_safe_domain_key("https://curtindubai.ac.ae", "UAE")
