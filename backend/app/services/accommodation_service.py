import os
import re
import json
import math
from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timezone
from app.services.currency_service import CurrencyService

TRUSTED_ACCOM_SOURCES = frozenset({"PBSA_API", "UNI_HALLS", "PARTNER_SHEET"})


def should_stage_living_diff(
    existing_annual_local: float,
    living_source: str,
    new_annual_local: float,
    source_type: str,
    visa_floor_local: float = 0.0,
) -> Tuple[str, float]:
    """
    Trust-based accommodation / living diff guard.

    Compares like-for-like annual figures (rent vs. rent when visa_floor_local=0,
    or total living vs. total living when visa_floor_local>0):
    - Untrusted sources (e.g. LIVINGCOST) cannot overwrite Verified Place Override rows.
    - Trusted sources (PBSA_API, UNI_HALLS, PARTNER_SHEET) can propose updates when
      the change exceeds +-5%.
    - Non-finite or non-positive values are quarantined.
    """
    try:
        raw_new = float(new_annual_local)
        old_val = float(existing_annual_local or 0.0)
        floor_val = float(visa_floor_local or 0.0)
    except (TypeError, ValueError):
        return "QUARANTINED", float(existing_annual_local or 0.0)

    if not math.isfinite(raw_new) or raw_new <= 0:
        return "QUARANTINED", old_val
    if not math.isfinite(old_val) or old_val < 0:
        old_val = 0.0
    if not math.isfinite(floor_val) or floor_val < 0:
        floor_val = 0.0

    clamped = max(raw_new, floor_val)
    src_norm = (source_type or "").strip().upper()
    is_override = (living_source or "").strip() == "Verified Place Override"

    if is_override and src_norm not in TRUSTED_ACCOM_SOURCES:
        return "SKIPPED_VERIFIED_OVERRIDE", old_val

    if old_val > 0 and clamped < old_val * 0.80:
        return "QUARANTINED_DROP_GT_20PCT", old_val

    if old_val > 0 and abs(clamped - old_val) / old_val <= 0.05:
        return "SKIPPED_NO_SIGNIFICANT_CHANGE", old_val

    return "PENDING_ACC_REVIEW", round(clamped, 2)


