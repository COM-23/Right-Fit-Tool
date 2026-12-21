import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi import HTTPException

from app.api.v1.endpoints.settings import (
    CityLivingIngestItem,
    CityLivingIngestPayload,
    _extract_livingcost_rent_usd,
    _resolve_livingcost_url,
    ingest_city_living_benchmarks,
    sync_city_living_benchmarks,
)
from app.api.v1.endpoints.universities import (
    N8nAccommodationItem,
    N8nAccommodationPayload,
    ingest_accommodation_from_n8n,
)
from app.services.accommodation_service import (
    TRUSTED_ACCOM_SOURCES,
    AccommodationService,
    should_stage_living_diff,
)
from app.services.pbsa_parser import (
    extract_area_from_address,
    infer_billing_unit,
    normalize_currency_code,
    parse_university_living_html,
    resolve_university_living_url,
)


def test_trusted_sources_constant():
    assert TRUSTED_ACCOM_SOURCES == {"PBSA_API", "UNI_HALLS", "PARTNER_SHEET"}


def test_livingcost_blocked_on_verified_override():
    dec, val = should_stage_living_diff(
        existing_annual_local=15000.0,
        living_source="Verified Place Override",
        new_annual_local=12000.0,
        source_type="LIVINGCOST",
        visa_floor_local=0.0,
    )
    assert dec == "SKIPPED_VERIFIED_OVERRIDE"
    assert val == 15000.0


@pytest.mark.parametrize("src", ["PBSA_API", "UNI_HALLS", "PARTNER_SHEET", "pbsa_api"])
def test_trusted_sources_allowed_on_verified_override_when_gt_5pct(src):
    dec, val = should_stage_living_diff(
        existing_annual_local=15000.0,
        living_source="Verified Place Override",
        new_annual_local=16200.0,  # +8%
        source_type=src,
        visa_floor_local=0.0,
    )
    assert dec == "PENDING_ACC_REVIEW"
    assert val == 16200.0


def test_trusted_source_skipped_when_within_5pct():
    dec, val = should_stage_living_diff(
        existing_annual_local=15000.0,
        living_source="Verified Place Override",
        new_annual_local=15750.0,  # exact +5%
        source_type="PBSA_API",
        visa_floor_local=0.0,
    )
    assert dec == "SKIPPED_NO_SIGNIFICANT_CHANGE"
    assert val == 15000.0


def test_visa_floor_clamp_applied():
    dec, val = should_stage_living_diff(
        existing_annual_local=12000.0,
        living_source="City Tier Benchmark",
        new_annual_local=10000.0,
        source_type="PBSA_API",
        visa_floor_local=14130.0,
    )
    assert dec == "PENDING_ACC_REVIEW"
    assert val == 14130.0


@pytest.mark.parametrize("bad_val", [0.0, -500.0, float("nan"), float("inf")])
def test_invalid_values_quarantined(bad_val):
    dec, _ = should_stage_living_diff(
        existing_annual_local=12000.0,
        living_source="City Tier Benchmark",
        new_annual_local=bad_val,
        source_type="PBSA_API",
    )
    assert dec == "QUARANTINED"


def test_downward_drop_gt_20pct_quarantined():
    # London (-27%): £1,250 -> £913
    dec_lon, val_lon = should_stage_living_diff(
        existing_annual_local=1250.0 * 12,
        living_source="Verified Place Override",
        new_annual_local=913.0 * 12,
        source_type="PBSA_API",
    )
    assert dec_lon == "QUARANTINED_DROP_GT_20PCT"
    assert val_lon == 1250.0 * 12

    # Melbourne (-43.7%): A$2,380 -> A$1,340.17
    dec_mel, _ = should_stage_living_diff(
        existing_annual_local=2380.0 * 12,
        living_source="Verified Place Override",
        new_annual_local=1340.17 * 12,
        source_type="PBSA_API",
    )
    assert dec_mel == "QUARANTINED_DROP_GT_20PCT"

    # Mild drop (-10.6%): Dubai AED 3,350 -> AED 2,995 is NOT quarantined by >20% rule
    dec_dxb, _ = should_stage_living_diff(
        existing_annual_local=3350.0 * 12,
        living_source="Verified Place Override",
        new_annual_local=2995.0 * 12,
        source_type="PBSA_API",
    )
    assert dec_dxb == "PENDING_ACC_REVIEW"


