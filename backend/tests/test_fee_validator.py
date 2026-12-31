import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.fee_validator import (
    _amount_in_text,
    normalize_and_validate_accommodation as accom,
    normalize_and_validate_fee as fee,
    normalize_deadline,
    validate_application_fee as app_fee,
)


def status(r):
    return r["status"]


# ---------------- tuition ----------------

def test_basic_per_year_verified():
    r = fee(20000, "per_year", 3, "GBP", quote_snippet="International fee £20,000 for 2027/28")
    assert status(r) == "verified"
    assert r["yr1_tuition_native"] == 20000 and r["total_tuition_native"] == 60000


@pytest.mark.parametrize("unit", ["per year", "Per_Year", "annual", "PA"])
def test_unit_aliases(unit):
    assert status(fee(20000, unit, 1, "GBP")) == "verified"


def test_term_unit_is_ambiguous():
    r = fee(8000, "per_term", 1, "GBP")
    assert status(r) == "quarantined" and "Ambiguous" in r["reason"]


def test_missing_duration_quarantined_for_per_year():
    assert status(fee(20000, "per_year", 0, "GBP")) == "quarantined"
    assert status(fee(20000, "per_year", None, "GBP")) == "quarantined"


def test_total_program_divides_by_duration():
    r = fee(60000, "total_program", 3, "AUD")
    assert r["yr1_tuition_native"] == 20000


def test_nan_and_inf_rejected():
    assert status(fee(float("nan"), "per_year", 1, "GBP")) == "quarantined"
    assert status(fee(20000, "per_year", float("inf"), "GBP")) == "quarantined"


def test_unknown_or_blank_currency_quarantined():
    assert status(fee(20000, "per_year", 1, "")) == "quarantined"
    assert status(fee(20000, "per_year", 1, "ZZZ")) == "quarantined"
    assert status(fee(1500000, "per_year", 1, "JPY")) == "verified"
    assert status(fee(22000, "per_year", 1, "CHF")) == "verified"
    assert status(fee(45000, "per_year", 1, "MYR")) == "verified"


def test_tbd_for_zero():
    assert status(fee(0, "per_year", 1, "GBP")) == "tbd"


def test_gbp_floor_and_exemptions():
    assert status(fee(9000, "per_year", 1, "GBP")) == "quarantined"
    assert status(fee(9000, "per_year", 1, "GBP", delivery_mode="Online")) == "verified"
    assert status(fee(9000, "per_year", 1, "GBP", non_visa=True)) == "verified"
    assert status(fee(11605, "per_year", 1, "GBP", course_name="Human Anatomy (PgCert)")) == "verified"


def test_cap_and_clinical_uplift():
    assert status(fee(50000, "per_year", 1, "GBP", course_name="BSc Biology")) == "quarantined"
    assert status(fee(50000, "per_year", 1, "GBP", course_name="MBChB Medicine")) == "verified"


@pytest.mark.parametrize("name", ["BA Incidental Studies", "BSc Sports Medicine", "Complementary Medicine"])
def test_clinical_tokens_are_word_bounded(name):
    assert status(fee(50000, "per_year", 1, "GBP", course_name=name)) == "quarantined"


# ---- year evidence ----

@pytest.mark.parametrize("quote", ["Fee 2027-2028: £20,000", "2027–28 fee £20,000", "2027/28"])
def test_2027_28_variants_accepted(quote):
    assert status(fee(20000, "per_year", 1, "GBP", quote_snippet=quote)) == "verified"


@pytest.mark.parametrize("quote", ["2025-2026 fee £20,000", "2026–27: £20,000", "2026/27 fees"])
def test_stale_year_variants_rejected(quote):
    r = fee(20000, "per_year", 1, "GBP", quote_snippet=quote)
    assert status(r) == "quarantined" and "STALE_YEAR" in r["reason"]


def test_no_year_passes_by_default_and_fails_when_required():
    q = "International fee £20,000"
    assert status(fee(20000, "per_year", 1, "GBP", quote_snippet=q)) == "verified"
    assert status(fee(20000, "per_year", 1, "GBP", quote_snippet=q, require_year_evidence=True)) == "quarantined"


# ---- domestic / international clause logic ----

def test_mixed_home_intl_quote_quarantined_when_not_tied():
    q = "UK students: £9,250. International students: £22,000."
    assert status(fee(9250, "per_year", 1, "GBP", quote_snippet=q)) == "quarantined"
    assert status(fee(22000, "per_year", 1, "GBP", quote_snippet=q)) == "verified"


