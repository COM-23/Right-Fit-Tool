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

    fake_bench = {
        "currency": "GBP",
        "annual_accommodation_local": 10000.0,
        "non_rent_annual_local": 4200.0,
        "total_living_annual_local": 14200.0,
        "visa_floor_local": 10827.0,
        "living_source": "Verified Place Override",
    }

    with (
        patch("app.api.v1.endpoints.settings.load_settings", return_value={"n8n_workflow": {"auth_secret": "s"}}),
        patch.object(AccommodationService, "get_live_accommodation_benchmark", return_value=fake_bench),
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
    assert data["name"] == "Right Fit - City PBSA Live Student Rent Sync"
    raw = wf_path.read_text(encoding="utf-8")
    assert "NON_RENT_MONTHLY" not in raw
    assert "VISA_FLOORS" not in raw
    assert "/api/v1/settings/city-living-benchmarks/ingest" in raw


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
async def test_sync_city_living_blocks_livingcost_by_default():
    class _MetaResult:
        def all(self):
            return [("United Kingdom", "London", 65)]

    class _MetaDB:
        async def execute(self, _stmt):
            return _MetaResult()

    with patch("app.api.v1.endpoints.settings.load_settings", return_value={"n8n_workflow": {}}):
        res = await sync_city_living_benchmarks(payload={"limit": 5}, db=_MetaDB(), current_user=None)

    assert res["status"] == "disabled_crowdsourced"
    assert res["dispatched"] == 0
    assert res["updated"] == 0
    assert res["source"] == "PBSA_REQUIRED"
    assert "livingcost.org" in res["message"]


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