def test_area_filter_skips_country_names():
    assert extract_area_from_address("Carrer de la Diputacio, Barcelona, Spain", city="Barcelona") is None
    assert extract_area_from_address("Gracia, Barcelona, Spain", city="Barcelona") == "Gracia"


def test_benchmark_exposes_unclamped_non_rent_annual():
    bench = AccommodationService.get_live_accommodation_benchmark(country="United Kingdom", city="London")
    assert "non_rent_annual_local" in bench
    assert bench["non_rent_annual_local"] == 4200.0  # (75 + 195 + 80) * 12
    assert bench["visa_floor_local"] == 14130.0


class _FakeScalars:
    def __init__(self, row):
        self._row = row

    def first(self):
        return self._row


class _FakeResult:
    def __init__(self, row):
        self._row = row

    def scalars(self):
        return _FakeScalars(self._row)


class _FakeAsyncDB:
    def __init__(self, existing_rows=None):
        self.added = []
        self.committed = False
        self._existing_rows = list(existing_rows or [])
        self._call_idx = 0

    async def execute(self, _stmt):
        row = self._existing_rows[self._call_idx] if self._call_idx < len(self._existing_rows) else None
        self._call_idx += 1
        return _FakeResult(row)

    def add(self, obj):
        self.added.append(obj)

    async def commit(self):
        self.committed = True


@pytest.mark.asyncio
async def test_city_living_ingest_secret_enforced():
    db = _FakeAsyncDB()
    payload = CityLivingIngestPayload(items=[
        CityLivingIngestItem(city="London", country="United Kingdom", currency="GBP", monthly_rent_local=1300.0)
    ])
    with patch("app.api.v1.endpoints.settings.load_settings", return_value={"n8n_workflow": {"auth_secret": "topsecret"}}):
        with pytest.raises(HTTPException) as exc:
            await ingest_city_living_benchmarks(payload=payload, x_n8n_secret="wrong", db=db)
        assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_city_living_ingest_trust_and_quarantine_and_visa_floor():
    db = _FakeAsyncDB()
    payload = CityLivingIngestPayload(items=[
        # 1. Trusted PBSA_API with >5% shift on a Verified Place Override -> STAGED
        CityLivingIngestItem(
            city="London",
            country="United Kingdom",
            currency="GBP",
            monthly_rent_local=1200.0,
            source_type="PBSA_API",
            source_url="https://pbsa.example/london",
            quote_snippet="Median of 12 student listings",
            sample_size=12,
        ),
        # 2. Untrusted LIVINGCOST on Verified Place Override -> SKIPPED
        CityLivingIngestItem(
            city="London",
            country="United Kingdom",
            currency="GBP",
            monthly_rent_local=900.0,
            source_type="LIVINGCOST",
        ),
        # 3. Booking fee -> QUARANTINED
        CityLivingIngestItem(
            city="Manchester",
            country="United Kingdom",
            currency="GBP",
            monthly_rent_local=750.0,
            source_type="PBSA_API",
            quote_snippet="Booking fee GBP 750 refundable",
        ),
        # 4. Small rent clamped by UKVI floor on total_annual
        CityLivingIngestItem(
            city="Leeds",
            country="United Kingdom",
            currency="GBP",
            monthly_rent_local=400.0,  # 4800 rent + 4200 non-rent = 9000 < 10827 UKVI floor
            source_type="PBSA_API",
            sample_size=5,
        ),
    ])

    fake_bench_default = {
        "currency": "GBP",
        "annual_accommodation_local": 10000.0,
        "non_rent_annual_local": 4200.0,
        "total_living_annual_local": 14200.0,
        "visa_floor_local": 10827.0,
        "living_source": "Verified Place Override",
    }
    fake_bench_leeds = {
        "currency": "GBP",
        "annual_accommodation_local": 5600.0,
        "non_rent_annual_local": 4200.0,
        "total_living_annual_local": 10827.0,
        "visa_floor_local": 10827.0,
        "living_source": "City Tier Benchmark",
    }

    with (
        patch("app.api.v1.endpoints.settings.load_settings", return_value={"n8n_workflow": {"auth_secret": "s"}}),
        patch.object(
            AccommodationService,
            "get_live_accommodation_benchmark",
            side_effect=lambda country, city: fake_bench_leeds if city == "Leeds" else fake_bench_default,
        ),
        patch("app.services.currency_service.CurrencyService.convert", side_effect=lambda amt, _f, _t: round(amt * 118.0, 2)),
    ):
        res = await ingest_city_living_benchmarks(payload=payload, x_n8n_secret="s", db=db)

    assert res["received"] == 4
    assert res["staged"] == 2
    assert res["skipped"] == 1
    assert res["quarantined"] == 1
    assert res["results"][0]["status"] == "PENDING_ACC_REVIEW"
    assert res["results"][1]["status"] == "SKIPPED_VERIFIED_OVERRIDE"
    assert "QUARANTINED" in res["results"][2]["status"]
    assert res["results"][3]["annual_living_local"] == 10827.0
    assert db.committed is True


