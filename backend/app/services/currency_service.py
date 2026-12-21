from typing import Dict, Any, Optional
import httpx
import time
from datetime import datetime, timezone


class CurrencyService:
    """
    Live real-time foreign exchange rate provider.
    Connects to live public forex APIs with high-speed in-memory caching
    and robust fallback baselines for all international study destinations.
    """
    PRIMARY_API = "https://open.er-api.com/v6/latest/USD"
    FALLBACK_API = "https://api.frankfurter.app/latest?from=USD"
    FALLBACK_V4 = "https://api.exchangerate-api.com/v4/latest/USD"

    # Static baseline rates (fallback if internet connection is down)
    BASELINE_USD_RATES: Dict[str, float] = {
        "USD": 1.0,
        "INR": 92.47,
        "GBP": 0.7830,
        "EUR": 0.9353,
        "CAD": 1.4426,
        "AUD": 1.5477,
        "AED": 3.6725,
        "SGD": 1.2950,
        "NZD": 1.8654,
        "CHF": 0.8570,
        "SEK": 10.450,
        "MYR": 4.4100,
        "KRW": 1390.0,
        "JPY": 154.50,
        "CNY": 7.2350,
        "DKK": 7.0500,
        "NOK": 11.050,
        "RUB": 90.000,
        "HKD": 7.8000,
        "HUF": 341.85,
        "THB": 34.17,
        "TRY": 51.48,
        "PLN": 4.02,
        "CZK": 23.60,
        "GEL": 2.75,
        "ZAR": 18.20,
        "TWD": 32.50,
        "PHP": 58.20,
        "IDR": 15900.0,
        "VND": 25400.0,
    }

    _cached_rates: Optional[Dict[str, float]] = None
    _last_fetched: float = 0.0
    _cache_ttl_seconds: float = 3600.0  # 1 hour cache
    _provider_status: str = "INITIALIZING"
    _last_update_iso: str = datetime.now(timezone.utc).isoformat()

    @classmethod
    def get_currency_symbol(cls, currency: str) -> str:
        curr = (currency or "USD").strip().upper()
        symbols = {
            "INR": "₹",
            "GBP": "£",
            "EUR": "€",
            "USD": "$",
            "CAD": "CA$",
            "AUD": "A$",
            "AED": "AED ",
            "SGD": "S$",
            "NZD": "NZ$",
            "CHF": "CHF ",
            "JPY": "¥",
            "SEK": "kr ",
            "MYR": "RM ",
            "KRW": "₩",
            "CNY": "¥",
            "DKK": "kr. ",
            "NOK": "kr ",
            "RUB": "₽",
            "HKD": "HK$ ",
            "HUF": "Ft ",
            "THB": "฿",
            "TRY": "₺",
            "PLN": "zł ",
            "CZK": "Kč ",
            "GEL": "₾",
        }
        return symbols.get(curr, f"{curr} ")

    @classmethod
    async def fetch_live_rates(cls, force_refresh: bool = False) -> Dict[str, float]:
        """
        Fetches live real-time currency conversion rates asynchronously.
        """
        now = time.time()
        if not force_refresh and cls._cached_rates and (now - cls._last_fetched < cls._cache_ttl_seconds):
            return cls._cached_rates

        async with httpx.AsyncClient(timeout=3.5) as client:
            for url in [cls.PRIMARY_API, cls.FALLBACK_API, cls.FALLBACK_V4]:
                try:
                    res = await client.get(url, headers={"User-Agent": "LearnOverseas-RightFit/2.0"})
                    if res.status_code == 200:
                        data = res.json()
                        rates = data.get("rates") or data.get("conversion_rates")
                        if rates and "INR" in rates:
                            rates["USD"] = 1.0
                            cls._cached_rates = rates
                            cls._last_fetched = now
                            cls._provider_status = "ONLINE_LIVE"
                            cls._last_update_iso = datetime.now(timezone.utc).isoformat()
                            return rates
                except Exception as e:
                    print(f"[CURRENCY] API attempt failed for {url}: {e}", flush=True)

        # Fallback to cached or baseline
        if not cls._cached_rates:
            cls._cached_rates = cls.BASELINE_USD_RATES.copy()
            cls._provider_status = "BASELINE_FALLBACK"
        return cls._cached_rates

    @classmethod
    def get_rates_sync(cls) -> Dict[str, float]:
        """
        Returns cached live rates synchronously. If cache is empty, returns baseline.
        """
        if cls._cached_rates:
            return cls._cached_rates
        return cls.BASELINE_USD_RATES

    @classmethod
    def get_rate_to_inr(cls, from_currency: str) -> float:
        """
        Computes the live conversion rate: 1 unit of `from_currency` = X INR.
        """
        curr = (from_currency or "USD").strip().upper()
        if curr == "INR":
            return 1.0

        rates = cls.get_rates_sync()
        inr_per_usd = rates.get("INR", 93.00)
        curr_per_usd = rates.get(curr)

        if not curr_per_usd or curr_per_usd <= 0:
            if curr not in cls.BASELINE_USD_RATES:
                raise ValueError(f"Unsupported currency code for FX conversion: {curr}")
            curr_per_usd = cls.BASELINE_USD_RATES[curr]

        rate = round(inr_per_usd / curr_per_usd, 4)
        return rate

    @classmethod
    def convert(cls, amount: float, from_currency: str, to_currency: str = "INR") -> float:
        """
        Converts an amount from one currency to another in real-time.
        """
        if not amount or amount <= 0:
            return 0.0

        src = (from_currency or "USD").strip().upper()
        dest = (to_currency or "INR").strip().upper()

        if src == dest:
            return float(amount)

        rates = cls.get_rates_sync()
        src_per_usd = rates.get(src) or cls.BASELINE_USD_RATES.get(src)
        dest_per_usd = rates.get(dest) or cls.BASELINE_USD_RATES.get(dest)
        if not src_per_usd or src_per_usd <= 0:
            raise ValueError(f"Unsupported source currency code for FX conversion: {src}")
        if not dest_per_usd or dest_per_usd <= 0:
            raise ValueError(f"Unsupported target currency code for FX conversion: {dest}")

        # Convert to USD first, then to target
        amount_usd = amount / src_per_usd
        converted = amount_usd * dest_per_usd
        return round(converted, 2)

    @classmethod
    def convert_details(cls, amount: float, from_currency: str, to_currency: str = "INR") -> Dict[str, Any]:
        """
        Detailed conversion object with rate, symbol, and formatted amounts.
        """
        converted = cls.convert(amount, from_currency, to_currency)
        src = (from_currency or "USD").strip().upper()
        dest = (to_currency or "INR").strip().upper()

        rate = round(cls.convert(1.0, src, dest), 4)
        dest_sym = cls.get_currency_symbol(dest)
        src_sym = cls.get_currency_symbol(src)

        return {
            "original_amount": amount,
            "from_currency": src,
            "to_currency": dest,
            "exchange_rate": rate,
            "converted_amount": converted,
            "formatted_original": f"{src_sym}{amount:,.2f}",
            "formatted_converted": f"{dest_sym}{converted:,.2f}",
            "is_live": cls._provider_status == "ONLINE_LIVE",
            "last_updated": cls._last_update_iso
        }

    @classmethod
    def get_live_rates_table(cls) -> Dict[str, Any]:
        """
        Returns live conversion rates table against INR and USD.
        """
        rates = cls.get_rates_sync()
        inr_per_usd = rates.get("INR", 93.00)

        inr_rates = {}
        for c in ["USD", "GBP", "EUR", "CAD", "AUD", "AED", "SGD", "NZD", "CHF", "SEK", "MYR", "KRW", "JPY"]:
            inr_rates[c] = cls.get_rate_to_inr(c)

        return {
            "base": "USD",
            "provider_status": cls._provider_status,
            "last_updated": cls._last_update_iso,
            "inr_per_usd": inr_per_usd,
            "rates_to_inr": inr_rates,
            "rates_to_usd": {k: round(v, 4) for k, v in rates.items() if k in inr_rates or k == "INR"}
        }
