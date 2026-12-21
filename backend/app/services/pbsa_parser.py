import json
import re
import statistics
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple


COUNTRY_NAME_TO_UL_SLUG: Dict[str, str] = {
    "united kingdom": "united-kingdom",
    "united states": "united-states",
    "australia": "australia",
    "canada": "canada",
    "ireland": "ireland",
    "germany": "germany",
    "united arab emirates": "united-arab-emirates",
    "france": "france",
    "italy": "italy",
    "spain": "spain",
}

CURRENCY_ALIASES: Dict[str, str] = {
    "EURO": "EUR",
    "EUROS": "EUR",
    "POUND": "GBP",
    "POUNDS": "GBP",
    "DOLLAR": "USD",
    "DOLLARS": "USD",
    "DIRHAM": "AED",
    "DIRHAMS": "AED",
}

# Disambiguate cities whose University Living slugs include a country suffix, numeric suffix,
# or campus suburb / region names mapped to their parent PBSA metro hub.
# Keys MUST use hyphenated slugs matching (c_slug, raw_slug).
UL_CITY_SLUG_OVERRIDES: Dict[Tuple[str, str], str] = {
    ("canada", "london"): "london-canada",
    ("canada", "kingston"): "kingston-canada",
    ("canada", "halifax"): "halifax-2",
    ("canada", "hamilton"): "hamilton-2",
    ("australia", "newcastle"): "newcastle-2",
    # UK campus towns / suburbs
    ("united-kingdom", "falmer"): "brighton",
    ("united-kingdom", "salford"): "manchester",
    ("united-kingdom", "egham"): "london",
    ("united-kingdom", "uxbridge"): "london",
    ("united-kingdom", "kingston-upon-thames"): "london",
    ("united-kingdom", "twickenham"): "london",
    ("united-kingdom", "greenwich"): "london",
    ("united-kingdom", "heslington"): "york",
    ("united-kingdom", "bailrigg"): "lancaster",
    ("united-kingdom", "surrey"): "guildford",
    ("united-kingdom", "brighton-and-hove"): "brighton",
    # Australia campus suburbs / state labels
    ("australia", "camperdown"): "sydney",
    ("australia", "kensington"): "sydney",
    ("australia", "macquarie-park"): "sydney",
    ("australia", "north-ryde"): "sydney",
    ("australia", "parramatta"): "sydney",
    ("australia", "ultimo"): "sydney",
    ("australia", "new-south-wales"): "sydney",
    ("australia", "clayton"): "melbourne",
    ("australia", "burwood"): "melbourne",
    ("australia", "parkville"): "melbourne",
    ("australia", "carlton"): "melbourne",
    ("australia", "hawthorn"): "melbourne",
    ("australia", "victoria"): "melbourne",
    ("australia", "st-lucia"): "brisbane",
    ("australia", "kelvin-grove"): "brisbane",
    ("australia", "nathan"): "brisbane",
    ("australia", "queensland"): "brisbane",
    ("australia", "crawley"): "perth",
    ("australia", "bentley"): "perth",
    ("australia", "western-australia"): "perth",
    ("australia", "bedford-park"): "adelaide",
    # Ireland suburbs / region labels
    ("ireland", "leinster"): "dublin",
    ("ireland", "blackrock"): "dublin",
    ("ireland", "glasnevin"): "dublin",
    ("ireland", "maynooth"): "dublin",
    # UAE free-zone education hubs
    ("united-arab-emirates", "dubai-knowledge-park"): "dubai",
    ("united-arab-emirates", "dubai-international-academic-city"): "dubai",
    ("united-arab-emirates", "knowledge-village"): "dubai",
    ("united-arab-emirates", "academic-city"): "dubai",
    # France metro labels
    ("france", "le-de-france"): "paris",
    ("france", "ile-de-france"): "paris",
    ("france", "saint-denis"): "paris",
    ("france", "nanterre"): "paris",
}


def normalize_currency_code(raw: Optional[str]) -> str:
    code = (raw or "").strip().upper()
    return CURRENCY_ALIASES.get(code, code)


def infer_billing_unit(
    display_price: Optional[str] = None,
    price_unit: Optional[str] = None,
    tenancy_unit: Optional[str] = None,
) -> Optional[str]:
    for candidate in (price_unit, display_price, tenancy_unit):
        s = str(candidate or "").lower()
        if not s:
            continue
        if "week" in s or "/wk" in s or " pw" in s or "p/w" in s:
            return "per_week"
        if "month" in s or "/mo" in s or " pm" in s or "p/m" in s:
            return "per_month"
        if "sem" in s:
            return "per_semester"
        if "year" in s or "annual" in s or "p.a" in s:
            return "per_year"
    return None