@pytest.mark.asyncio
async def test_city_living_ingest_upserts_existing_staging_row():
    existing_stg = SimpleNamespace(
        annual_tuition_fee=10000.0,
        spring_tuition_fee=14200.0,
        tuition_fee_currency="GBP",
        annual_tuition_fee_inr=0.0,
        specialisation="old",
        source_url="https://old",
        row_hash="oldhash",
    )
    db = _FakeAsyncDB(existing_rows=[existing_stg])
    payload = CityLivingIngestPayload(items=[
        CityLivingIngestItem(
            city="London",
            country="United Kingdom",
            currency="GBP",
            monthly_rent_local=1400.0,
            source_type="PBSA_API",
            source_url="https://new",
            sample_size=20,
        )
    ])
    fake_bench = {
        "currency": "GBP",
        "annual_accommodation_local": 12000.0,
        "non_rent_annual_local": 4200.0,
        "total_living_annual_local": 16200.0,
        "visa_floor_local": 14130.0,
        "living_source": "Verified Place Override",
    }
    with (
        patch("app.api.v1.endpoints.settings.load_settings", return_value={"n8n_workflow": {"auth_secret": ""}}),
        patch.object(AccommodationService, "get_live_accommodation_benchmark", return_value=fake_bench),
        patch("app.services.currency_service.CurrencyService.convert", side_effect=lambda amt, _f, _t: round(amt * 118.0, 2)),
    ):
        res = await ingest_city_living_benchmarks(payload=payload, x_n8n_secret=None, db=db)

    assert res["staged"] == 1
    assert len(db.added) == 0
    assert existing_stg.annual_tuition_fee == 16800.0
    assert existing_stg.spring_tuition_fee == 21000.0
    assert "[PBSA_API, n=20]" in existing_stg.specialisation


@pytest.mark.asyncio
async def test_uni_halls_ingest_applies_5pct_diff_guard():
    fake_uni = SimpleNamespace(
        id="uni-1",
        name="Test Uni",
        country="United Kingdom",
        city="Leeds",
        qs_ranking=100,
        official_website="https://test.ac.uk",
        annual_accommodation_local=10000.0,
        accommodation_verified_at="2026-12-01T00:00:00Z",
    )
    db = _FakeAsyncDB(existing_rows=[fake_uni, fake_uni, None])
    payload = N8nAccommodationPayload(items=[
        # +3% shift -> skipped under +-5% guard
        N8nAccommodationItem(
            university_id="uni-1",
            raw_rent=10300.0,
            billing_unit="per_year",
            currency="GBP",
            source_type="UNI_HALLS",
            quote_snippet="Annual hall fee £10,300",
        ),
        # +10% shift -> staged
        N8nAccommodationItem(
            university_id="uni-1",
            raw_rent=11000.0,
            billing_unit="per_year",
            currency="GBP",
            source_type="UNI_HALLS",
            quote_snippet="Annual hall fee £11,000",
        ),
    ])
    with (
        patch("app.api.v1.endpoints.settings.load_settings", return_value={"n8n_workflow": {"auth_secret": ""}}),
        patch("app.services.currency_service.CurrencyService.convert", side_effect=lambda amt, _f, _t: round(amt * 118.0, 2)),
    ):
        res = await ingest_accommodation_from_n8n(payload=payload, x_n8n_secret=None, db=db)

    assert res["updated"] == 1
    assert res["skipped"] == 1
    assert res["quarantined"] == 0


