from app.services.application_fee_service import ApplicationFeeService


def test_verified_fee_not_masked_by_blind_waiver_flag():
    info = ApplicationFeeService.get_fee_for_university(
        university_name="Monash University",
        country="Australia",
        course_name="Master of Data Science",
        db_fee=0.0,
        db_currency=None,
        db_waiver=True,
    )
    assert info["amount_local"] == 100.0
    assert info["currency"] == "AUD"
    assert info["amount_inr"] > 0
    assert "Waived" in info["waiver_status"] or "waiver" in info["waiver_status"].lower()


def test_canonical_matching_handles_missing_the_and_unsw_alias():
    ed = ApplicationFeeService.get_fee_for_university("University of Edinburgh", "United Kingdom")
    assert ed["source"] == "Verified Institution Application Fee Policy"
    assert ed["currency"] == "GBP"

    uq = ApplicationFeeService.get_fee_for_university("University of Queensland", "Australia", db_waiver=True)
    assert uq["amount_local"] == 100.0
    assert uq["currency"] == "AUD"

    unsw = ApplicationFeeService.get_fee_for_university("University of New South Wales", "Australia", db_waiver=True)
    assert unsw["amount_local"] == 125.0
    assert unsw["currency"] == "AUD"

    tcd = ApplicationFeeService.get_fee_for_university("Trinity College Dublin - The University of Dublin", "Ireland")
    assert tcd["amount_local"] == 55.0
    assert tcd["currency"] == "EUR"


def test_country_guard_prevents_cross_country_fee_leak():
    neu_uk = ApplicationFeeService.get_fee_for_university("Northeastern University, London", "United Kingdom", db_waiver=False)
    assert neu_uk["currency"] == "GBP"
    assert neu_uk["amount_local"] is None

    birm_ae = ApplicationFeeService.get_fee_for_university("University of Birmingham - Dubai", "United Arab Emirates")
    assert birm_ae["currency"] == "AED"


def test_missing_db_currency_infers_from_country_not_usd():
    info = ApplicationFeeService.get_fee_for_university(
        university_name="Some Unknown UK University",
        country="United Kingdom",
        db_fee=50.0,
        db_currency=None,
        db_waiver=False,
    )
    assert info["currency"] == "GBP"
    assert info["amount_local"] == 50.0


def test_unknown_university_stays_honestly_unverified():
    info = ApplicationFeeService.get_fee_for_university("Unknown College XYZ", "New Zealand")
    assert info["amount_local"] is None
    assert info["amount_inr"] == 0.0
    assert info["currency"] == "NZD"
    assert info["display"] == "Check University Site"
    assert "Unverified" in info["source"]