def test_decimal_amount_not_split_from_international():
    q = "Home: £9,250. International fee is £22,000.00 per year"
    assert status(fee(22000, "per_year", 1, "GBP", quote_snippet=q)) == "verified"


def test_approx_abbreviation_not_a_clause_break():
    q = "Home: £9,250; International students approx. £22,000"
    assert status(fee(22000, "per_year", 1, "GBP", quote_snippet=q)) == "verified"


def test_bare_dollar_sign_for_aud():
    q = "Home students: $9,000; International students: $32,000"
    assert status(fee(32000, "per_year", 1, "AUD", quote_snippet=q)) == "verified"


def test_amount_must_not_match_inside_bigger_number():
    q = "Home students £9,250; International £18,500"
    assert status(fee(500, "per_year", 1, "GBP", quote_snippet=q)) == "quarantined"


def test_fee_range_and_other_currencies():
    assert status(fee(20000, "per_year", 1, "NZD", quote_snippet="NZ tuition NZD 20,000 to NZD 25,000")) == "quarantined"
    assert status(fee(20000, "per_year", 1, "GBP", quote_snippet="£20,000 - £25,000")) == "quarantined"


def test_year_two_only_flagged_with_an_amount():
    assert status(fee(20000, "per_year", 1, "GBP", quote_snippet="Year 2: £24,000")) == "quarantined"
    assert status(fee(20000, "per_year", 1, "GBP", quote_snippet="Year 2 modules start in January. £20,000")) == "verified"


def test_placeholder_quote_rejected():
    assert status(fee(20000, "per_year", 1, "GBP", quote_snippet="Verified from official page.")) == "quarantined"


def test_glassdoor_salary_quote_quarantined():
    q = "The estimated salary for an International Business graduate is £41,110 per year (source: Glassdoor 2025)"
    res = fee(41110, "per_year", 1, "GBP", quote_snippet=q)
    assert res["status"] == "quarantined"
    assert "SALARY_MIS_SCRAPE" in res["reason"]


def test_under_review_fallback_quote_quarantined():
    q = "Tuition fee Home: £8,549 International: Fees are currently under review and will be confirmed soon Tuition fee Home: £8,340 International: £15,700"
    res = fee(15700, "per_year", 1, "GBP", quote_snippet=q)
    assert res["status"] == "quarantined"
    assert "UNDER_REVIEW_TBC" in res["reason"]


def test_dual_year_table_first_column_quarantined():
    q = "2026/27 2027/28 Home full-time £11,250 £12,100 International full-time £18,500 £19,300"
    res_bad = fee(18500, "per_year", 1, "GBP", quote_snippet=q)
    assert res_bad["status"] == "quarantined"
    assert "Dual-year" in res_bad["reason"]
    res_ok = fee(19300, "per_year", 1, "GBP", quote_snippet=q)
    assert res_ok["status"] == "verified"


def test_full_course_fee_under_per_year_quarantined():
    q = "The MSc Psychology (Conversion) has a total tuition fee of £15,000, based on completion over two years."
    res_bad = fee(15000, "per_year", 2.0, "GBP", quote_snippet=q)
    assert res_bad["status"] == "quarantined"
    assert "FULL_COURSE_AS_ANNUAL" in res_bad["reason"]
    res_ok = fee(15000, "total_program", 2.0, "GBP", quote_snippet=q, delivery_mode="online")
    assert res_ok["status"] == "verified"
    assert res_ok["yr1_tuition_native"] == 7500.0


# ---------------- accommodation ----------------

def test_accommodation_weekly_annualised():
    r = accom(150, "per_week", "GBP")
    assert r["annual_accommodation_local"] == 6600.0


def test_accommodation_unit_aliases_and_term():
    assert status(accom(500, "Per Month", "GBP")) == "verified"
    assert status(accom(2000, "term", "GBP")) == "quarantined"


def test_booking_fee_check_uses_word_rent():
    assert status(accom(200, "per_year", "GBP", quote_snippet="Booking fee for current students, parent welcome")) == "quarantined"
    assert status(accom(150, "per_week", "GBP", quote_snippet="Booking fee £200; rent £150 per week")) == "verified"


def test_accommodation_nan_and_garbage():
    assert status(accom(float("nan"), "per_year", "GBP")) == "quarantined"
    assert status(accom("abc", "per_year", "GBP")) == "quarantined"
    assert status(accom(6000, "per_year", "")) == "quarantined"