_FULL_YEAR_WEEKLY_COUNTRIES = frozenset({"australia", "new zealand", "united states", "canada"})


def _to_annual_rent(amount: float, billing_unit: str, country_name: str = "") -> Optional[float]:
    if not amount or amount <= 0:
        return None
    if billing_unit == "per_week":
        # AU/NZ/US/CA student leases are typically 52-week contracts; UK/IE academic-year PBSA is ~44 weeks
        weeks = 52.0 if (country_name or "").strip().lower() in _FULL_YEAR_WEEKLY_COUNTRIES else 44.0
        return amount * weeks
    if billing_unit == "per_month":
        return amount * 12.0
    if billing_unit == "per_semester":
        return amount * 2.0
    if billing_unit == "per_year":
        return amount
    return None


def extract_area_from_address(address: Optional[str], city: str = "", known_areas: Optional[List[str]] = None) -> Optional[str]:
    """Derive a readable neighbourhood/area inside a city from listing address or known area names."""
    addr = str(address or "").strip()
    if not addr:
        return None

    # 1. Prefer matching curated nearByArea / neighbourhood labels when present
    if known_areas:
        addr_low = addr.lower()
        for area in known_areas:
            a = area.strip()
            if len(a) >= 4 and a.lower() != city.lower() and a.lower() in addr_low:
                return a

    # 2. Fallback: pick the most informative comma-separated segment before the city/country/postcode
    parts = [p.strip(" -") for p in addr.split(",") if p.strip()]
    city_low = city.strip().lower()
    skip_tokens = {
        city_low,
        "united kingdom", "uk", "england", "scotland", "wales", "ireland",
        "australia", "nsw", "vic", "qld", "canada", "germany", "france",
        "spain", "italy", "netherlands", "switzerland", "austria", "portugal",
        "united states", "usa", "uae", "united arab emirates", "dubai uae",
        "new zealand", "singapore", "malaysia", "n/a", "na",
    }
    for part in reversed(parts):
        low = part.lower()
        if low in skip_tokens:
            continue
        if re.search(r"\b(?:street|st|road|rd|avenue|ave|lane|ln|drive|dr|way|place|pl|square|sq|row|boulevard|blvd|carrer|calle|avenida|rue|via)\b|straße|strasse", low):
            continue
        if re.match(r"^\d", part) or re.match(r"^[A-Z]\d{2}\s?[A-Z0-9]{4}$", part.strip(), re.I):
            continue
        if re.search(r"\d+\s*$", part):
            continue
        # Strip trailing postcodes like "NSW 2008", "ON M4S 1G5", "SW17 9BT", "E1 1DF"
        cleaned = re.sub(r"\b(?:[A-Z]{1,3}\d[A-Z\d]?\s?\d[A-Z]{2}|[A-Z]{2,3}\s+\d{4}|[A-Z]{2}\s+[A-Z]\d[A-Z]\s?\d[A-Z]\d|\d{5})\b", "", part).strip(" -")
        cleaned = re.sub(r"\s+(?:NSW|VIC|QLD|SA|WA|ON|BC|QC|AB|MA|NY|CA|IL|TX)$", "", cleaned, flags=re.I).strip()
        if len(cleaned) >= 3 and not re.search(r"\d", cleaned) and cleaned.lower() not in skip_tokens and cleaned.lower() != city_low:
            return cleaned
    return None


def parse_university_living_city_index(homepage_html: str) -> Dict[str, Dict[str, str]]:
    """Extract country-wise -> city-wise University Living listing URLs from homepage HTML."""
    index: Dict[str, Dict[str, str]] = defaultdict(dict)
    for c_slug, city_slug in sorted(set(re.findall(r"href=[\"']/([a-z-]+)/city/([a-z0-9-]+)[\"']", homepage_html or ""))):
        index[c_slug][city_slug] = f"https://www.universityliving.com/{c_slug}/city/{city_slug}"
    return dict(index)