def test_city_pbsa_workflow_json_valid_and_has_no_visa_floors():
    wf_path = Path(__file__).resolve().parents[2] / "n8n" / "rightfit-city-pbsa-workflow.json"
    data = json.loads(wf_path.read_text(encoding="utf-8"))
    assert "University Living" in data["name"]
    assert "AmberStudent" in data["name"]
    raw = wf_path.read_text(encoding="utf-8")
    assert "NON_RENT_MONTHLY" not in raw
    assert "VISA_FLOORS" not in raw
    assert "/api/v1/settings/city-living-benchmarks/ingest" in raw
    assert "universityliving.com" in raw
    assert "rightfit-amberstudent-partner-feed" in raw


@pytest.mark.asyncio
async def test_sync_city_living_skips_verified_before_limit():
    rows = [
        ("United Kingdom", "London", 65),
        ("United Arab Emirates", "Dubai", 24),
        ("United Kingdom", "Manchester", 12),
    ]

    class _SyncFakeResult:
        def all(self):
            return rows

    class _SyncFakeDB:
        async def execute(self, _stmt):
            return _SyncFakeResult()

        def add(self, _obj):
            pass

        async def commit(self):
            pass

    class _FakeResp:
        status_code = 404
        text = ""

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            self.requested = []

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url):
            self.requested.append(url)
            return _FakeResp()

    def _fake_bench(country, city):
        if city == "London":
            return {
                "currency": "GBP",
                "annual_accommodation_local": 15000.0,
                "living_source": "Verified Place Override",
            }
        return {
            "currency": "AED" if country == "United Arab Emirates" else "GBP",
            "annual_accommodation_local": 10000.0,
            "living_source": "City Tier Benchmark",
        }

    with (
        patch.object(AccommodationService, "get_live_accommodation_benchmark", side_effect=_fake_bench),
        patch("httpx.AsyncClient", _FakeClient),
    ):
        res = await sync_city_living_benchmarks(payload={"limit": 2, "allow_livingcost": True}, db=_SyncFakeDB(), current_user=None)

    assert res["skipped_verified"] == 1
    assert res["dispatched"] == 2
    assert [r["place"] for r in res["results"]] == ["Dubai, United Arab Emirates", "Manchester, United Kingdom"]
    assert "bypassed 1 verified overrides" in res["message"]