def test_accommodation_bounds():
    assert status(accom(100, "per_year", "GBP")) == "quarantined"
    assert status(accom(90000, "per_year", "GBP")) == "quarantined"


# ---------------- deadlines ----------------

@pytest.mark.parametrize("raw,expected", [
    ("2027-03-15", "2027-03-15"),
    ("2027/03/15", "2027-03-15"),
    ("15 March 2027", "2027-03-15"),
    ("15th March", "2027-03-15"),
    ("March 15, 2027", "2027-03-15"),
    ("Mar 15", "2027-03-15"),
    ("15/03/2027", "2027-03-15"),
    ("03/15/2027", "2027-03-15"),
    ("Monday 15 March 2027", "2027-03-15"),
    ("15 Oct 2026", "2026-10-15"),
    ("15 December", "2026-12-15"),
    ("15 Sept 2026", "2026-09-15"),
])
def test_deadline_parses(raw, expected):
    assert normalize_deadline(raw) == expected


@pytest.mark.parametrize("raw", [
    "03/04/2027",
    "15 Marathon 2027",
    "2027-09-01", "2027-01-01", "2026-09-01",
    "2024-03-15",
    "2027-02-30",
    "", None, "rolling",
    "2027 - 15 January",
])
def test_deadline_rejects(raw):
    assert normalize_deadline(raw) is None


def test_deadline_infer_year_off():
    assert normalize_deadline("15 March", infer_year=False) is None


# ---------------- application fee ----------------

def test_app_fee_basic():
    assert app_fee(50, "Application fee: £50", currency="GBP") == {"status": "verified", "amount": 50.0}


def test_app_fee_amount_not_inside_larger_number():
    r = app_fee(500, "Application fee waived. Tuition £18,500", currency="GBP")
    assert status(r) == "quarantined"
    r = app_fee(50, "Application fee: see page. Tuition £50,000", currency="GBP")
    assert status(r) == "quarantined"


def test_app_fee_cents_not_rounded_away():
    assert status(app_fee(25.5, "Application fee £25.50", currency="GBP")) == "verified"
    assert status(app_fee("£25.50", "Application fee £25.50", currency="GBP")) == "verified"
    assert status(app_fee(26, "Application fee £25.50", currency="GBP")) == "quarantined"


def test_amount_and_label_must_share_clause():
    r = app_fee(50, "Application fee applies. Scholarship worth £50 available.", currency="GBP")
    assert status(r) == "quarantined"


def test_zero_fee_with_year_in_text_is_verified():
    r = app_fee(0, "No application fee for 2027 entry", currency="GBP")
    assert r == {"status": "verified", "amount": 0.0}


def test_zero_fee_explicit_pound_zero():
    assert status(app_fee(0, "Application fee: £0", currency="GBP")) == "verified"


def test_zero_fee_contradicted_by_source():
    assert status(app_fee(0, "Application fee: £50", currency="GBP")) == "quarantined"
    assert status(app_fee(0, "Application fee: £0.50", currency="GBP")) == "quarantined"


def test_zero_fee_without_evidence():
    assert status(app_fee(0, "Apply online", currency="GBP")) == "quarantined"


def test_zero_fee_deposit_zero_is_not_evidence():
    assert status(app_fee(0, "Deposit £0", currency="GBP")) == "quarantined"


def test_non_application_charge():
    assert status(app_fee(100, "Registration fee £100", currency="GBP")) == "quarantined"


def test_app_fee_cap_and_currency():
    assert status(app_fee(500, "Application fee £500", currency="GBP")) == "quarantined"
    assert status(app_fee(500, "Application fee AED 500", currency="AED")) == "verified"
    assert status(app_fee(50, "Application fee ZZZ 50", currency="ZZZ")) == "quarantined"
    assert status(app_fee(30000, "Application fee JPY 30,000", currency="JPY")) == "verified"


def test_app_fee_nan_and_bad_input():
    assert status(app_fee(float("nan"), "Application fee £50")) == "skip"
    assert status(app_fee("abc", "Application fee £50")) == "skip"
    assert status(app_fee(True, "Application fee £1")) == "skip"
    assert status(app_fee(None)) == "skip"


# ---------------- helper ----------------

@pytest.mark.parametrize("text,amount,expected", [
    ("fee £50", 50, True),
    ("fee £50,000", 50, False),
    ("fee £1,250", 250, False),
    ("fee £250.", 250, True),
    ("fee £25.50", 25, False),
    ("fee £18,500.00", 18500, True),
])
def test_amount_in_text(text, amount, expected):
    assert _amount_in_text(text, amount) is expected