def resolve_university_living_url(
    country: str,
    city: str,
    city_index: Optional[Dict[str, Dict[str, str]]] = None,
) -> Optional[str]:
    c_slug = COUNTRY_NAME_TO_UL_SLUG.get((country or "").strip().lower())
    if not c_slug:
        return None
    base_city = (city or "").split(",")[0].strip().lower()
    raw_slug = re.sub(r"[^a-z0-9]+", "-", base_city).strip("-")
    if not raw_slug or raw_slug in ("central", "online", "remote"):
        return None

    target_slug = UL_CITY_SLUG_OVERRIDES.get((c_slug, raw_slug), raw_slug)
    if city_index and c_slug in city_index:
        c_map = city_index[c_slug]
        if target_slug in c_map:
            return c_map[target_slug]
        if raw_slug in c_map:
            return c_map[raw_slug]
        # Match suffixed slugs like "halifax-2" or "london-canada"
        for k, u in c_map.items():
            if k.startswith(raw_slug + "-"):
                return u
    return f"https://www.universityliving.com/{c_slug}/city/{target_slug}"


def parse_university_living_html(
    html: str,
    country_name: str,
    city_name: str,
    source_url: str,
) -> Optional[Dict[str, Any]]:
    """
    Parse __NEXT_DATA__ JSON from a University Living city page.
    Returns city-level median monthly rent plus area-wise breakdown inside the city.
    """
    m = re.search(r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>', html or "", re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
    except Exception:
        return None

    pp = data.get("props", {}).get("pageProps", {})
    pi = pp.get("_propertyInfo", {}) or {}
    cd = pp.get("_cityData", {}) or {}
    raw_props = list(pi.get("properties") or []) + list(pi.get("mostViewedProperties") or [])
    if not raw_props:
        return None

    known_areas = [
        str(a.get("name") or "").strip()
        for a in (cd.get("nearByArea") or cd.get("neighbourhoods") or [])
        if isinstance(a, dict) and a.get("name")
    ]

    seen_ids = set()
    by_currency: Dict[str, List[Tuple[float, Optional[str], str]]] = defaultdict(list)

    for p in raw_props:
        if not isinstance(p, dict) or p.get("isSoldOut") is True:
            continue
        pid = p.get("_id") or p.get("slug") or p.get("name")
        if pid in seen_ids:
            continue
        seen_ids.add(pid)

        curr = normalize_currency_code(p.get("baseCurrencyCode"))
        min_price = p.get("minPrice")
        try:
            price_val = float(min_price)
        except (TypeError, ValueError):
            continue
        if not curr or price_val <= 0:
            continue

        unit = infer_billing_unit(p.get("displayPrice"), p.get("priceUnit"), p.get("tenancyUnit"))
        if not unit:
            continue
        annual = _to_annual_rent(price_val, unit, country_name=country_name)
        if not annual:
            continue

        area = extract_area_from_address(p.get("address"), city=city_name, known_areas=known_areas)
        # Keep display label clean (strip excessive whitespace)
        by_currency[curr].append((annual, area, str(p.get("name") or "").strip()))

    if not by_currency:
        return None

    # Use dominant currency inside the city page so medians never mix currencies
    curr, entries = max(by_currency.items(), key=lambda kv: len(kv[1]))
    annuals = [e[0] for e in entries]
    median_annual = statistics.median(annuals)
    monthly_median = round(median_annual / 12.0, 2)

    area_buckets: Dict[str, List[float]] = defaultdict(list)
    for annual, area, _ in entries:
        if area:
            area_buckets[area].append(annual / 12.0)

    areas_summary = [
        {
            "area": area_name,
            "sample_size": len(vals),
            "monthly_rent_local": round(statistics.median(vals), 2),
            "min_monthly_local": round(min(vals), 2),
            "max_monthly_local": round(max(vals), 2),
            "currency": curr,
        }
        for area_name, vals in sorted(area_buckets.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    ]

    area_preview = ", ".join(
        f"{a['area']} ({curr} {round(a['monthly_rent_local']):,}/mo)" for a in areas_summary[:4]
    )
    quote = f"Median of {len(entries)} student PBSA listings ({curr} {monthly_median:,.0f}/mo)"
    if area_preview:
        quote = f"{quote} | Areas: {area_preview}"

    return {
        "city": (city_name or "").split(",")[0].strip(),
        "country": (country_name or "").strip(),
        "currency": curr,
        "monthly_rent_local": monthly_median,
        "annual_rent_local": round(median_annual, 2),
        "sample_size": len(entries),
        "total_catalog_listings": int(pi.get("total") or len(entries)),
        "source_type": "PBSA_API",
        "provider": "UNIVERSITY_LIVING",
        "source_url": source_url,
        "quote_snippet": quote[:200],
        "areas": areas_summary,
        "nearby_areas_available": known_areas[:20],
    }