@pytest.mark.asyncio
async def test_sync_city_living_uses_university_living_by_default():
    ul_html = (
        '<script id="__NEXT_DATA__" type="application/json">'
        + json.dumps({
            "props": {
                "pageProps": {
                    "_cityData": {"nearByArea": [{"name": "Wembley"}, {"name": "Tooting"}]},
                    "_propertyInfo": {
                        "total": 2,
                        "properties": [
                            {
                                "_id": "p1",
                                "name": "Cedar Hall",
                                "baseCurrencyCode": "GBP",
                                "minPrice": 220,
                                "displayPrice": "£220/week",
                                "tenancyUnit": "weeks",
                                "isSoldOut": False,
                                "address": "141 Welham Road, Tooting, London SW17",
                            },
                            {
                                "_id": "p2",
                                "name": "Sterling Court",
                                "baseCurrencyCode": "GBP",
                                "minPrice": 280,
                                "displayPrice": "£280/week",
                                "tenancyUnit": "weeks",
                                "isSoldOut": False,
                                "address": "6 Lakeside Way, Wembley, London HA9",
                            },
                            {
                                "_id": "p3",
                                "name": "Sold Out Hall",
                                "baseCurrencyCode": "GBP",
                                "minPrice": 999,
                                "displayPrice": "£999/week",
                                "tenancyUnit": "weeks",
                                "isSoldOut": True,
                                "address": "Central London",
                            },
                        ],
                    },
                }
            }
        })
        + "</script>"
    )

    class _ULResult:
        def all(self):
            return [("United Kingdom", "London", 65)]

        def scalars(self):
            return _FakeScalars(None)

    class _ULDB:
        def __init__(self):
            self.added = []
            self.committed = False

        async def execute(self, _stmt):
            return _ULResult()

        def add(self, obj):
            self.added.append(obj)

        async def commit(self):
            self.committed = True

    class _ULResp:
        def __init__(self, status_code, text):
            self.status_code = status_code
            self.text = text

    class _ULClient:
        def __init__(self, *args, **kwargs):
            self.requested = []

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url):
            self.requested.append(url)
            if url.rstrip("/") == "https://www.universityliving.com":
                return _ULResp(200, '<a href="/united-kingdom/city/london">London</a>')
            assert "livingcost.org" not in url
            return _ULResp(200, ul_html)

    fake_bench = {
        "currency": "GBP",
        "annual_accommodation_local": 10000.0,  # +10% shift to £11,000/yr passes >20%-drop guardrail
        "non_rent_annual_local": 4200.0,
        "total_living_annual_local": 14200.0,
        "visa_floor_local": 14130.0,
        "living_source": "Verified Place Override",
    }
    db = _ULDB()
    with (
        patch("app.api.v1.endpoints.settings.load_settings", return_value={"n8n_workflow": {}}),
        patch.object(AccommodationService, "get_live_accommodation_benchmark", return_value=fake_bench),
        patch("app.services.currency_service.CurrencyService.convert", side_effect=lambda amt, _f, _t: round(amt * 118.0, 2)),
        patch("httpx.AsyncClient", _ULClient),
    ):
        res = await sync_city_living_benchmarks(payload={"country": "United Kingdom", "limit": 5}, db=db, current_user=None)

    assert res["source"] == "UNIVERSITY_LIVING"
    assert res["dispatched"] == 1
    assert res["updated"] == 1
    assert db.committed is True
    assert len(res["results"][0]["areas"]) == 2
    assert {a["area"] for a in res["results"][0]["areas"]} == {"Tooting", "Wembley"}
    assert "[UNIVERSITY_LIVING, n=2]" in db.added[0].specialisation


def test_pbsa_parser_helpers():
    assert normalize_currency_code("EURO") == "EUR"
    assert normalize_currency_code("pound") == "GBP"
    assert infer_billing_unit(display_price="€260/week", price_unit=None, tenancy_unit="weeks") == "per_week"
    assert infer_billing_unit(display_price="2995AED/month", price_unit=None, tenancy_unit="months") == "per_month"
    assert extract_area_from_address("141 Welham Road, Tooting, London SW17", city="London") == "Tooting"
    assert extract_area_from_address("Nazarethkirchstraße 51, 13347 Berlin, Germany", city="Berlin") is None
    assert extract_area_from_address("D01 W2R1, Dublin, Ireland", city="Dublin") is None
    assert extract_area_from_address("Capitol Tower, Barsha Heights, Dubai UAE", city="Dubai") == "Barsha Heights"
    assert resolve_university_living_url("Canada", "London") == "https://www.universityliving.com/canada/city/london-canada"
    assert resolve_university_living_url("United Kingdom", "London") == "https://www.universityliving.com/united-kingdom/city/london"

    de_html = (
        '<script id="__NEXT_DATA__" type="application/json">'
        + json.dumps({
            "props": {
                "pageProps": {
                    "_cityData": {},
                    "_propertyInfo": {
                        "total": 2,
                        "properties": [
                            {"_id": "d1", "baseCurrencyCode": "EURO", "minPrice": 700, "displayPrice": "€700/month", "address": "Wedding, Berlin, Germany"},
                            {"_id": "d2", "baseCurrencyCode": "EURO", "minPrice": 900, "displayPrice": "€900/month", "address": "Mitte, Berlin, Germany"},
                        ],
                    },
                }
            }
        })
        + "</script>"
    )
    parsed = parse_university_living_html(de_html, "Germany", "Berlin", "https://www.universityliving.com/germany/city/berlin")
    assert parsed is not None
    assert parsed["currency"] == "EUR"
    assert parsed["monthly_rent_local"] == 800.0
    assert parsed["provider"] == "UNIVERSITY_LIVING"
    assert {a["area"] for a in parsed["areas"]} == {"Wedding", "Mitte"}