class AccommodationService:
    """
    Live real-time accommodation and student living cost engine.
    Calculates dynamic housing costs across 100+ global university hubs
    using real CSV dataset benchmarks and live forex exchange rates.
    """

    # Real CSV-derived destination benchmarks
    DESTINATION_BENCHMARKS: Dict[str, Dict[str, Any]] = {
        "United Kingdom": {
            "currency": "GBP",
            "base_monthly_rent_outer": 552.25,
            "base_monthly_rent_london": 827.50,
            "monthly_range_inr": "₹1,07,600 – ₹1,40,500",
            "annual_living_range_inr": "₹12,92,000 – ₹16,86,000",
            "housing_model": "University Halls & PBSA (Unite, iQ)",
            "visa_housing_requirement": "UKVI Mandate (eff. Nov 30, 2026): £14,130/yr London (£1,570/mo x 9); £10,827/yr Outside London (£1,203/mo x 9).",
            "utilities_monthly_local": 75.0,
            "food_monthly_local": 195.0,
            "transport_monthly_local": 80.0
        },
        "United States": {
            "currency": "USD",
            "base_monthly_rent_outer": 950.0,
            "base_monthly_rent_metro": 1450.0,
            "monthly_range_inr": "₹80,000 – ₹2,07,100",
            "annual_living_range_inr": "₹14,40,000 – ₹31,08,000",
            "housing_model": "On-campus Dorms & Off-campus PBSA",
            "visa_housing_requirement": "US I-20 Mandated Living Funds: ~$17,000 – $22,000/academic year.",
            "utilities_monthly_local": 100.0,
            "food_monthly_local": 300.0,
            "transport_monthly_local": 100.0
        },
        "Germany": {
            "currency": "EUR",
            "base_monthly_rent_outer": 677.0,
            "base_monthly_rent_metro": 677.0,
            "monthly_range_inr": "₹99,000",
            "annual_living_range_inr": "₹11,90,000",
            "housing_model": "Studentenwerk Dorms & WG Shared Flats",
            "visa_housing_requirement": "German Visa Sperrkonto Requirement: €11,904/year in statutory blocked account.",
            "utilities_monthly_local": 80.0,
            "food_monthly_local": 200.0,
            "transport_monthly_local": 35.0  # Subsidized Semesterticket
        },
        "Ireland": {
            "currency": "EUR",
            "base_monthly_rent_outer": 650.0,
            "base_monthly_rent_dublin": 850.0,
            "monthly_range_inr": "₹65,000 – ₹1,60,000",
            "annual_living_range_inr": "₹9,00,000 – ₹19,00,000",
            "housing_model": "On-campus & Off-campus PBSA (Yugo, Aparto)",
            "visa_housing_requirement": "Irish Immigration Service Requirement: €10,000/year verified proof of living funds.",
            "utilities_monthly_local": 90.0,
            "food_monthly_local": 220.0,
            "transport_monthly_local": 75.0
        },
        "Canada": {
            "currency": "CAD",
            "base_monthly_rent_outer": 1469.0,
            "base_monthly_rent_metro": 1469.0,
            "monthly_range_inr": "₹1,26,000",
            "annual_living_range_inr": "₹15,12,000",
            "housing_model": "On-campus Residences & Off-campus Homestays",
            "visa_housing_requirement": "IRCC Mandated Cost of Living (eff. Sept 1, 2026): CA$23,448/year required for study permit issuance.",
            "utilities_monthly_local": 85.0,
            "food_monthly_local": 300.0,
            "transport_monthly_local": 100.0
        },
        "Australia": {
            "currency": "AUD",
            "base_monthly_rent_outer": 1905.83,
            "base_monthly_rent_metro": 1905.83,
            "monthly_range_inr": "₹1,49,500",
            "annual_living_range_inr": "₹17,95,000",
            "housing_model": "Residential Colleges & PBSA (Scape, Iglu)",
            "visa_housing_requirement": "Australia Migration Living Cost (DHA Subclass 500): AU$29,710/year proof of funds requirement.",
            "utilities_monthly_local": 100.0,
            "food_monthly_local": 350.0,
            "transport_monthly_local": 120.0
        },
        "United Arab Emirates": {
            "currency": "AED",
            "base_monthly_rent_outer": 2400.0,
            "base_monthly_rent_metro": 3350.0,
            "monthly_range_inr": "₹46,100 – ₹1,15,300",
            "annual_living_range_inr": "₹8,28,000 – ₹17,28,000",
            "housing_model": "On-campus Dorms & The Myriad",
            "visa_housing_requirement": "UAE Student Residence Visa proof of tenancy or university lodging sponsorship.",
            "utilities_monthly_local": 250.0,
            "food_monthly_local": 800.0,
            "transport_monthly_local": 300.0
        },
        "France": {
            "currency": "EUR",
            "base_monthly_rent_outer": 600.0,
            "base_monthly_rent_metro": 950.0,
            "housing_model": "CROUS Residences & Shared Apartments",
            "visa_housing_requirement": "Campus France / VLS-TS Requirement (eff. Aug 1, 2026): €877.50/month (€10,530/year) proof of means.",
            "utilities_monthly_local": 80.0,
            "food_monthly_local": 250.0,
            "transport_monthly_local": 50.0
        },
        "Netherlands": {
            "currency": "EUR",
            "base_monthly_rent_outer": 750.0,
            "base_monthly_rent_metro": 950.0,
            "housing_model": "Student Housing (DUWO / SSH) & Shared Flats",
            "visa_housing_requirement": "Dutch IND 2026 Norm: €1,130.77/month (€13,569.24/year) mandatory study living funds.",
            "utilities_monthly_local": 90.0,
            "food_monthly_local": 240.0,
            "transport_monthly_local": 60.0
        },
        "Georgia": {
            "currency": "USD",
            "base_monthly_rent_outer": 450.0,
            "base_monthly_rent_metro": 600.0,
            "housing_model": "Shared Student Apartments & Hostels",
            "visa_housing_requirement": "Georgia Student Residence Permit living cost benchmark (~$700–$950/month).",
            "utilities_monthly_local": 60.0,
            "food_monthly_local": 200.0,
            "transport_monthly_local": 30.0
        },
        "Singapore": {
            "currency": "SGD",
            "base_monthly_rent_outer": 1100.0,
            "base_monthly_rent_metro": 1400.0,
            "housing_model": "University Hostels & Private Shared Flats",
            "visa_housing_requirement": "Singapore ICA Student Pass living cost benchmark: ~S$1,500–S$2,000/month.",
            "utilities_monthly_local": 100.0,
            "food_monthly_local": 450.0,
            "transport_monthly_local": 120.0
        },
        "New Zealand": {
            "currency": "NZD",
            "base_monthly_rent_outer": 1100.0,
            "base_monthly_rent_metro": 1350.0,
            "housing_model": "University Halls & Shared Flats",
            "visa_housing_requirement": "Immigration NZ Requirement: NZ$20,000/year proof of living funds.",
            "utilities_monthly_local": 120.0,
            "food_monthly_local": 350.0,
            "transport_monthly_local": 120.0
        },
        "Malaysia": {
            "currency": "MYR",
            "base_monthly_rent_outer": 1200.0,
            "base_monthly_rent_metro": 1800.0,
            "housing_model": "University Hostels & Student Condos",
            "visa_housing_requirement": "EMGS Malaysia living cost estimate: ~MYR 2,000–3,000/month.",
            "utilities_monthly_local": 150.0,
            "food_monthly_local": 800.0,
            "transport_monthly_local": 150.0
        },
        "Switzerland": {
            "currency": "CHF",
            "base_monthly_rent_outer": 850.0,
            "base_monthly_rent_metro": 1200.0,
            "housing_model": "Student Housing Cooperatives (WOKO / Juwo)",
            "visa_housing_requirement": "Swiss Student Visa Requirement: CHF 21,000/year proof of funds.",
            "utilities_monthly_local": 100.0,
            "food_monthly_local": 450.0,
            "transport_monthly_local": 85.0
        },
        "India": {
            "currency": "INR",
            "base_monthly_rent_outer": 12000.0,
            "base_monthly_rent_metro": 20000.0,
            "housing_model": "Campus Hostels & PG Accommodations",
            "visa_housing_requirement": "Domestic / Transnational campus living benchmark.",
            "utilities_monthly_local": 2500.0,
            "food_monthly_local": 6000.0,
            "transport_monthly_local": 2000.0
        },
        "Spain": {
            "currency": "EUR",
            "base_monthly_rent_outer": 550.0,
            "base_monthly_rent_metro": 850.0,
            "housing_model": "Student Residences & Shared Flats",
            "visa_housing_requirement": "Spanish IPREM Student Visa Proof: ~€600/month (€7,200/year) minimum living funds.",
            "utilities_monthly_local": 80.0,
            "food_monthly_local": 220.0,
            "transport_monthly_local": 45.0
        },
        "Italy": {
            "currency": "EUR",
            "base_monthly_rent_outer": 500.0,
            "base_monthly_rent_metro": 800.0,
            "housing_model": "University Dorms & Shared Apartments",
            "visa_housing_requirement": "Italian Student Visa Proof: ~€6,080–€8,000/year living means.",
            "utilities_monthly_local": 80.0,
            "food_monthly_local": 220.0,
            "transport_monthly_local": 40.0
        },
        "Sweden": {
            "currency": "SEK",
            "base_monthly_rent_outer": 5000.0,
            "base_monthly_rent_metro": 7500.0,
            "housing_model": "Student Corridor Rooms & Shared Flats",
            "visa_housing_requirement": "Swedish Migration Agency Requirement: SEK 10,584/month living funds.",
            "utilities_monthly_local": 500.0,
            "food_monthly_local": 2800.0,
            "transport_monthly_local": 700.0
        },
        "Denmark": {
            "currency": "DKK",
            "base_monthly_rent_outer": 4500.0,
            "base_monthly_rent_metro": 6500.0,
            "housing_model": "Kollegier Student Housing & Shared Flats",
            "visa_housing_requirement": "Danish Student Residence living benchmark (~DKK 6,820/month).",
            "utilities_monthly_local": 500.0,
            "food_monthly_local": 2200.0,
            "transport_monthly_local": 400.0
        },
        "Japan": {
            "currency": "JPY",
            "base_monthly_rent_outer": 55000.0,
            "base_monthly_rent_metro": 85000.0,
            "housing_model": "University Dorms & Share Houses",
            "visa_housing_requirement": "Japan COE Financial Proof: ~JPY 1,200,000–1,800,000/year living expenses.",
            "utilities_monthly_local": 10000.0,
            "food_monthly_local": 35000.0,
            "transport_monthly_local": 10000.0
        },
        "South Korea": {
            "currency": "KRW",
            "base_monthly_rent_outer": 450000.0,
            "base_monthly_rent_metro": 700000.0,
            "housing_model": "University Dorms, Officetels & Goshiwons",
            "visa_housing_requirement": "South Korea D-2 Visa living proof (~USD 10,000–15,000/year equivalent).",
            "utilities_monthly_local": 80000.0,
            "food_monthly_local": 350000.0,
            "transport_monthly_local": 60000.0
        },
        "China": {
            "currency": "CNY",
            "base_monthly_rent_outer": 1800.0,
            "base_monthly_rent_metro": 3500.0,
            "housing_model": "On-campus International Student Dorms",
            "visa_housing_requirement": "China X1 Visa living cost benchmark (~CNY 3,000–5,000/month).",
            "utilities_monthly_local": 300.0,
            "food_monthly_local": 1500.0,
            "transport_monthly_local": 200.0
        },
        "Hungary": {
            "currency": "HUF",
            "base_monthly_rent_outer": 110000.0,
            "base_monthly_rent_metro": 180000.0,
            "housing_model": "Student Hostels & Shared Flats",
            "visa_housing_requirement": "Hungary Student Residence living benchmark (~HUF 250,000–350,000/month).",
            "utilities_monthly_local": 30000.0,
            "food_monthly_local": 90000.0,
            "transport_monthly_local": 10000.0
        },
        "Turkey": {
            "currency": "TRY",
            "base_monthly_rent_outer": 10000.0,
            "base_monthly_rent_metro": 18000.0,
            "housing_model": "Private Student Dorms & Shared Flats",
            "visa_housing_requirement": "Turkey Student Residence living benchmark.",
            "utilities_monthly_local": 2000.0,
            "food_monthly_local": 6000.0,
            "transport_monthly_local": 1000.0
        },
        "Poland": {
            "currency": "PLN",
            "base_monthly_rent_outer": 1400.0,
            "base_monthly_rent_metro": 2200.0,
            "housing_model": "University Dorms & Shared Flats",
            "visa_housing_requirement": "Poland National Visa Proof: PLN 776/mo + actual housing cost.",
            "utilities_monthly_local": 300.0,
            "food_monthly_local": 900.0,
            "transport_monthly_local": 120.0
        },
        "Thailand": {
            "currency": "THB",
            "base_monthly_rent_outer": 8000.0,
            "base_monthly_rent_metro": 14000.0,
            "housing_model": "Campus Condos & Student Apartments",
            "visa_housing_requirement": "Thailand ED Visa living cost benchmark.",
            "utilities_monthly_local": 1500.0,
            "food_monthly_local": 6000.0,
            "transport_monthly_local": 1000.0
        },
    }

    COUNTRY_CITY_TIERS: Dict[str, Dict[str, tuple]] = {
        "United Kingdom": {
            "t1": ("london",),
            "t2": ("edinburgh", "manchester", "bristol", "oxford", "cambridge", "birmingham", "leeds", "glasgow", "bath", "brighton", "york", "reading", "st andrews"),
        },
        "United States": {
            "t1": ("new york", "manhattan", "brooklyn", "boston", "cambridge", "san francisco", "berkeley", "palo alto", "stanford", "san jose", "oakland", "los angeles"),
            "t2": ("chicago", "seattle", "austin", "atlanta", "san diego", "miami", "washington", "philadelphia"),
        },
        "Canada": {
            "t1": ("toronto", "vancouver", "burnaby", "new westminster"),
            "t2": ("ottawa", "calgary", "victoria", "waterloo", "halifax", "montreal", "edmonton", "hamilton", "london", "cambridge", "guelph", "kingston"),
        },
        "Australia": {
            "t1": ("sydney", "melbourne"),
            "t2": ("brisbane", "perth", "canberra", "adelaide", "gold coast"),
        },
        "Germany": {
            "t1": ("munich", "münchen", "frankfurt"),
            "t2": ("berlin", "hamburg", "stuttgart", "heidelberg", "cologne", "düsseldorf"),
        },
        "Ireland": {
            "t1": ("dublin",),
            "t2": ("cork", "galway", "limerick", "maynooth"),
        },
        "United Arab Emirates": {
            "t1": ("dubai",),
            "t2": ("abu dhabi",),
        },
        "France": {
            "t1": ("paris", "île-de-france", "ile-de-france"),
            "t2": ("lyon", "toulouse", "nice", "bordeaux"),
        },
        "Netherlands": {
            "t1": ("amsterdam", "rotterdam", "utrecht"),
            "t2": ("enschede", "delft", "eindhoven", "groningen"),
        },
        "Japan": {
            "t1": ("tokyo",),
            "t2": ("osaka", "kyoto"),
        },
        "South Korea": {
            "t1": ("seoul",),
            "t2": ("busan", "incheon"),
        },
        "Turkey": {
            "t1": ("istanbul", "i\u0307stanbul"),
            "t2": ("ankara", "izmir"),
        },
        "Thailand": {
            "t1": ("bangkok",),
            "t2": ("chiang mai", "pathum thani"),
        },
        "Hungary": {
            "t1": ("budapest",),
            "t2": ("debrecen", "szeged", "pecs", "pécs"),
        },
    }

    # Specific verified university accommodation figures from QS & Edvoy CSVs
    VERIFIED_UNI_ACCOMMODATION: Dict[str, Dict[str, Any]] = {
        "Massachusetts Institute of Technology (MIT)": {"annual_local": 16590.0, "currency": "USD"},
        "Imperial College London": {"annual_local": 13340.0, "currency": "GBP"},
        "University of Oxford": {"annual_local": 12080.0, "currency": "GBP"},
        "University of Cambridge": {"annual_local": 10700.0, "currency": "GBP"},
        "University of Leeds": {"annual_local": 7030.0, "currency": "GBP"},
        "Northumbria University": {"annual_local": 6400.0, "currency": "GBP"},
        "Keele University": {"annual_local": 5850.0, "currency": "GBP"},
        "Coventry University": {"annual_local": 6100.0, "currency": "GBP"},
        "Technical University of Munich": {"annual_local": 7200.0, "currency": "EUR"},
        "Ludwig-Maximilians-Universität München": {"annual_local": 7200.0, "currency": "EUR"},
        "Trinity College Dublin": {"annual_local": 10200.0, "currency": "EUR"},
        "National College of Ireland": {"annual_local": 8400.0, "currency": "EUR"},
        "University of Windsor": {"annual_local": 9500.0, "currency": "CAD"},
        "Deakin University": {"annual_local": 13200.0, "currency": "AUD"},
        "Global Banking School Dubai": {"annual_local": 36000.0, "currency": "AED"}
    }

    @staticmethod
    def _load_city_overrides() -> Dict[str, Dict[str, Any]]:
        settings_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../data/system_settings.json"))
        if not os.path.exists(settings_path):
            return {}
        try:
            with open(settings_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            overrides = data.get("city_living_benchmarks")
            return overrides if isinstance(overrides, dict) else {}
        except Exception:
            return {}

    @classmethod
    def get_live_accommodation_benchmark(
        cls,
        country: str,
        city: Optional[str] = None,
        university_name: Optional[str] = None,
        verified_annual_local: Optional[float] = None,
        verified_currency: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Dynamically computes place (city/country) living costs and converts to INR at live forex rates.
        """
        clean_country = (country or "").strip()
        bench = cls.DESTINATION_BENCHMARKS.get(clean_country)
        if not bench and clean_country in ("Spain", "Italy", "Austria", "Finland", "Cyprus", "Malta", "Greece", "Latvia", "Lithuania", "Hungary"):
            bench = {
                "currency": "EUR",
                "base_monthly_rent_outer": 550.0,
                "base_monthly_rent_metro": 800.0,
                "housing_model": "Student Residences & Shared Flats",
                "visa_housing_requirement": "National Student Visa living-means proof (~€7,500–€10,800/year).",
                "utilities_monthly_local": 80.0,
                "food_monthly_local": 220.0,
                "transport_monthly_local": 45.0,
            }
        elif not bench:
            bench = {
                "currency": "USD",
                "base_monthly_rent_outer": 750.0,
                "base_monthly_rent_metro": 1050.0,
                "housing_model": "University Hostels & Shared Flats",
                "visa_housing_requirement": "Standard international student living cost benchmark.",
                "utilities_monthly_local": 80.0,
                "food_monthly_local": 250.0,
                "transport_monthly_local": 60.0,
            }
            clean_country = clean_country or "International"

        curr = bench["currency"]
        raw_city = (city or "").lower().strip()
        city_str = re.sub(r",\s*(england|scotland|wales|ireland|uk)$", "", raw_city).strip()
        city_str = city_str.split(",")[0].strip()

        if city_str in ("online", "remote", "distance"):
            return {
                "country": clean_country,
                "city": city or "Online",
                "university": university_name or "Target University",
                "currency": curr,
                "currency_symbol": CurrencyService.get_currency_symbol(curr),
                "live_fx_rate_to_inr": CurrencyService.get_rate_to_inr(curr),
                "monthly_accommodation_local": 0.0,
                "monthly_accommodation_inr": 0.0,
                "annual_accommodation_local": 0.0,
                "annual_accommodation_inr": 0.0,
                "non_rent_annual_local": 0.0,
                "total_living_annual_local": 0.0,
                "total_living_annual_inr": 0.0,
                "visa_floor_local": 0.0,
                "monthly_range_inr": "₹0 / mo (Online)",
                "annual_living_range_inr": "₹0",
                "housing_model": "Online / Distance Learning (No Relocation Cost)",
                "living_source": "Online Exempt",
                "visa_housing_requirement": "No relocation or student visa living-funds required for online delivery.",
                "is_live": True,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

        overrides = cls._load_city_overrides()
        c_tiers = cls.COUNTRY_CITY_TIERS.get(clean_country, {})
        t1_list = c_tiers.get("t1", ())
        t2_list = c_tiers.get("t2", ())

        if city_str in ("", "central", "main") and university_name:
            u_low = university_name.lower()
            for cand in list(t1_list) + list(t2_list):
                if re.search(rf"\b{re.escape(cand)}\b", u_low):
                    city_str = cand
                    break

        ov_key = f"{clean_country.lower()}::{city_str}"
        city_override = overrides.get(ov_key) or overrides.get(f"{clean_country.lower()}::{raw_city}")

        uni_acc = None
        if university_name:
            u_low = university_name.strip().lower()
            for k_uni, v_uni in cls.VERIFIED_UNI_ACCOMMODATION.items():
                if k_uni.lower() == u_low or k_uni.lower() in u_low:
                    uni_acc = v_uni
                    break

        living_source = "City Tier Benchmark"
        if uni_acc and (uni_acc.get("currency") == curr) and float(uni_acc.get("annual_local") or 0) > 0:
            annual_local = round(float(uni_acc["annual_local"]), 2)
            monthly_local = round(annual_local / 12.0, 2)
            living_source = "Verified University Accommodation"
        elif isinstance(city_override, dict) and float(city_override.get("monthly_rent_local") or 0) > 0:
            monthly_local = round(float(city_override["monthly_rent_local"]), 2)
            annual_local = round(monthly_local * 12.0, 2)
            living_source = "Verified Place Override"
        else:
            is_t1 = any(city_str == m or city_str.startswith(m + " ") for m in t1_list)
            is_t2 = (not is_t1) and any(city_str == m or city_str.startswith(m + " ") for m in t2_list)

            city_rent_table = {
                "United Kingdom": (1250.0, 820.0, 650.0),
                "United States": (1550.0, 1150.0, 900.0),
                "Germany": (885.0, 775.0, 677.0),
                "Ireland": (850.0, 660.0, 540.0),
                "Canada": (1920.0, 1610.0, 1469.0),
                "Australia": (2380.0, 2090.0, 1905.83),
                "United Arab Emirates": (3350.0, 2850.0, 2400.0),
            }
            t1_r, t2_r, t3_r = city_rent_table.get(
                clean_country,
                (
                    bench.get("base_monthly_rent_london") or bench.get("base_monthly_rent_metro") or 950.0,
                    round((bench.get("base_monthly_rent_outer", 750.0) + (bench.get("base_monthly_rent_metro") or 950.0)) / 2.0, 2),
                    bench.get("base_monthly_rent_outer", 750.0),
                ),
            )
            monthly_local = t1_r if is_t1 else (t2_r if is_t2 else t3_r)
            annual_local = round(monthly_local * 12.0, 2)

        # Apply Live Real-Time Currency Conversion
        fx_rate = CurrencyService.get_rate_to_inr(curr)
        monthly_inr = round(monthly_local * fx_rate, 2)
        annual_inr = round(annual_local * fx_rate, 2)

        # Live utilities and total living cost
        food_annual_local = bench.get("food_monthly_local", 200.0) * 12.0
        util_annual_local = bench.get("utilities_monthly_local", 80.0) * 12.0
        trans_annual_local = bench.get("transport_monthly_local", 100.0) * 12.0
        non_rent_annual_local = round(food_annual_local + util_annual_local + trans_annual_local, 2)

        total_living_annual_local = annual_local + non_rent_annual_local
        visa_floors = {
            "Australia": 29710.0,
            "Canada": 23448.0,
            "Germany": 11904.0,
            "Ireland": 10000.0,
            "United Kingdom": 14130.0 if city_str == "london" else 10827.0,
            "New Zealand": 20000.0,
            "Switzerland": 21000.0,
            "France": 10530.0,
            "Netherlands": 13569.24,
        }
        floor_local = visa_floors.get(clean_country)
        if floor_local and total_living_annual_local < floor_local:
            total_living_annual_local = floor_local
        total_living_annual_inr = round(total_living_annual_local * fx_rate, 2)

        return {
            "country": clean_country,
            "city": city or "Central",
            "university": university_name or "Target University",
            "currency": curr,
            "currency_symbol": CurrencyService.get_currency_symbol(curr),
            "live_fx_rate_to_inr": fx_rate,
            "monthly_accommodation_local": monthly_local,
            "monthly_accommodation_inr": monthly_inr,
            "annual_accommodation_local": annual_local,
            "annual_accommodation_inr": annual_inr,
            "non_rent_annual_local": non_rent_annual_local,
            "total_living_annual_local": total_living_annual_local,
            "total_living_annual_inr": total_living_annual_inr,
            "visa_floor_local": floor_local or 0.0,
            "monthly_range_inr": f"₹{round(monthly_local * fx_rate):,.0f} / mo",
            "annual_living_range_inr": f"₹{round(total_living_annual_inr):,.0f}",
            "housing_model": bench["housing_model"],
            "living_source": living_source,
            "source_url": (city_override.get("source_url") if isinstance(city_override, dict) else None),
            "visa_housing_requirement": bench["visa_housing_requirement"],
            "is_live": True,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
