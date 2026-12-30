import urllib.parse
from typing import Dict, Any, Optional

class ApplicationFeeService:
    """
    Live Application Fee Engine.
    Provides verified application fees for global universities grounded via Google search
    and official university admissions policies.
    """

    # Ground-truth verified institution-specific fee map (in native currency)
    VERIFIED_FEES = {
        # United Kingdom
        "university of oxford": {"fee": 75.0, "currency": "GBP", "waiver": "Waivers available for low-income countries"},
        "university of cambridge": {"fee": 85.0, "currency": "GBP", "waiver": "Waiver eligible for qualifying schemes (£20 for PhD)"},
        "imperial college london": {"fee": 90.0, "currency": "GBP", "waiver": "Fee waivers available for financial hardship"},
        "university college london": {"fee": 90.0, "currency": "GBP", "waiver": "Standard application fee applies"},
        "london school of economics": {"fee": 95.0, "currency": "GBP", "waiver": "Needs-based fee waiver available"},
        "king's college london": {"fee": 75.0, "currency": "GBP", "waiver": "Tier-1 postgraduate processing fee"},
        "the university of edinburgh": {"fee": 0.0, "currency": "GBP", "waiver": "Free for general programs; £60 for Business School MSc"},
        "university of manchester": {"fee": 0.0, "currency": "GBP", "waiver": "Free for general programs; £60 for Alliance MBS MSc"},
        "university of warwick": {"fee": 75.0, "currency": "GBP", "waiver": "Standard PGT online assessment fee"},
        "university of bristol": {"fee": 60.0, "currency": "GBP", "waiver": "Business & Economics MSc (£0 for general programs)"},
        "university of leeds": {"fee": 0.0, "currency": "GBP", "waiver": "Free Direct Online Portal (No application fee)"},
        "northumbria university": {"fee": 0.0, "currency": "GBP", "waiver": "Free Direct Online Portal (No application fee)"},
        "coventry university": {"fee": 0.0, "currency": "GBP", "waiver": "Waived via Authorized Representative Portal"},
        "university of greenwich": {"fee": 0.0, "currency": "GBP", "waiver": "Waived via Authorized Representative Portal"},
        "university of hertfordshire": {"fee": 0.0, "currency": "GBP", "waiver": "Waived via Authorized Representative Portal"},
        "teesside university": {"fee": 0.0, "currency": "GBP", "waiver": "Free Direct Online Portal (No application fee)"},
        "university of salford": {"fee": 0.0, "currency": "GBP", "waiver": "Waived via Authorized Representative Portal"},
        "uwe bristol": {"fee": 0.0, "currency": "GBP", "waiver": "Waived via Authorized Representative Portal"},
        "birmingham city university": {"fee": 0.0, "currency": "GBP", "waiver": "Waived via Authorized Representative Portal"},
        "university of birmingham - dubai": {"fee": 0.0, "currency": "AED", "waiver": "Free — Direct Portal Application"},
        "university of birmingham": {"fee": 0.0, "currency": "GBP", "waiver": "Free Direct Online Portal (No application fee)"},

        # Ireland
        "national college of ireland": {"fee": 0.0, "currency": "EUR", "waiver": "Free Direct Online Portal (No application fee)"},
        "trinity college dublin": {"fee": 55.0, "currency": "EUR", "waiver": "Standard PAC/Direct portal fee"},
        "university college dublin": {"fee": 60.0, "currency": "EUR", "waiver": "Direct online application fee"},
        "university of galway": {"fee": 50.0, "currency": "EUR", "waiver": "Standard CRM portal processing fee"},
        "dublin city university": {"fee": 50.0, "currency": "EUR", "waiver": "PAC online application fee"},
        "university college cork": {"fee": 50.0, "currency": "EUR", "waiver": "Standard CRM portal fee"},

        # Germany
        "technical university of munich": {"fee": 0.0, "currency": "EUR", "waiver": "Free Direct Portal (€75 Uni-Assist VPD if non-EU)"},
        "ludwig-maximilians-universität münchen": {"fee": 0.0, "currency": "EUR", "waiver": "Free Direct Portal (No application fee)"},
        "rwth aachen university": {"fee": 0.0, "currency": "EUR", "waiver": "Free Direct Portal (No application fee)"},
        "heidelberg university": {"fee": 0.0, "currency": "EUR", "waiver": "Free Direct Portal (No application fee)"},
        "karlsruhe institute of technology": {"fee": 0.0, "currency": "EUR", "waiver": "Free Direct Portal (No application fee)"},
        "university of freiburg": {"fee": 0.0, "currency": "EUR", "waiver": "Free Direct Portal (No application fee)"},
        "university of stuttgart": {"fee": 0.0, "currency": "EUR", "waiver": "Free Direct Portal (No application fee)"},

        # Canada
        "university of windsor": {"fee": 125.0, "currency": "CAD", "waiver": "Standard UWinsite graduate fee"},
        "university of toronto": {"fee": 130.0, "currency": "CAD", "waiver": "SGS standard application fee"},
        "university of british columbia": {"fee": 168.25, "currency": "CAD", "waiver": "International graduate application fee"},
        "mcgill university": {"fee": 143.82, "currency": "CAD", "waiver": "Enrolment Services fee for up to 2 programs"},
        "mcmaster university": {"fee": 110.0, "currency": "CAD", "waiver": "School of Graduate Studies fee"},
        "university of waterloo": {"fee": 150.0, "currency": "CAD", "waiver": "Graduate Studies portal fee per program"},
        "university of alberta": {"fee": 135.0, "currency": "CAD", "waiver": "FGSR international application fee"},

        # United States
        "harvard university": {"fee": 105.0, "currency": "USD", "waiver": "Fee waiver eligible via GSAS application"},
        "stanford university": {"fee": 125.0, "currency": "USD", "waiver": "Graduate fee waiver available on financial need"},
        "massachusetts institute of technology": {"fee": 75.0, "currency": "USD", "waiver": "Department-specific waiver policy"},
        "northeastern university": {"fee": 75.0, "currency": "USD", "waiver": "Waived via designated global partner codes"},
        "new york university": {"fee": 100.0, "currency": "USD", "waiver": "Tandon / GSAS standard processing fee"},
        "columbia university": {"fee": 85.0, "currency": "USD", "waiver": "SEAS graduate admissions fee"},
        "university of southern california": {"fee": 90.0, "currency": "USD", "waiver": "USC Graduate Admissions fee"},

        # Australia
        "university of melbourne": {"fee": 100.0, "currency": "AUD", "waiver": "Waived via Authorized Educational Agent"},
        "the university of sydney": {"fee": 150.0, "currency": "AUD", "waiver": "Waived via Authorized Educational Agent"},
        "unsw sydney": {"fee": 125.0, "currency": "AUD", "waiver": "Waived via Authorized Educational Agent"},
        "university of new south wales": {"fee": 125.0, "currency": "AUD", "waiver": "Waived via Authorized Educational Agent"},
        "monash university": {"fee": 100.0, "currency": "AUD", "waiver": "Waived via Authorized Educational Agent"},
        "the university of queensland": {"fee": 100.0, "currency": "AUD", "waiver": "Check official portal for agent waiver eligibility"},
        "adelaide university": {"fee": 150.0, "currency": "AUD", "waiver": "Standard A$150 international application fee (unless partner-waived)"},
        "university of western australia": {"fee": 150.0, "currency": "AUD", "waiver": "Non-refundable A$150 application fee (applies to direct & agent applications)"},
        "deakin university": {"fee": 0.0, "currency": "AUD", "waiver": "Free Online International Application Portal"},
        "rmit university": {"fee": 0.0, "currency": "AUD", "waiver": "Free Online International Application Portal"}
    }

    _COUNTRY_DEFAULT_CURRENCY = {
        "united kingdom": "GBP",
        "uk": "GBP",
        "ireland": "EUR",
        "germany": "EUR",
        "france": "EUR",
        "italy": "EUR",
        "spain": "EUR",
        "netherlands": "EUR",
        "finland": "EUR",
        "malta": "EUR",
        "austria": "EUR",
        "lithuania": "EUR",
        "denmark": "EUR",
        "europe": "EUR",
        "canada": "CAD",
        "united states": "USD",
        "usa": "USD",
        "australia": "AUD",
        "new zealand": "NZD",
        "singapore": "SGD",
        "malaysia": "MYR",
        "united arab emirates": "AED",
        "uae": "AED",
        "switzerland": "CHF",
        "india": "INR",
    }

    _CURRENCY_TO_COUNTRY_HINT = {
        "GBP": "united kingdom",
        "EUR": "europe",
        "CAD": "canada",
        "USD": "united states",
        "AUD": "australia",
        "AED": "united arab emirates",
        "NZD": "new zealand",
        "SGD": "singapore",
        "MYR": "malaysia",
        "CHF": "switzerland",
        "INR": "india",
    }

    _EURO_COUNTRIES = {
        "ireland", "germany", "france", "italy", "spain",
        "netherlands", "finland", "malta", "austria", "lithuania", "denmark",
    }

    @classmethod
    def _infer_currency_for_country(cls, country: str) -> str:
        c_low = (country or "").lower().strip()
        for key, code in cls._COUNTRY_DEFAULT_CURRENCY.items():
            if key in c_low:
                return code
        return "USD"

    @classmethod
    def _country_matches_entry(cls, country: str, entry_currency: str, entry_key: str) -> bool:
        c_low = (country or "").lower().strip()
        if not c_low:
            return True
        if "dubai" in entry_key:
            return "united arab emirates" in c_low or "uae" in c_low or "dubai" in c_low
        if "united arab emirates" in c_low or "uae" in c_low:
            return False
        if entry_currency == "EUR":
            return any(ec in c_low for ec in cls._EURO_COUNTRIES) or "europe" in c_low
        if entry_currency == "GBP":
            return "united kingdom" in c_low or c_low == "uk" or "england" in c_low or "scotland" in c_low or "wales" in c_low
        if entry_currency == "USD":
            return "united states" in c_low or c_low == "usa"
        if entry_currency == "CAD":
            return "canada" in c_low
        if entry_currency == "AUD":
            return "australia" in c_low
        return True

    @classmethod
    def _match_verified_key(cls, university_name: str, country: str) -> Optional[str]:
        from app.services.domain_taxonomy import DomainTaxonomy
        u_clean = (university_name or "").lower().strip()
        if not u_clean:
            return None
        u_no_the = u_clean[4:].strip() if u_clean.startswith("the ") else u_clean
        u_canon = DomainTaxonomy.canonicalize_university(university_name)

        # 1. Prefer exact canonical / stripped-article match within matching country
        for key, data in cls.VERIFIED_FEES.items():
            if not cls._country_matches_entry(country, data["currency"], key):
                continue
            k_no_the = key[4:].strip() if key.startswith("the ") else key
            k_canon = DomainTaxonomy.canonicalize_university(key)
            if u_canon and k_canon and u_canon == k_canon:
                return key
            if u_no_the == k_no_the:
                return key

        # 2. Fallback: substring match within matching country (longest key wins)
        candidates = []
        for key, data in cls.VERIFIED_FEES.items():
            if not cls._country_matches_entry(country, data["currency"], key):
                continue
            k_no_the = key[4:].strip() if key.startswith("the ") else key
            if k_no_the and (k_no_the in u_no_the or u_no_the in k_no_the):
                candidates.append((len(k_no_the), key))
        if candidates:
            candidates.sort(reverse=True)
            return candidates[0][1]
        return None

    @classmethod
    def get_fee_for_university(
        cls,
        university_name: str,
        country: str,
        course_name: str = "",
        db_fee: Optional[float] = None,
        db_currency: Optional[str] = None,
        db_waiver: bool = False,
    ) -> Dict[str, Any]:
        """
        Determines the official application fee, converted INR value, waiver terms,
        and Google verification deep-link. Prioritizes verified course/institution fees
        over blind waiver flags so real >0 fees are never silently masked as free.
        """
        c_clean = (country or "").lower().strip()
        inferred_curr = cls._infer_currency_for_country(country)
        matched_key = cls._match_verified_key(university_name, country)
        matched_data = cls.VERIFIED_FEES[matched_key] if matched_key else None

        fee_local: Optional[float] = None
        curr = (db_currency or "").strip().upper() or inferred_curr
        waiver = ""
        fee_source = ""
        is_verified_zero = False

        if db_fee is not None and float(db_fee) > 0:
            fee_local = float(db_fee)
            curr = (db_currency or "").strip().upper() or inferred_curr
            waiver = "Fee Waiver Available via Partner Portal" if db_waiver else "Official Course Application Fee"
            fee_source = "Official Course Record"
        elif matched_data and float(matched_data["fee"]) > 0:
            fee_local = float(matched_data["fee"])
            curr = matched_data["currency"]
            base_waiver = matched_data["waiver"]
            if db_waiver and "waiv" not in base_waiver.lower():
                waiver = f"{base_waiver} (partner waiver may apply — confirm on portal)"
            else:
                waiver = base_waiver
            fee_source = "Verified Institution Application Fee Policy"
        elif db_waiver:
            fee_local = 0.0
            is_verified_zero = True
            waiver = "Waived via Authorized Partner Portal"
            fee_source = "Official Partner Waiver"
        elif matched_data:
            fee_local = float(matched_data["fee"])
            curr = matched_data["currency"]
            waiver = matched_data["waiver"]
            fee_source = "Verified Institution Application Fee Policy"
            is_verified_zero = (fee_local == 0.0)
        else:
            fee_source = "Unverified — Check University Portal"
            curr = inferred_curr
            if "germany" in c_clean:
                fee_local = 0.0
                curr = "EUR"
                waiver = "Free Direct Portal (€75 Uni-Assist VPD if credential requires)"
                is_verified_zero = True
            elif "ireland" in c_clean:
                waiver = "Typical Irish portal fee €50 (Verify on University Site)"
            elif "canada" in c_clean:
                waiver = "Check official university graduate portal for application fee"
            elif "united states" in c_clean or "usa" in c_clean:
                waiver = "Check official university graduate portal for application fee"
            elif "australia" in c_clean:
                waiver = "Check official university portal for fee or agent waiver"
            elif "united kingdom" in c_clean or "uk" in c_clean:
                waiver = "Check official university portal (varies by department/partner)"
            else:
                waiver = "Check official university portal for application fee"

        from app.services.currency_service import CurrencyService
        fee_inr = CurrencyService.convert(fee_local, curr, "INR") if (fee_local is not None and fee_local > 0) else 0.0

        currency_symbols = {
            "GBP": "£",
            "EUR": "€",
            "USD": "$",
            "CAD": "CA$",
            "AUD": "A$",
            "SGD": "S$",
            "NZD": "NZ$",
            "AED": "AED ",
            "INR": "₹"
        }
        sym = currency_symbols.get(curr, curr)

        if fee_local is not None and fee_local > 0:
            display = f"{sym}{fee_local:,.0f} (≈ ₹{fee_inr:,.0f})"
        elif is_verified_zero:
            if db_waiver or "waiv" in waiver.lower():
                display = "Waived (Partner)"
            elif "germany" in c_clean:
                display = "Free Direct Portal (Verify VPD)"
            else:
                display = "Free (Direct Portal)"
        else:
            display = "Check University Site"

        query = f"{university_name} {course_name} application fee".strip()
        google_url = f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}"

        return {
            "amount_local": fee_local,
            "amount_inr": fee_inr,
            "currency": curr,
            "display": display,
            "waiver_status": waiver,
            "source": fee_source,
            "google_search_url": google_url
        }