def test_extract_livingcost_rent_usd_handles_live_format():
    sample = (
        "Cost of living rent, food, transport ... "
        "Rent & Utilities "
        "1 bedroom apartment in city Center, 40 m2 or 430 ft2 $2083 "
        "Cheap 1 bedroom apartment, 40 m2 or 430 ft2 $1266"
    )
    rent, quote = _extract_livingcost_rent_usd(sample)
    assert rent == 1266.0
    assert "1266" in quote

    ctr_only = "Rent & Utilities 1 bedroom apartment in city Center, 40 m2 or 430 ft2 $2083"
    rent2, quote2 = _extract_livingcost_rent_usd(ctr_only)
    assert rent2 == 2083.0
    assert "2083" in quote2


@pytest.mark.asyncio
async def test_resolve_livingcost_url_supports_regional_paths():
    class _IdxResp:
        status_code = 200
        text = (
            '<a href="https://livingcost.org/cost/united-kingdom/eng/london">London</a>'
            '<a href="https://livingcost.org/cost/united-kingdom/sct/edinburgh">Edinburgh</a>'
        )

    class _IdxClient:
        def __init__(self):
            self.calls = 0

        async def get(self, _url):
            self.calls += 1
            return _IdxResp()

    client = _IdxClient()
    cache = {}
    london = await _resolve_livingcost_url(client, "united-kingdom", "london", cache)
    edinburgh = await _resolve_livingcost_url(client, "united-kingdom", "edinburgh", cache)
    sydney = await _resolve_livingcost_url(client, "australia", "sydney", cache)
    assert london == "https://livingcost.org/cost/united-kingdom/eng/london"
    assert edinburgh == "https://livingcost.org/cost/united-kingdom/sct/edinburgh"
    assert sydney == "https://livingcost.org/cost/australia/sydney"
    assert client.calls == 1  # cached per country


def test_fx_baselines_and_unknown_currency_guard():
    from app.services.currency_service import CurrencyService

    with patch.object(CurrencyService, "_cached_rates", None):
        # Ensure non-USD benchmark currencies never silently fall back to USD (~92.47)
        assert 0.1 < CurrencyService.get_rate_to_inr("HUF") < 1.0
        assert 1.0 < CurrencyService.get_rate_to_inr("THB") < 5.0
        assert 0.5 < CurrencyService.get_rate_to_inr("TRY") < 5.0
        assert 40.0 < CurrencyService.get_rate_to_inr("NZD") < 55.0
        assert CurrencyService.convert(1000.0, "HUF", "INR") < 1000.0

        with pytest.raises(ValueError):
            CurrencyService.get_rate_to_inr("ZZZ")
        with pytest.raises(ValueError):
            CurrencyService.convert(100.0, "ZZZ", "INR")
        with pytest.raises(ValueError):
            CurrencyService.convert(100.0, "USD", "ZZZ")


def test_ireland_maynooth_and_leinster_not_mapped_to_dublin():
    maynooth = resolve_university_living_url("Ireland", "Maynooth")
    leinster = resolve_university_living_url("Ireland", "Leinster")
    dublin = resolve_university_living_url("Ireland", "Dublin")
    assert "dublin" not in (maynooth or "").lower()
    assert "dublin" not in (leinster or "").lower()
    assert "dublin" in (dublin or "").lower()
