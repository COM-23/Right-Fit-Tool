import json
import re
from datetime import date, datetime
from typing import List, Dict, Any, Tuple, Optional
from app.models.student import Student, StudentAcademics, StudentExamination, StudentPreferences, StudentFinancials
from app.models.university import Course, University
from app.schemas.recommendation import ProfileImprovementItem
from app.services.accommodation_service import AccommodationService
from app.services.domain_taxonomy import DomainTaxonomy
from app.services.visa_floors import (
    COUNTRY_VISA_FLOORS,
    get_country_milestones,
    get_visa_floor_annual_local,
    parse_intake_start_date,
)


_PG_LEVEL_RX = re.compile(
    r"(?:^|[\s,(/])(m\.?\s*sc\.?|msc|m\.?\s*s\.?|ms\s+in|ms\s+degree|m\.?\s*a\.?\s+in|m\.?\s*a\.?\s*sc\.?|masc|m\.?\s*math|mmath|m\.?\s*engr\.?|mengr|m\.?\s*eng\.?\s*sc|msceng|m\.?\s*eng\.?|meng|m\.?\s*tech|mtech|m\.?\s*b\.?\s*a\.?|mba|emba|executive\s+mba|m\.?\s*com|mcom|mca|m\.?\s*des|mdes|m\.?\s*arch|march|m\.?\s*res|mres|m\.?\s*phil|mphil|ll\.?\s*m\.?|llm|mph|mha|mpa|mpp|mfa|mfin|m\.?\s*agr\.?|master|masters|master'?s|postgraduate|pg\s+diploma|pg\s+cert|graduate\s+diploma|graduate\s+certificate)(?=$|[\s,.)/:-])",
    re.I,
)
_DOC_LEVEL_RX = re.compile(
    r"(?:^|[\s,(/:])(ph\.?\s*d\.?|d\.?\s*phil\.?|dphil|doctor\s+of\s+philosophy|doctor\s+of\s+business\s+administration|doctor\s+of\s+education|doctorate|doctor\s+of\s+|ed\.?\s*d\.?|dba|m\.?\s*phil\s*/\s*ph\.?\s*d\.?)(?=$|[\s,.)/:-])",
    re.I,
)
_UG_START_RX = re.compile(
    r"^\s*(bachelor|bachelors|bachelor'?s|b\.?\s*sc\.?|bsc|b\.?\s*eng\.?|beng|b\.?\s*tech|btech|b\.?\s*b\.?\s*a\.?|bba|b\.?\s*com\.?|bcom|bca|b\.?\s*arch|barch|b\.?\s*des|bdes|b\.?\s*pharm|bpharm|b\.?\s*m\.?\s*s\.?|bms|b\.?\s*b\.?\s*m\.?|bbm|ll\.?\s*b\.?|llb|undergraduate|international\s+foundation|international\s+year|foundation\s+(programme|program|certificate|diploma|year)|higher\s+national\s+diploma|hnd\b|associate\s+of|associate\s+degree)\b",
    re.I,
)
_UG_CASE_START_RX = re.compile(r"^(BA|B\.A\.|BS|B\.S\.)(?=$|[\s,.)/:-])")
_UG_TOKEN_RX = re.compile(
    r"(?:^|[\s,(/])(bachelor|b\.?\s*sc\.?|bsc|b\.?\s*eng\.?|beng|b\.?\s*tech|btech|bba|b\.?\s*com\.?|bcom|ll\.?\s*b\.?|llb|foundation|international\s+year|diploma)(?=$|[\s,.)/:-])",
    re.I,
)
_RESEARCH_TRACK_RX = re.compile(
    r"\b(m\.?\s*sc\.?\s*r|mdres|dclinpsy|m\.?\s*res|m\.?\s*phil|master\s+of\s+philosophy|m\.?\s*a\.?\s*sc|by\s+research|by\s+dissertation|"
    r"thesis[- ]based|msc\s*\(\s*research\s*\)|\(\s*research\s*\))\b|"
    r"[-–—]\s*research\b|"
    r"/phd|/research-degrees/|/pg-research/|/postgraduate-research/",
    re.I,
)
_TEACHING_PGCE_RX = re.compile(
    r"\b(pgce|qts|teacher\s+training|secondary\s+science)\b",
    re.I,
)
_PATHWAY_BRIDGE_RX = re.compile(
    r"\b(advantage\s+vt|language\s+and\s+culture\s+institute|international\s+year\s+(?:zero|one)|"
    r"pre-?\s*master'?s?|bridging|foundation\s+(?:year|programme|program|certificate))\b|"
    r"/foundation/",
    re.I,
)
_GAP_ENUM_REPLACEMENTS: Tuple[Tuple[re.Pattern, str], ...] = (
    (re.compile(r"^GAP_JUSTIFICATION_REQ:\s*", re.I), "Study Gap Proof Required: "),
    (re.compile(r"^CRITICAL_GAP_RISK:\s*", re.I), "Critical Study Gap Risk: "),
    (re.compile(r"^CONDITIONAL_TRIAL_TRACK:\s*", re.I), "Conditional Review: "),
)


def _best_english_ielts_equiv(examinations: Optional[List[StudentExamination]]) -> float:
    best = 0.0
    for e in (examinations or []):
        et = EligibilityEngine._canonical_exam_type(getattr(e, "exam_type", None))
        if et in {"IELTS", "TOEFL", "PTE", "DUOLINGO"} and (getattr(e, "status", "") or "").upper() == "COMPLETED":
            best = max(best, EligibilityEngine._english_to_ielts_equiv(et, getattr(e, "overall_score", None)))
    return best


class EligibilityEngine:
    ULTRA_ELITE_UNIS = (
        "massachusetts institute of technology",
        "harvard university",
        "stanford university",
        "university of oxford",
        "california institute of technology",
        "caltech",
        "eth zurich",
        "princeton university",
        "yale university",
        "university of chicago",
        "columbia university",
        "wharton school",
    )
    _ULTRA_ELITE_MIT_RX = re.compile(r"\bmit\b", re.I)

    @classmethod
    def is_ultra_elite_university(cls, university_name: str, qs_ranking: Optional[int] = None) -> bool:
        """Word-boundary check prevents 'mit ' from falsely matching 'RMIT University'."""
        if qs_ranking is not None and qs_ranking == 1:
            return True
        u_low = (university_name or "").lower().strip()
        if not u_low:
            return False
        if cls._ULTRA_ELITE_MIT_RX.search(u_low):
            return True
        return any(k in u_low for k in cls.ULTRA_ELITE_UNIS)

    BOGUS_TEMPLATE_COURSES = {
        "international foundation programme",
        "bachelor of business administration & management",
        "bsc computer science & data analytics",
        "msc global business management",
        "master of international business & innovation",
    }

    @staticmethod
    def humanize_gap_message(message: str) -> str:
        """Strips internal uppercase enum prefixes before exposing messages to UI, API, or PDF."""
        txt = str(message or "").strip()
        for rx, repl in _GAP_ENUM_REPLACEMENTS:
            txt = rx.sub(repl, txt)
        return txt

    @staticmethod
    def resolve_academic_status(academics: Any) -> str:
        """
        Canonical academic completion status: 'PURSUING' (still studying) or 'COMPLETED' (passed out).
        Priority: explicit academic_status -> work_experience_details tag -> completion_year > current_year.
        """
        if not academics:
            return "COMPLETED"
        explicit = (getattr(academics, "academic_status", None) or "").strip().upper()
        if explicit in {"PURSUING", "STUDYING", "IN_PROGRESS", "FINAL_YEAR"}:
            return "PURSUING"
        if explicit in {"COMPLETED", "PASSED", "PASSED_OUT", "GRADUATED"}:
            return "COMPLETED"
        det = (getattr(academics, "work_experience_details", None) or "").lower()
        if ": pursuing" in det or "still studying" in det:
            return "PURSUING"
        if ": completed" in det or "passed out" in det:
            return "COMPLETED"
        comp_year = getattr(academics, "completion_year", None)
        if comp_year is not None:
            try:
                if int(comp_year) > date.today().year:
                    return "PURSUING"
            except Exception:
                pass
        return "COMPLETED"

    @staticmethod
    def classify_course_level(course_name: Optional[str], db_degree_level: Optional[str] = None) -> str:
        """
        Determines true academic degree level ('FOUNDATION', 'UNDERGRADUATE', 'POSTGRADUATE', 'DOCTORATE')
        from both the course title and database metadata so mislabeled Master's courses never leak
        into Bachelor's/12th results (and vice versa).
        """
        n = (course_name or "").strip()
        nl = n.lower()
        curr = (db_degree_level or "POSTGRADUATE").upper().strip()

        if any(k in nl for k in ["foundation", "international year zero", "preparatory", "higher national certificate"]):
            if not _PG_LEVEL_RX.search(n):
                return "FOUNDATION"

        # Dual-degree Bachelor + Master or "common entry - Year 5 is postgraduate" is an undergraduate-entry program
        is_combined_ug_pg = bool(re.search(r"^\s*(bachelor|b\.?\s*sc|bsc|b\.?\s*eng|beng)\b", n, re.I)) and (
            bool(re.search(r"\b(master|m\.?\s*sc|m\.?\s*eng|meng|postgraduate|common\s+entry)\b", n, re.I))
        )
        if is_combined_ug_pg:
            return "UNDERGRADUATE"

        if _DOC_LEVEL_RX.search(n):
            return "DOCTORATE"

        has_pg = (
            bool(_PG_LEVEL_RX.search(n))
            or bool(re.match(r"^(MA|M\.A\.)\s+in\b", n))
            or (bool(re.search(r"\bgraduate\s+program(?:me)?\b", n, re.I)) and "undergraduate" not in nl)
        )
        has_ug = bool(_UG_START_RX.search(n) or _UG_CASE_START_RX.search(n) or _UG_TOKEN_RX.search(n))

        if has_pg and not has_ug:
            return "POSTGRADUATE"
        if has_ug and not has_pg:
            return "UNDERGRADUATE"
        if curr in {"UG", "UNDERGRADUATE"}:
            return "UNDERGRADUATE"
        if curr in {"PG", "POSTGRADUATE"}:
            return "POSTGRADUATE"
        if curr in {"PHD", "DOCTORATE"}:
            return "DOCTORATE"
        if curr in {"DIPLOMA", "FOUNDATION"}:
            return "FOUNDATION"
        return "POSTGRADUATE"

    @staticmethod
    def _detect_student_track(student: Student) -> str:
        """
        Determines educational stage:
        - 'CLASS_10': 10th / SSLC / High School Year 10 -> Foundation / Diploma Pathway only
        - 'PU_12': 12th / PU / PUC / HSC / A-Level / IB / Polytechnic Diploma -> Undergraduate / Bachelor's
        - 'DOCTORATE': Master's degree or PhD / DPhil target -> Doctorate / PhD research programs
        - 'MBA': Undergraduate degree targeting MBA / MiM / Management transition
        - 'POSTGRADUATE': Graduate targeting Master's / Postgraduate
        """
        acad = student.academics
        prefs = student.preferences
        qual = (acad.highest_qualification if acad else "") or ""
        stream = (acad.stream_specialisation if acad else "") or ""
        pref_course = (prefs.preferred_course if prefs else "") or ""
        spec = (prefs.preferred_specialisation if prefs else "") or ""

        qual_l = qual.lower()
        pref_l = pref_course.lower()
        combo_q = f"{qual_l} {stream.lower()}"

        if any(k in qual_l for k in ["10th", "sslc", "matric", "class 10", "igcse", "o-level"]):
            return "CLASS_10"

        is_pref_phd = any(k in pref_l for k in ["phd", "ph.d", "dphil", "doctor of philosophy", "doctorate", "doctor of "])
        has_master_qual = any(k in qual_l for k in [
            "m.tech", "mtech", "m.e.", "m.sc", "msc", "mba", "pgdm", "mca", "m.com", "mcom",
            "m.pharm", "mpharm", "ll.m", "llm", "m.arch", "march", "m.des", "mphil", "m.phil", "master of", "master "
        ])
        if is_pref_phd or has_master_qual:
            return "DOCTORATE"

        is_pref_ug = any(k in pref_l for k in [
            "bachelor", "b.sc", "bsc", "b.tech", "btech", "b.eng", "beng",
            "bba", "b.com", "bcom", "b.a.", "ba ", "undergraduate", "foundation", "diploma"
        ])
        is_pu_12 = any(k in combo_q for k in [
            "12th", "2nd puc", "pu ", "puc", "pre-university", "hsc", "higher secondary",
            "plus two", "10+2", "a-level", "a-levels", "ib diploma", "nios", "senior secondary", "polytechnic", "diploma"
        ])
        has_grad_degree = any(k in qual_l for k in [
            "b.tech", "btech", "b.e.", "b.sc", "bsc", "b.com", "bcom", "bba", "bbm", "bms", "bca",
            "b.arch", "barch", "b.des", "bdes", "b.pharm", "bpharm", "mbbs", "bds", "bpt", "llb",
            "bhm", "ba ", "bachelor", "chartered accountant", "ca /", "master", "msc"
        ])
        if is_pu_12 or (is_pref_ug and not has_grad_degree):
            return "PU_12"

        if any(k in f"{pref_l} {spec.lower()}" for k in ["mba", "master of business administration", "master in management", "mim", "engineering management"]):
            return "MBA"

        return "POSTGRADUATE"

    @staticmethod
    def _effective_score_for_track(academics: Optional[StudentAcademics], track: str) -> Tuple[float, str]:
        """Selects the relevant converted percentage for the student's current track."""
        if not academics:
            return 0.0, "Score"

        def _norm(val: Optional[float]) -> float:
            v = float(val or 0.0)
            if 0.0 < v <= 10.0:
                return round(v * 10.0, 2)
            return round(v, 2)

        if track == "CLASS_10":
            pct = _norm(academics.tenth_percentage or academics.undergraduate_percentage)
            return pct, "10th %"
        if track == "PU_12":
            pct = _norm(academics.twelfth_percentage or academics.undergraduate_percentage or academics.tenth_percentage)
            return pct, "12th / PU %"

        pct = _norm(academics.undergraduate_percentage or academics.twelfth_percentage)
        return pct, "UG %"

    COUNTRY_INTEGRITY_SPEC: Dict[str, Dict[str, Any]] = {
        "United Kingdom": {"currency": "GBP", "tld": ".ac.uk", "min_tuition": 15000.0},
        "Ireland": {"currency": "EUR", "tld": ".ie", "min_tuition": 12000.0},
        "Australia": {"currency": "AUD", "tld": ".edu.au", "min_tuition": 24000.0},
        "Canada": {"currency": "CAD", "tld": ".ca", "min_tuition": 15000.0},
        "United States": {"currency": "USD", "tld": ".edu", "min_tuition": 18000.0},
        "Germany": {"currency": "EUR", "tld": ".de", "min_tuition": 0.0},
        "United Arab Emirates": {"currency": "AED", "tld": ".ac.ae", "min_tuition": 35000.0},
    }

    @staticmethod
    def _check_country_currency_domain_and_floor(
        course: Course,
        university: University,
        track: str,
        preferences: Optional[StudentPreferences] = None,
    ) -> Optional[str]:
        """Gates 1 & 5: Country<->Currency<->TLD integrity, intake season lock, and on-campus tuition floor."""
        country = (getattr(university, "country", None) or "").strip()
        curr = (getattr(course, "tuition_fee_currency", None) or "").strip().upper()
        spec = EligibilityEngine.COUNTRY_INTEGRITY_SPEC.get(country)
        if spec:
            if curr and curr != spec["currency"]:
                return f"COUNTRY_CURRENCY_MISMATCH: {country} cannot use {curr} (expected {spec['currency']})."
            url_str = f"{getattr(course, 'source_url', '') or ''} {getattr(university, 'official_website', '') or ''}".lower()
            if re.search(r"(?:^https?://online\.|//online\.|/online/|/distance-learning/)", url_str, re.I):
                return "Online subdomain/URL is not eligible for on-campus student visa routes."
            u_name_l = (getattr(university, "name", "") or "").lower()
            is_branch_campus = any(
                b in f"{u_name_l} {url_str}"
                for b in ("/dubai", "/london", "/malaysia", "/singapore", "dubai", "hult.edu")
            )
            if not is_branch_campus:
                for c_name_k, c_spec in EligibilityEngine.COUNTRY_INTEGRITY_SPEC.items():
                    tld = c_spec["tld"]
                    if (f"{tld}/" in url_str or url_str.endswith(tld)) and c_name_k != country:
                        return f"COUNTRY_DOMAIN_MISMATCH: {country} conflicts with official domain '{tld}'."
            fee_val = float(getattr(course, "annual_tuition_fee", 0.0) or 0.0)
            is_tbd = bool(getattr(course, "tuition_tbd", False))
            min_floor = spec["min_tuition"]
            c_low_check = (getattr(course, "course_name", "") or "").lower()
            if country == "United Kingdom" and any(k in c_low_check for k in ("artificial intelligence", "machine learning", "data science", "computer science", "cyber security")):
                min_floor = max(min_floor, 19000.0)
            if not is_tbd and fee_val > 0 and track in {"POSTGRADUATE", "MBA", "UNDERGRADUATE"} and fee_val < min_floor:
                return f"Tuition {curr} {fee_val:,.0f} is below {country} on-campus international floor ({min_floor:,.0f})."

        intake_season = (getattr(preferences, "target_intake_season", "FALL") or "FALL").upper()
        c_low = (getattr(course, "course_name", "") or "").lower()
        if intake_season == "FALL" and re.search(r"\b(january|jan\s+start|february\s+entry|spring\s+only|21\s+months\s+january)\b", c_low, re.I):
            return "Spring/January-only course is not available for Fall intake."
        if intake_season == "SPRING" and re.search(r"\b(september\s+only|october\s+only|fall\s+only)\b", c_low, re.I):
            return "Fall-only course is not available for Spring intake."
        return None

    @classmethod
    def _effective_academic_cutoff(cls, course: Course, university: University) -> Tuple[float, int, float]:
        """
        Computes realistic admissions cutoffs using published course requirements plus
        institutional selectivity tiers so ultra-elite universities cannot be recommended
        to low-CGPA profiles due to noisy CSV defaults.
        Returns: (min_pct, max_backlogs_allowed, min_ielts_overall)
        """
        base_pct = float(course.min_ug_percentage or 60.0)
        base_backlogs = int(course.max_backlogs_allowed if course.max_backlogs_allowed is not None else 10)
        base_ielts = float(course.min_ielts_overall or 6.0)
        qs = university.qs_ranking
        u_name = (university.name or "").lower()

        is_ultra_elite = cls.is_ultra_elite_university(u_name, qs)
        if is_ultra_elite:
            return max(base_pct, 82.0), min(base_backlogs, 1), max(base_ielts, 7.0)

        if qs is not None and qs <= 25:
            # Preserves Imperial / Cambridge 75% test baseline while guarding against 55-65% matches
            return max(base_pct, 75.0), min(base_backlogs, 2), max(base_ielts, 6.5)

        if qs is not None and qs <= 50:
            return max(base_pct, 72.0), min(base_backlogs, 3), max(base_ielts, 6.5)

        if qs is not None and qs <= 100:
            return max(base_pct, 68.0), min(base_backlogs, 5), max(base_ielts, 6.0)

        # Backlog-tolerant modern institutions in UK, USA, Canada, Australia, UAE accept 10-18 cleared attempts
        # when all backlogs are cleared and Attempt Certificate + Consolidated Transcript are attached.
        c_name_country = (university.country or "").strip()
        if (university.country or "").strip() == "Germany":
            eff_bl = min(base_backlogs, 2)
        elif c_name_country in {"United Kingdom", "United States", "Canada", "United Arab Emirates", "Australia"} and base_backlogs >= 8 and (qs is None or qs > 150):
            eff_bl = max(base_backlogs, 18)
        else:
            eff_bl = base_backlogs

        return base_pct, eff_bl, base_ielts

    @staticmethod
    def evaluate_course_match(
        student: Student,
        course: Course,
        university: University,
        opt_in_franchise: bool = False,
    ) -> Dict[str, Any]:
        """
        Pure deterministic 7-stage Right-Fit evaluation of student profile against course-level criteria.
        Returns match dictionary with category, continuous match score, explanations, gaps, and improvements.
        """
        academics: Optional[StudentAcademics] = student.academics
        preferences: Optional[StudentPreferences] = student.preferences
        financials: Optional[StudentFinancials] = student.financials
        examinations: List[StudentExamination] = student.examinations or []

        track = EligibilityEngine._detect_student_track(student)
        eff_min_pct, eff_max_backlogs, eff_min_ielts = EligibilityEngine._effective_academic_cutoff(course, university)
        intake_ref_date = (
            parse_intake_start_date(
                getattr(preferences, "target_intake_season", "FALL") or "FALL",
                getattr(preferences, "target_intake_year", 2027) or 2027,
            )
            if preferences
            else None
        )

        # Stage 1: Data Hygiene, Verification Status & Deadline Gate
        ver_status = (getattr(course, "verification_status", None) or "").upper().strip()
        final_dl = EligibilityEngine._parse_iso_date(getattr(course, "final_deadline", None))
        priority_dl = EligibilityEngine._parse_iso_date(getattr(course, "priority_deadline", None))
        today_d = date.today()
        deadline_status = "OPEN"
        deadline_advisory: Optional[str] = None
        if final_dl and final_dl < today_d:
            deadline_status = "FINAL_CLOSED"
        elif priority_dl and priority_dl < today_d:
            deadline_status = "PRIORITY_CLOSED"
            deadline_advisory = f"PRIORITY_CLOSED: Priority deadline ({priority_dl.isoformat()}) has passed; final deadline remains open."

        # Guard out noisy synthetic 55% placeholder courses attached to Top-100 universities
        c_lower = (course.course_name or "").lower().strip()
        integrity_err = EligibilityEngine._check_country_currency_domain_and_floor(course, university, track, preferences)
        if ver_status == "QUARANTINED":
            domain_passed, domain_score, domain_notes, domain_gaps = (
                False, 0.0, "QUARANTINED: Course data quarantined pending manual verification.", ["QUARANTINED"]
            )
            academic_passed, academic_score, academic_notes, academic_gaps = (
                False, 0.0, "Excluded by Stage 1 verification gate.", ["QUARANTINED"]
            )
        elif deadline_status == "FINAL_CLOSED":
            msg = f"Final application deadline ({final_dl.isoformat()}) has passed."
            domain_passed, domain_score, domain_notes, domain_gaps = False, 0.0, msg, [msg]
            academic_passed, academic_score, academic_notes, academic_gaps = False, 0.0, msg, [msg]
        elif integrity_err:
            domain_passed, domain_score, domain_notes, domain_gaps = (
                False, 0.0, integrity_err, [integrity_err]
            )
            academic_passed, academic_score, academic_notes, academic_gaps = (
                False, 0.0, "Excluded by catalog integrity gate.", [integrity_err]
            )
        elif (
            (university.qs_ranking is not None and university.qs_ranking <= 100 or EligibilityEngine.is_ultra_elite_university(university.name or "", university.qs_ranking))
            and float(course.min_ug_percentage or 0.0) <= 55.0
            and c_lower in EligibilityEngine.BOGUS_TEMPLATE_COURSES
        ):
            domain_passed, domain_score, domain_notes, domain_gaps = (
                False,
                0.0,
                "Course excluded by Right-Fit catalog quality gate.",
                ["Generic placeholder entry excluded for selective university"],
            )
            academic_passed, academic_score, academic_notes, academic_gaps = (
                False,
                0.0,
                "Course excluded by selectivity check.",
                ["Invalid placeholder cutoff"],
            )
        elif (getattr(course, "awarding_body_type", None) or "DEGREE_GRANTING").upper() == "PARTNER_FRANCHISE" and not opt_in_franchise:
            msg = f"Partner/Franchise Provider (opt-in only): '{university.name}' is excluded from degree-granting defaults."
            domain_passed, domain_score, domain_notes, domain_gaps = False, 0.0, msg, [msg]
            academic_passed, academic_score, academic_notes, academic_gaps = False, 0.0, msg, [msg]
        else:
            domain_passed, domain_score, domain_notes, domain_gaps = EligibilityEngine._evaluate_domain_compatibility(student, course, track, university_name=university.name if university else '')
            academic_passed, academic_score, academic_notes, academic_gaps = EligibilityEngine._evaluate_academics(
                academics, course, university, track, eff_min_pct, eff_max_backlogs, preferences=preferences
            )

        exam_passed, exam_score, exam_notes, exam_gaps, exam_improvements = EligibilityEngine._evaluate_examinations(
            examinations, course, track, eff_min_ielts, university, reference_date=intake_ref_date
        )

        fin_passed, fin_score, fin_notes, fin_gaps, fin_improvements = EligibilityEngine._evaluate_financials(
            financials, course, university, preferences=preferences
        )

        pref_passed, pref_notes = EligibilityEngine._evaluate_preferences(preferences, course, university)

        # Axis 1: Pure Admission Readiness Score (decoupled from tuition/fin_score so 2-yr AU/US costs never warp tier!)
        academic_readiness_score = round(
            min(
                98.5,
                max(
                    15.0,
                    (academic_score * 0.48)
                    + (exam_score * 0.34)
                    + (domain_score * 0.18),
                ),
            ),
            1,
        )

        # Continuous Right-Fit Match Score (weighted display/ranking score combining all pillars)
        total_score = round(
            min(
                98.5,
                max(
                    15.0,
                    (academic_score * 0.36)
                    + (exam_score * 0.28)
                    + (fin_score * 0.22)
                    + (domain_score * 0.14),
                ),
            ),
            1,
        )

        all_gaps = domain_gaps + academic_gaps + exam_gaps + fin_gaps
        all_improvements = exam_improvements + fin_improvements

        is_currently_eligible = domain_passed and academic_passed and exam_passed and fin_passed
        qs_val = university.qs_ranking
        u_name_lower = (university.name or "").lower()
        is_ambitious_institution = (qs_val is not None and qs_val <= 100) or EligibilityEngine.is_ultra_elite_university(
            u_name_lower, qs_val
        )
        is_mid_tier_ranked = (not is_ambitious_institution) and (qs_val is not None and qs_val <= 450)

        student_pct, _ = EligibilityEngine._effective_score_for_track(academics, track)
        margin = student_pct - eff_min_pct

        academic_status = "MEETS" if academic_passed else "DEFICIT"
        exam_status = "MEETS" if exam_passed else "DEFICIT"
        fin_status = "FEASIBLE" if fin_passed else "INSUFFICIENT"

        is_only_active_backlog_gap = (
            len(academic_gaps) == 1
            and "active backlog" in academic_gaps[0].lower()
            and student_pct >= eff_min_pct
            and (getattr(academics, "total_backlogs_history", 0) or 0) <= eff_max_backlogs
            and (getattr(academics, "active_backlogs", 0) or 0) <= eff_max_backlogs
        )
        if is_only_active_backlog_gap:
            ab_cnt = getattr(academics, "active_backlogs", 1) or 1
            all_improvements.append(ProfileImprovementItem(
                parameter_name="ACTIVE_BACKLOGS",
                current_value=f"{ab_cnt} Active",
                required_value="0 Active Backlogs",
                gap_description=f"{ab_cnt} active backlog(s) must be cleared prior to unconditional admission/visa.",
                is_achievable=True,
                recommended_action="Clear pending supplementary/re-sit exams before CAS/I-20 issuance.",
                estimated_time_weeks=8,
                expected_outcome="Converts conditional eligibility into direct SAFE/TARGET admission.",
            ))

        is_only_work_exp_gap = (
            len(academic_gaps) == 1
            and ("work experience" in academic_gaps[0].lower() or "managerial experience" in academic_gaps[0].lower())
            and student_pct >= eff_min_pct
            and (getattr(academics, "total_backlogs_history", 0) or 0) <= eff_max_backlogs
            and (getattr(academics, "active_backlogs", 0) or 0) <= eff_max_backlogs
        )
        if is_only_work_exp_gap:
            cur_exp = getattr(academics, "work_experience_months", 0) or 0
            req_exp = course.work_experience_min_months or 0
            needed_m = max(1, req_exp - cur_exp)
            yrs_needed = max(1, (needed_m + 11) // 12)
            base_yr = (getattr(preferences, "target_intake_year", None) or 2027)
            elig_yr = base_yr + yrs_needed
            all_improvements.append(ProfileImprovementItem(
                parameter_name="WORK_EXPERIENCE",
                current_value=f"{cur_exp} Months",
                required_value=f"{req_exp} Months ({yrs_needed} Yr{'s' if yrs_needed > 1 else ''})",
                gap_description=f"Requires {yrs_needed} Yr{'s' if yrs_needed > 1 else ''} Post-Grad Work Exp — Eligible from {elig_yr} Intake",
                is_achievable=True,
                recommended_action=f"Gain {needed_m} months verified full-time post-grad experience, or pick a Fresher-Friendly Early-Career MBA / MiM / MEM.",
                estimated_time_weeks=needed_m * 4,
                expected_outcome=f"Unlocks post-experience MBA eligibility for {elig_yr} intake.",
            ))

        has_hard_acad_blocker = any(
            ("exceeds institutional limit" in g.lower())
            or ("hit program cap" in g.lower())
            or ("exceed program maximum" in g.lower())
            or ("grad_after_intake" in g.lower())
            or ("work experience" in g.lower() and not is_only_work_exp_gap)
            or ("academic gap" in g.lower())
            or ("deficit" in g.lower() and not is_only_active_backlog_gap and margin < -4.0)
            for g in academic_gaps
        ) or (
            bool(academic_gaps)
            and not is_only_active_backlog_gap
            and not is_only_work_exp_gap
            and not any("final_year_spring_risk" in g.lower() for g in academic_gaps)
            and not (len(academic_gaps) == 1 and "deficit" in academic_gaps[0].lower() and margin >= -4.0)
        )

        is_trial_track_only = any("CONDITIONAL_TRIAL_TRACK" in g for g in academic_gaps) and not any(
            ("exceeds institutional limit" in g.lower()) or ("hit program cap" in g.lower()) or ("exceed program maximum" in g.lower()) or ("active backlog" in g.lower()) or ("exceeds 10-year" in g.lower())
            for g in academic_gaps
        )
        selectivity_band = (getattr(course, "selectivity_band", None) or "").upper().strip()
        if selectivity_band not in {"HIGH", "MID", "ACCESSIBLE"}:
            if is_ambitious_institution or (qs_val is not None and qs_val <= 150):
                selectivity_band = "HIGH"
            elif is_mid_tier_ranked or (qs_val is not None and qs_val <= 500):
                selectivity_band = "MID"
            else:
                selectivity_band = "ACCESSIBLE"

        adv_note_low = (getattr(course, "gre_advisory_note", None) or "").lower()
        v_stat_up = (getattr(course, "verification_status", None) or "NEEDS_MANUAL_REVIEW").upper()
        fee_yr_val = (getattr(course, "fee_academic_year", None) or "").strip()
        d_mode_up = (getattr(course, "delivery_mode", None) or "ON_CAMPUS").upper()
        v_elig_val = getattr(course, "visa_eligible", 1)
        # Axis 3: Data Freshness Badge (kept strictly separate from academic admission tier!)
        data_freshness_badge = (
            "VERIFIED_2027"
            if (v_stat_up == "VERIFIED_2027" and fee_yr_val == "2027-28")
            else ("NEEDS_MANUAL_REVIEW" if v_stat_up in {"NEEDS_MANUAL_REVIEW", "QUARANTINED"} else "PRIOR_YEAR_2026_REF")
        )
        has_unverified_risk = any(
            tok in adv_note_low
            for tok in ("verify", "prereq", "stamp 2", "waiver", "3.0+ gpa", "3.0 gpa", "division", "conflict", "online", "interview", "70-75%")
        )
        # Admissions-only SAFE gate: fee_academic_year never fakes SAFE -> MODERATE!
        can_assign_safe = (
            v_stat_up != "QUARANTINED"
            and not has_unverified_risk
            and d_mode_up == "ON_CAMPUS"
            and v_elig_val != 0
        )

        is_conditional = False
        conditional_reason: Optional[str] = None
        if not domain_passed:
            category = "INELIGIBLE"
        elif is_currently_eligible:
            if EligibilityEngine.classify_course_level(course.course_name, course.degree_level) == "DOCTORATE" or track == "DOCTORATE":
                category = "AMBITIOUS"
                total_score = min(total_score, 78.0)
                academic_notes = f"{academic_notes} Requires Supervisor & Research Proposal.".strip()
            elif selectivity_band == "HIGH":
                is_ultra_50 = (
                    (university.qs_ranking is not None and university.qs_ranking <= 50)
                    or EligibilityEngine.is_ultra_elite_university(university.name or "", qs_val)
                )
                act_bl_val = getattr(academics, "active_backlogs", 0) or 0
                tot_bl_high = int(getattr(academics, "total_backlogs_history", 0) or 0)
                if (
                    not is_ultra_50
                    and act_bl_val == 0
                    and tot_bl_high < 4
                    and margin >= 15.0
                    and academic_readiness_score >= 82.0
                    and not (qs_val is not None and qs_val <= 90)
                ):
                    category = "MODERATE"
                    total_score = min(max(total_score, 80.0), 89.0)
                else:
                    category = "AMBITIOUS"
                    total_score = min(total_score, 78.0)
            elif selectivity_band == "MID":
                tot_bl_val = int(getattr(academics, "total_backlogs_history", 0) or 0)
                # High backlog history + borderline margin at top-150 must stay AMBITIOUS (not MODERATE)
                if tot_bl_val >= 4 and qs_val is not None and qs_val <= 150 and margin < 10.0:
                    category = "AMBITIOUS"
                    total_score = min(total_score, 78.0)
                elif student_pct >= 75.0 and qs_val is not None and qs_val >= 221 and margin >= 10.0 and academic_readiness_score >= 80.0 and can_assign_safe:
                    category = "SAFE"
                    academic_status = "EXCEEDS"
                elif qs_val is not None and qs_val > 250 and margin >= 0.0:
                    category = "MODERATE"
                    total_score = min(max(total_score, 74.0), 89.0)
                elif margin >= 3.0 and academic_readiness_score >= 76.0:
                    category = "MODERATE"
                    total_score = min(total_score, 89.0)
                else:
                    category = "AMBITIOUS"
                    total_score = min(total_score, 79.0)
            elif margin >= 5.0 and academic_readiness_score >= 76.0 and not all_gaps:
                if not can_assign_safe:
                    category = "MODERATE"
                    academic_status = "MEETS"
                else:
                    category = "SAFE"
                    academic_status = "EXCEEDS"
            elif margin >= 0.0 and academic_readiness_score >= 68.0:
                category = "MODERATE"
            else:
                category = "AMBITIOUS"
        else:
            achievable = all(imp.is_achievable for imp in all_improvements) if all_improvements else False
            single_gre_small_deficit = (
                len(academic_gaps) == 0
                and len(domain_gaps) == 0
                and len(exam_gaps) == 1
                and any(imp.parameter_name == "GRE_QUANT" for imp in exam_improvements)
                and any(
                    imp.parameter_name == "GRE_QUANT"
                    and int(float(imp.required_value)) - int(float(imp.current_value)) <= 5
                    for imp in exam_improvements
                )
            )
            single_borderline_gpa = (
                len(academic_gaps) == 1
                and len(domain_gaps) == 0
                and ("deficit" in academic_gaps[0].lower() or "manual_check_needed:" in academic_gaps[0].lower())
                and -4.0 <= margin < -1.0
                and fin_passed
                and (not exam_gaps or achievable)
            )
            if is_trial_track_only and not is_ambitious_institution and fin_passed:
                category = "POTENTIALLY_ELIGIBLE"
                is_conditional = True
                conditional_reason = academic_gaps[0]
            elif len(academic_gaps) == 1 and "final_year_spring_risk" in academic_gaps[0].lower() and len(domain_gaps) == 0 and fin_passed and (not exam_gaps or achievable):
                category = "POTENTIALLY_ELIGIBLE"
                is_conditional = True
                conditional_reason = academic_gaps[0]
            elif single_gre_small_deficit and fin_passed:
                category = "POTENTIALLY_ELIGIBLE"
                is_conditional = True
                conditional_reason = exam_gaps[0]
            elif single_borderline_gpa:
                category = "POTENTIALLY_ELIGIBLE"
                is_conditional = True
                conditional_reason = academic_gaps[0]
            elif (len(academic_gaps) == 0 or is_only_active_backlog_gap or is_only_work_exp_gap) and len(domain_gaps) == 0 and achievable:
                category = "POTENTIALLY_ELIGIBLE"
                is_conditional = True
                conditional_reason = (academic_gaps + exam_gaps + fin_gaps)[0] if (academic_gaps or exam_gaps or fin_gaps) else None
            elif (
                not is_ambitious_institution
                and not has_hard_acad_blocker
                and not is_only_active_backlog_gap
                and fin_passed
                and margin >= -2.5
                and (not exam_gaps or achievable)
            ):
                category = "AMBITIOUS"
                total_score = min(total_score, 64.0)
            else:
                category = "INELIGIBLE"

        explanation_parts = [
            f"Domain: {domain_notes}",
            f"Academic: {academic_notes}",
            f"Examinations: {exam_notes}",
            f"Financial: {fin_notes}",
        ]
        if pref_notes:
            explanation_parts.append(f"Preferences: {pref_notes}")
        if is_currently_eligible:
            explanation_parts.append(
                "Assessment Result: Meets published minimum entry requirements. Note: Final admission and visa decisions remain with the institution and embassy."
            )
        else:
            explanation_parts.append(
                "Assessment Result: Does not meet current requirements. Profile improvements or alternative pathways required."
            )

        from app.services.currency_service import CurrencyService
        acc_benchmark = AccommodationService.get_live_accommodation_benchmark(
            country=university.country,
            city=university.city,
            university_name=university.name,
            verified_annual_local=getattr(university, "annual_accommodation_local", None),
            verified_currency=getattr(university, "accommodation_currency", None),
        )
        raw_living_local = float(acc_benchmark["total_living_annual_local"] or 0.0)
        visa_floor_local = get_visa_floor_annual_local(university.country, university.city or "")
        effective_living_local = max(raw_living_local, visa_floor_local) if visa_floor_local > 0 else raw_living_local
        floor_curr = (COUNTRY_VISA_FLOORS.get(university.country) or {}).get("currency") or course.tuition_fee_currency
        estimated_living_inr = (
            round(CurrencyService.convert(effective_living_local, floor_curr, "INR"))
            if (effective_living_local > raw_living_local and floor_curr)
            else float(acc_benchmark["total_living_annual_inr"] or 0.0)
        )
        estimated_living_local = round(effective_living_local, 2)

        visa_map = {
            "United Kingdom": "UK Graduate Route (18 Mos from Jan 1, 2027; PhD 3 Yrs)",
            "Germany": "18-Month Jobseeker Residence Permit (§20 AufenthG)",
            "United States": "3-Year STEM OPT Extension (F-1 Post-Graduation)",
            "Ireland": "Stamp 1G Third Level Graduate Scheme (up to 24 Mo, 12+12)",
            "Canada": "Up to 3-Year Post-Graduation Work Permit (PGWP)",
            "Australia": "2 to 4-Year Temporary Graduate Visa (Subclass 485)",
            "United Arab Emirates": "2 to 5-Year UAE Golden / Student Residence Visa",
        }

        eff_tuition_local = EligibilityEngine._resolve_annual_tuition_local(course, preferences)
        eff_min_work = EligibilityEngine.effective_mba_min_work_months(
            course.course_name, course.work_experience_min_months or 0, university.name if university else ""
        )
        dur_months_val = int(course.duration_months or (36 if track in {"PU_12", "CLASS_10"} else 12))
        dur_years_val = max(1.0, dur_months_val / 12.0)
        eff_tuition_inr = (
            CurrencyService.convert(float(eff_tuition_local), course.tuition_fee_currency, "INR")
            if (eff_tuition_local and float(eff_tuition_local) > 0 and course.tuition_fee_currency)
            else float(course.annual_tuition_fee_inr or 0.0)
        )
        yr1_total_inr = round(float(eff_tuition_inr) + float(estimated_living_inr))
        full_course_total_inr = round(yr1_total_inr * dur_years_val)
        self_budget_inr = float(getattr(financials, "total_family_budget_inr", 0.0) or 0.0) if financials else 0.0
        loan_needed_total_inr = round(max(0.0, full_course_total_inr - self_budget_inr))
        if full_course_total_inr <= self_budget_inr:
            loan_label = "WITHIN_SELF_BUDGET"
            moratorium_interest_note = ""
        elif loan_needed_total_inr < 100000.0:
            loan_label = "SELF_BUDGET_BUFFER"
            moratorium_interest_note = ""
        else:
            loan_label = "EDUCATION_LOAN_REQUIRED"
            est_morat = round(loan_needed_total_inr * 0.105 * (dur_years_val + 0.5))
            moratorium_interest_note = (
                f"Indicative moratorium interest (~10.5% p.a. simple over {dur_years_val + 0.5:.1f} yrs): ~₹{est_morat/1e5:.1f}L"
            )
            explanation_parts.append(moratorium_interest_note)
        if deadline_advisory:
            explanation_parts.append(deadline_advisory)
        if dur_years_val > 1.1 and loan_needed_total_inr > 0:
            explanation_parts.append(
                f"Multi-Year Funding: {dur_years_val:g}-year total is ~₹{full_course_total_inr/1e5:.1f}L (Est. Total Loan: ₹{loan_needed_total_inr/1e5:.1f}L)"
            )
        humanized_gaps = [EligibilityEngine.humanize_gap_message(g) for g in all_gaps]
        fx_rate_val = acc_benchmark.get("live_fx_rate_to_inr")
        fx_date_str = date.today().isoformat()
        return {
            "course_id": course.id,
            "course_name": course.course_name,
            "university_name": university.name,
            "country": university.country,
            "city": university.city,
            "qs_ranking": university.qs_ranking,
            "annual_tuition_fee_inr": eff_tuition_inr,
            "annual_tuition_fee_local": eff_tuition_local,
            "spring_tuition_fee_local": getattr(course, "spring_tuition_fee", None),
            "currency": course.tuition_fee_currency,
            "category": category,
            "is_conditional": is_conditional,
            "conditional_reason": conditional_reason,
            "selectivity_band": selectivity_band,
            "deadline_status": deadline_status,
            "deadline_advisory": deadline_advisory,
            "fee_basis": getattr(course, "fee_basis", None) or "ANNUAL",
            "fee_academic_year": getattr(course, "fee_academic_year", None) or "2026-27",
            "verification_status": getattr(course, "verification_status", None) or "VERIFIED_2026_REF",
            "data_freshness_badge": data_freshness_badge,
            "academic_readiness_score": academic_readiness_score,
            "loan_label": loan_label,
            "moratorium_interest_note": moratorium_interest_note,
            "fx_rate_used": fx_rate_val,
            "fx_date": fx_date_str,
            "country_milestones": get_country_milestones(university.country),
            "matching_score": total_score,
            "academic_match_status": academic_status,
            "exam_match_status": exam_status,
            "financial_match_status": fin_status,
            "eligibility_explanation": " | ".join(explanation_parts),
            "improvements_needed": [imp.model_dump() for imp in all_improvements],
            "missing_requirements": humanized_gaps,
            "yr1_total_inr": yr1_total_inr,
            "full_course_total_inr": full_course_total_inr,
            "loan_needed_total_inr": loan_needed_total_inr,
            "application_deadline": (
                course.application_deadline_spring
                if (preferences and (preferences.target_intake_season or "FALL").upper() == "SPRING")
                else course.application_deadline_fall
            ) or course.application_deadline_fall or course.application_deadline_spring or "Rolling Admissions",
            "intake": (preferences.target_intake_season if preferences and preferences.target_intake_season else "FALL").upper(),
            "source_url": course.source_url,
            "confidence_level": course.confidence_level,
            "duration_months": course.duration_months or (36 if track in {"PU_12", "CLASS_10"} else 12),
            "estimated_living_cost_inr": estimated_living_inr,
            "estimated_living_cost_local": estimated_living_local,
            "annual_accommodation_fee_local": acc_benchmark["annual_accommodation_local"],
            "annual_accommodation_fee_inr": acc_benchmark["annual_accommodation_inr"],
            "monthly_accommodation_inr": acc_benchmark["monthly_range_inr"],
            "housing_model": acc_benchmark["housing_model"],
            "visa_housing_requirement": acc_benchmark["visa_housing_requirement"],
            "live_exchange_rate": acc_benchmark["live_fx_rate_to_inr"],
            "initial_deposit_required": course.initial_deposit_required or 0.0,
            "min_ug_percentage": float(course.min_ug_percentage) if (course.min_ug_percentage and float(course.min_ug_percentage) >= 60.0) else eff_min_pct,
            "min_ielts_overall": eff_min_ielts,
            "min_ielts_subscore": course.min_ielts_subscore or 6.0,
            "min_toefl_overall": float(course.min_toefl_overall or 90.0),
            "min_pte_overall": float(course.min_pte_overall or 59.5),
            "min_duolingo_overall": int(getattr(course, "min_duolingo_overall", None) or 120),
            "accepts_det": bool(getattr(course, "accepts_det", False)),
            "gre_required": course.gre_required or False,
            "min_gre_quant": course.min_gre_quant,
            "max_backlogs_allowed": course.max_backlogs_allowed,
            "work_experience_min_months": eff_min_work,
            "management_track": EligibilityEngine.classify_management_track(
                course.course_name, course.degree_level, eff_min_work, university.name if university else ""
            ),
            "accreditations": university.accreditations or [],
            "campus_setting": university.campus_setting or "URBAN",
            "official_website": university.official_website or "",
            "post_study_work_visa": visa_map.get(university.country, "Post-Study Work Permit Available"),
        }

    @staticmethod
    def _evaluate_domain_compatibility(
        student: Student,
        course: Course,
        track: str = "POSTGRADUATE",
        university_name: str = "",
    ) -> Tuple[bool, float, str, List[str]]:
        """
        Evaluates whether student's background and chosen target program align cleanly,
        including explicit support for 10th pathways, 12th/PU UG entry, and cross-stream MBA/MEM transitions.
        """
        stream = (student.academics.stream_specialisation or "").lower() if student.academics else ""
        pref_course = (student.preferences.preferred_course or "").lower().strip() if student.preferences else ""
        career = (student.preferences.career_objectives or "").lower().strip() if student.preferences else ""
        target = pref_course if (pref_course and pref_course not in {"auto", "best fit"}) else career

        c_name = course.course_name.lower()
        c_spec = (course.specialisation or "").lower()
        c_full = f"{c_name} {c_spec}"
        c_level = EligibilityEngine.classify_course_level(course.course_name, course.degree_level)

        # Strict degree-level sanity per academic stage (blocks mislabeled M.Sc. in UG/12th & blocks UG in PG)
        is_foundation_or_diploma = (c_level == "FOUNDATION") or any(
            k in c_name for k in ["foundation", "diploma", "pathway", "certificate", "preparatory", "associate"]
        )
        if track == "CLASS_10":
            if c_level in {"POSTGRADUATE", "PG", "DOCTORATE", "PHD"} or re.search(
                r"\b(higher\s+diploma|hdip|h\.?\s*dip|graduate\s+diploma|graduate\s+foundation|pg\s*(?:dip|diploma|cert|certificate)|pgdip|pgcert|post[- ]?graduate|pre[- ]?masters?)\b",
                c_name,
                re.I,
            ):
                gap = f"Academic Progression Mismatch: Class 10 students require Foundation/Diploma pathway prior to '{course.course_name}'."
                return False, 15.0, gap, [gap]
            if is_foundation_or_diploma or c_level in {"FOUNDATION", "UNDERGRADUATE", "UG", "DIPLOMA"}:
                return True, 92.0, "Pathway Fit: International Foundation / Diploma bridge route aligned for 10th-pass progression.", []
            gap = f"Qualification Level Mismatch: '{course.course_name}' requires Class 12 / PU completion."
            return False, 20.0, gap, [gap]

        if track == "PU_12":
            if c_level in {"POSTGRADUATE", "DOCTORATE"}:
                gap = f"Degree Level Mismatch: 12th / PU candidates apply for Bachelor's/Foundation programs, not Master's ('{course.course_name}')."
                return False, 10.0, gap, [gap]
            qual_l_ug = ((student.academics.highest_qualification or "") if student.academics else "").lower()
            is_diploma_holder = any(k in qual_l_ug for k in ("diploma", "polytechnic", "hnd", "associate"))
            if not is_diploma_holder and re.search(r"\b(top[- ]?up|final\s+year\s+entry|level\s+6\s+top[- ]?up|direct\s+entry\s+year\s+[23]|year\s+[23]\s+entry)\b", c_name, re.I):
                gap = f"Entry Level Mismatch: '{course.course_name}' is a Final-Year / Top-Up degree requiring an HND or 2-year Diploma."
                return False, 10.0, gap, [gap]
        elif track == "DOCTORATE":
            if c_level != "DOCTORATE":
                gap = f"Degree Level Mismatch: Doctorate / PhD track requires PhD/DPhil programs, not '{course.course_name}'."
                return False, 10.0, gap, [gap]
        elif track in {"POSTGRADUATE", "MBA"}:
            if c_level in {"UNDERGRADUATE", "FOUNDATION"}:
                gap = f"Degree Level Mismatch: Graduate applicants require Master's/MBA programs, not undergraduate ('{course.course_name}')."
                return False, 10.0, gap, [gap]
            if c_level == "DOCTORATE":
                gap = f"Degree Level Mismatch: Doctoral program '{course.course_name}' requires PhD/Doctorate track."
                return False, 15.0, gap, [gap]

        # Block non-degree / extension / visiting certificate / HDip / weekend / part-time / executive / PGE / PGCE / research-only / pathway-for-direct-entry tracks
        if track in {"POSTGRADUATE", "MBA", "UNDERGRADUATE"}:
            u_low_ext = (university_name or (getattr(getattr(course, "university", None), "name", "") or "")).lower()
            s_url_ext = (getattr(course, "source_url", "") or "").lower()
            blob_ext = f"{u_low_ext} {c_full} {s_url_ext}"
            wants_dip_or_cert = any(k in target for k in ("diploma", "hdip", "h.dip", "pgdip", "pgcert", "certificate"))
            wants_non_ft = any(k in target for k in ("weekend", "evening", "part-time", "part time", "distance", "online", "blended"))
            if (
                any(tok in c_full for tok in ("visiting certificate", "non-degree", "extension certificate", "non-credit", "pg diploma", "postgraduate diploma", "global access", "graduate track"))
                or (
                    track in {"POSTGRADUATE", "MBA"}
                    and not wants_dip_or_cert
                    and re.search(r"\b(hdip|h\.?\s*dip|higher\s+diploma|pg\s*dip|pgdip|graduate\s+diploma|pg\s*cert|pgcert|post[- ]?graduate\s+certificate|graduate\s+certificate)\b", c_full, re.I)
                )
                or re.search(r"\bextension\b", f"{u_low_ext} {c_full}", re.I)
                or ("pge" in u_low_ext.split())
                or ("professional & global education" in u_low_ext)
                or ("(2 years)" in c_name and float(getattr(course, "annual_tuition_fee", 0) or 0) < 18000 and (getattr(course, "tuition_fee_currency", "") or "").upper() == "GBP")
            ):
                gap = f"Non-Degree / Diploma Program: '{course.course_name}' is not eligible for standard degree study-abroad targets."
                return False, 10.0, gap, [gap]
            if (
                not wants_non_ft
                and re.search(
                    r"\b(weekend\s+classes|weekend\s+mba|weekend\s+only|evening\s+classes|evening\s+mba|part[- ]?time|distance\s+learning|distance\s+education|online\s+only|100%\s+online|hybrid[- ]special\s+session|special\s+session|blended\s+learning)\b|\(\s*(?:weekend|hybrid|online|blended)[^)]*\)",
                    c_full,
                    re.I,
                )
            ):
                gap = f"Non-Full-Time / Visa Risk: '{course.course_name}' is a hybrid/weekend/part-time/distance program not eligible for standard full-time on-campus student visas."
                return False, 10.0, gap, [gap]
            if track in {"POSTGRADUATE", "MBA"}:
                stu_exp_mo_exec = int((getattr(student.academics, "work_experience_months", 0) or 0) if student.academics else 0)
                wants_exec_prog = any(k in target for k in ("executive", "emba"))
                if (
                    not wants_exec_prog
                    and stu_exp_mo_exec < 36
                    and re.search(r"\b(executive\s+(?:m\.?\s*s\.?|m\.?\s*a\.?|m\.?\s*sc\.?|m\.?\s*eng\.?|mba|masters?)|emba)\b", c_full, re.I)
                ):
                    gap = f"Executive Program Restricted: '{course.course_name}' requires senior experience (36+ mo); student has {stu_exp_mo_exec} mo."
                    return False, 10.0, gap, [gap]
            if _TEACHING_PGCE_RX.search(c_full) and not _TEACHING_PGCE_RX.search(target):
                gap = f"Teacher Training Excluded: '{course.course_name}' is a PGCE/QTS teacher-training track."
                return False, 10.0, gap, [gap]
            wants_research_target = any(k in target for k in ("research", "mphil", "mres", "mscr", "mdres", "masc", "m.a.sc", "thesis", "dissertation", "phd", "doctor"))
            u_country_ext = (getattr(getattr(course, "university", None), "country", "") or "").lower()
            is_ca_masc = (u_country_ext == "canada" and "master of applied science" in c_full)
            if track in {"POSTGRADUATE", "MBA"} and not wants_research_target and (_RESEARCH_TRACK_RX.search(blob_ext) or is_ca_masc):
                gap = f"Research Track Excluded: '{course.course_name}' is a research/thesis-based program rather than taught Master's."
                return False, 12.0, gap, [gap]
            if not _PATHWAY_BRIDGE_RX.search(target) and _PATHWAY_BRIDGE_RX.search(blob_ext):
                stu_pct_pw, _ = EligibilityEngine._effective_score_for_track(student.academics, track)
                stu_ielts_pw = _best_english_ielts_equiv(student.examinations)
                if stu_ielts_pw >= 6.5 and stu_pct_pw >= 60.0:
                    gap = f"Pathway Program Excluded: Direct-entry student (IELTS {stu_ielts_pw:g} equiv, {stu_pct_pw:.1f}%) does not need pathway/language bridge '{course.course_name}'."
                    return False, 14.0, gap, [gap]
        if track in {"POSTGRADUATE", "MBA"}:
            qual_l = ((student.academics.highest_qualification or "") if student.academics else "").lower()
            stu_bg = f"{qual_l} {stream}"
            has_cs_it_bg = any(tok in stu_bg for tok in (
                "computer science", "information technology", "software engineering",
                "data science", "artificial intelligence", "cyber security", "cse",
                "b.tech cs", "b.tech it", "bca", "bsc cs", "b.e. cs", "computing",
            ))
            u_low = (university_name or (getattr(getattr(course, "university", None), "name", "") or "")).lower()
            is_birm_conv = ("university of birmingham" in u_low) and c_name.strip() in {"computer science", "msc computer science", "computer science msc"}
            is_uk_conv_cs = (
                (getattr(getattr(course, "university", None), "country", "") or "").lower() == "united kingdom"
                or any(k in u_low for k in ("university of bath", "university of exeter", "newcastle university", "university of birmingham"))
            ) and (
                ("university of bath" in u_low and c_name.strip() in {"computer science msc", "msc computer science", "computer science"})
                or ("university of exeter" in u_low and c_name.strip() in {"computer science (1 year)", "computer science msc", "msc computer science"})
                or ("newcastle university" in u_low and c_name.strip() in {"computer science", "msc computer science", "computer science msc"})
            )
            is_conversion_cs = (
                bool(getattr(course, "is_conversion", 0))
                or "conversion" in c_full
                or "non-computing" in c_full
                or "non computing" in c_full
                or "non background" in c_full
                or "(align" in c_full
                or "- align" in c_full
                or "ai for science" in c_full
                or "artificial intelligence for science" in c_full
                or is_birm_conv
                or is_uk_conv_cs
            )
            if has_cs_it_bg and is_conversion_cs:
                gap = f"Conversion MSc Restriction: '{course.course_name}' is strictly for non-computing graduates; route CS/IT students to MSc Advanced Computer Science."
                return False, 12.0, gap, [gap]

            # Generalize conversion-degree blocking to Finance/Business/Commerce/Economics graduates
            has_biz_fin_bg = any(tok in stu_bg for tok in (
                "bba", "b.com", "bcom", "bbm", "bms", "finance", "financial",
                "business", "commerce", "accounting", "accountancy", "economics", "management",
            ))
            is_biz_fin_course = any(tok in c_full for tok in (
                "finance", "financial", "management", "business", "accounting",
                "accountancy", "commerce", "economics", "mba",
            ))
            is_biz_fin_conv = (
                bool(getattr(course, "is_conversion", 0))
                or "conversion" in c_full
                or "non-business" in c_full
                or "non-finance" in c_full
                or "non-cognate" in c_full
            )
            if has_biz_fin_bg and is_biz_fin_course and is_biz_fin_conv:
                gap = f"Conversion MSc Restriction: '{course.course_name}' is for non-business/non-finance graduates; route '{(student.academics.stream_specialisation if student.academics else '') or 'Business'}' students to specialist degrees."
                return False, 12.0, gap, [gap]

            # Block non-STEM (Commerce/Arts) graduates from direct-entry non-conversion Engineering / Computer Engineering PG degrees
            if (
                track == "POSTGRADUATE"
                and not bool(getattr(course, "accepts_any_background", 0))
                and not is_conversion_cs
                and DomainTaxonomy.normalize_stream(stu_bg) in {"commerce", "arts"}
            ):
                c_dom_chk = DomainTaxonomy.classify_course_domain(c_name, course.specialisation or "")
                c_sub_chk = DomainTaxonomy.classify_cs_subdomain(c_full)
                is_strict_eng = (
                    c_dom_chk in {"ECE_EMBEDDED", "AUTOMOTIVE_MECH", "CIVIL_STRUCTURAL", "CHEMICAL_MATERIALS"}
                    or (c_dom_chk == "CS_AI_DATA" and c_sub_chk == "COMPUTER_ENG")
                    or (c_dom_chk == "CS_AI_DATA" and "software engineering" in c_full and "accelerated" in c_full)
                    or (c_dom_chk == "CS_AI_DATA" and "cyber physical" in c_full)
                )
                if is_strict_eng:
                    raw_bg = (student.academics.stream_specialisation if student.academics else "") or (student.academics.highest_qualification if student.academics else "") or "Commerce/Arts"
                    gap = f"Prerequisite Mismatch: '{course.course_name}' requires an Engineering/CS/STEM bachelor's degree; '{raw_bg}' graduates should target conversion MSc CS, Data Analytics, MIS, or Business/MBA programs."
                    return False, 10.0, gap, [gap]

            # Subfield tag & technical degree-type gate: AI/ML / CS targets exclude pure devops, edge_computing, policy MA, HPC, HCI, SE, and business MA
            wants_ai_ml = any(k in target for k in ("artificial intelligence", "machine learning", "machine intelligence", "deep learning", "nlp", "data science"))
            wants_devops = any(k in target for k in ("devops", "site reliability", "platform engineering", "cloud"))
            wants_edge = "edge computing" in target
            wants_policy = any(k in target for k in ("policy", "societies", "society", "ethics", "governance"))
            wants_hpc = any(k in target for k in ("high performance", "hpc", "parallel computing", "simulation"))
            wants_hci = any(k in target for k in ("human-centered", "human centered", "hci", "usability", "interaction design"))
            wants_arvr = any(k in target for k in ("augmented", "virtual reality", "ar/vr", "xr", "immersive"))
            wants_semi = any(k in target for k in ("semiconductor", "manufacturing", "vlsi", "chip"))
            wants_net = any(k in target for k in ("network", "telecom", "distributed"))
            wants_se = "software engineering" in target

            sf_tags = EligibilityEngine._parse_json_field(getattr(course, "subfield_tags", None))
            if isinstance(sf_tags, list) and sf_tags:
                if "devops" in sf_tags and not wants_devops:
                    gap = f"Subfield Mismatch: '{course.course_name}' is a pure DevOps/Cloud track outside target CS/AI scope."
                    return False, 14.0, gap, [gap]
                if "edge_computing" in sf_tags and not wants_edge:
                    gap = f"Subfield Mismatch: '{course.course_name}' is an Edge Computing track outside target CS/AI scope."
                    return False, 14.0, gap, [gap]
                if "policy" in sf_tags and "ai_ml" not in sf_tags and not wants_policy:
                    gap = f"Subfield Mismatch: '{course.course_name}' is a Policy/Societies track rather than technical CS/AI."
                    return False, 14.0, gap, [gap]
                if "hpc" in sf_tags and "ai_ml" not in sf_tags and not wants_hpc:
                    gap = f"Subfield Mismatch: '{course.course_name}' is an HPC/Simulation track rather than AI/ML."
                    return False, 14.0, gap, [gap]
                if "hci" in sf_tags and "ai_ml" not in sf_tags and not wants_hci:
                    gap = f"Subfield Mismatch: '{course.course_name}' is an HCI/Usability track rather than core AI/ML."
                    return False, 14.0, gap, [gap]
                if "ar_vr" in sf_tags and "ai_ml" not in sf_tags and not wants_arvr:
                    gap = f"Subfield Mismatch: '{course.course_name}' is an AR/VR track rather than AI/ML."
                    return False, 14.0, gap, [gap]
                if "semiconductor" in sf_tags and "ai_ml" not in sf_tags and not wants_semi:
                    gap = f"Subfield Mismatch: '{course.course_name}' is a Semiconductor/Manufacturing track rather than AI/ML."
                    return False, 14.0, gap, [gap]
                if "networking" in sf_tags and "ai_ml" not in sf_tags and wants_ai_ml and not wants_net:
                    gap = f"Subfield Mismatch: '{course.course_name}' is a Networking/Systems track rather than AI/ML."
                    return False, 14.0, gap, [gap]
                if "software_eng" in sf_tags and "ai_ml" not in sf_tags and "core_cs" not in sf_tags and wants_ai_ml and not wants_se:
                    gap = f"Subfield Mismatch: '{course.course_name}' is a Software Engineering track rather than AI/ML."
                    return False, 14.0, gap, [gap]
            elif any(k in c_full for k in ("ai & societies", "ai and societies", "in devops", "m.sc. devops", "edge computing", "cloud native")):
                if not any(k in target for k in ("devops", "edge computing", "cloud", "societies", "policy")):
                    gap = f"Subfield Mismatch: '{course.course_name}' is outside target technical CS/AI subfields."
                    return False, 14.0, gap, [gap]

            # Block non-technical Master of Arts (MA) degrees for technical CS/AI/Engineering targets
            if wants_ai_ml and not wants_policy and re.match(r"^(?:M\.?\s*A\.?|Master\s+of\s+Arts)\b", (course.course_name or "").strip(), re.I):
                gap = f"Degree-Type Mismatch: '{course.course_name}' is an M.A. (non-technical/business) rather than a technical M.Sc./M.S."
                return False, 14.0, gap, [gap]

            non_cs_applied_tokens = (
                "bioscience", "in the biosciences", "for the environment", "environmental",
                "healthcare", "medicine", "clinical", "nursing", "public health", "biomedical",
                "no prior coding", "no prior technical", "avoids any mathematical",
                "for business", "humanities", "digital health",
            )
            if has_cs_it_bg and any(tok in c_full for tok in non_cs_applied_tokens) and not any(tok in target for tok in non_cs_applied_tokens):
                gap = f"Applied Non-CS Track: '{course.course_name}' targets biology/health/environment/non-math graduates rather than pure CS/AI."
                return False, 14.0, gap, [gap]

        # Unified canonical domain classification & strict anti-distortion compatibility
        student_domain = DomainTaxonomy.classify_student_target(
            preferred_course=pref_course,
            career_objectives=career,
            stream_specialisation=stream,
            track=track,
        )
        ok, d_score, rationale = DomainTaxonomy.check_domain_compatibility(
            student_domain=student_domain,
            course_name=course.course_name,
            specialisation=course.specialisation or "",
            target_signal=target,
            student_stream=stream,
        )
        if ok:
            return True, d_score, rationale, []
        return False, d_score, rationale, [rationale]

    @staticmethod
    def _evaluate_academics(
        academics: Optional[StudentAcademics],
        course: Course,
        university: Optional[University] = None,
        track: str = "POSTGRADUATE",
        eff_min_pct: Optional[float] = None,
        eff_max_backlogs: Optional[int] = None,
        preferences: Optional[Any] = None,
    ) -> Tuple[bool, float, str, List[str]]:
        if not academics:
            return False, 0.0, "No academic records provided.", ["Missing academic records"]

        gaps = []
        notes = []
        score = 88.0

        min_req = float(eff_min_pct if eff_min_pct is not None else (course.min_ug_percentage or 60.0))
        # Permanent anti-inversion guardrail: prevent bulk-import 50-55% rows on top-ranked PG CS/AI masters
        # from looking easier than lower-tier colleges (e.g. York/QMUL/Cardiff/Strathclyde/QUT/Deakin at 50-55%)
        qs_rank = getattr(university, "qs_ranking", None) if university else None
        is_pg_degree = track in {"POSTGRADUATE", "MBA"}
        if is_pg_degree and not getattr(course, "admission_pathways_json", None):
            if qs_rank is not None and qs_rank <= 100:
                min_req = max(min_req, 65.0)
            elif qs_rank is not None and qs_rank <= 200:
                min_req = max(min_req, 60.0)
            elif qs_rank is not None and qs_rank <= 400:
                min_req = max(min_req, 58.0)
        max_bl = int(eff_max_backlogs if eff_max_backlogs is not None else (course.max_backlogs_allowed or 10))

        student_pct, score_lbl = EligibilityEngine._effective_score_for_track(academics, track)
        last_2yr = getattr(academics, "last_2yr_pct", None)
        min_last_2yr = getattr(course, "min_last_2yr_pct", None)
        if min_last_2yr is not None and last_2yr is not None:
            student_pct = float(last_2yr)
            score_lbl = "Last 2-Yr %"
        elif min_last_2yr is not None:
            min_req = max(min_req, float(min_last_2yr))

        # Stage 3: Branching per-program admission pathways & core CS backlog caps override flat defaults
        from types import SimpleNamespace as _SN
        pw_decision, pw_reason = EligibilityEngine.eval_academic_pathways(_SN(academics=academics), course, student_pct)
        pathway_direct = (pw_decision == "DIRECT")
        if pw_decision == "REJECT":
            gaps.append(pw_reason)
            notes.append(pw_reason)
            score -= 45.0
        elif pathway_direct:
            notes.append(pw_reason)
            score = min(98.0, max(score, 84.0))
        elif pw_decision == "CONDITIONAL_OR_REJECT":
            gaps.append(pw_reason)
            notes.append(pw_reason)
            score -= 22.0

        work_exp = academics.work_experience_months or 0
        is_trial_tier = (58.0 <= student_pct <= 61.74)  # CGPA 6.10 - 6.49 Conditional / Trial Track
        is_pathway = bool(getattr(course, "is_pathway_program", False)) or any(
            k in (course.course_name or "").lower() for k in ["pathway", "pre-master", "extended master", "foundation"]
        )
        if student_pct < min_req and not pathway_direct:
            diff = round(min_req - student_pct, 1)
            is_ultra = bool(university and ((university.qs_ranking is not None and university.qs_ranking <= 25) or EligibilityEngine.is_ultra_elite_university(university.name or "", university.qs_ranking)))
            # Metric-aware check: never emit a flat "UG % < 70%" when course specifies last-2-year rule and student lacks that sub-metric
            if min_last_2yr is not None and getattr(academics, "last_2yr_pct", None) is None:
                from app.services.dynamic_rules import eval_academic_metric
                _, _, m_msg = eval_academic_metric(
                    {"overall_pct": student_pct, "last_2yr_pct": None, "work_exp_months": work_exp},
                    {"metric_type": "LAST_2YR_PCT", "min_value": float(min_last_2yr)},
                )
                gaps.append(m_msg)
                notes.append(m_msg)
                score -= max(6.0, min(14.0, diff * 2.0))
            elif is_trial_tier and (is_pathway or not is_ultra or work_exp >= 24):
                actual_cgpa = getattr(academics, "undergraduate_gpa", None)
                cgpa_hint = (
                    f" (CGPA {float(actual_cgpa):.2f})"
                    if actual_cgpa is not None and 0 < float(actual_cgpa) <= 10
                    else ""
                )
                gaps.append(
                    f"CONDITIONAL_TRIAL_TRACK: {score_lbl} {student_pct:.1f}%{cgpa_hint} below {min_req:.1f}% — eligible via Holistic Review, Pre-Master's/Pathway, or Probationary Term-1 Offer (strong exp/SOP)"
                )
                notes.append("Conditional / Holistic Review eligible")
                score -= max(8.0, min(22.0, diff * 2.5))
            else:
                gaps.append(f"{score_lbl} {student_pct:.1f}% is below required {min_req:.1f}% (deficit: {diff}%)")
                notes.append(f"{score_lbl} deficit of {diff}%")
                score -= (diff * 6.5)
        else:
            surplus = round(student_pct - min_req, 1)
            notes.append(f"{score_lbl} {student_pct:.1f}% satisfies minimum {min_req:.1f}% (+{surplus}%)")
            score = min(98.0, 76.0 + min(22.0, surplus * 1.1))

        # Backlogs (not applicable to 10th/12th PU school board students unless entered)
        active_b = academics.active_backlogs or 0
        total_b = academics.total_backlogs_history or 0
        if track not in {"CLASS_10", "PU_12"}:
            if active_b > 0:
                gaps.append(f"Student has {active_b} active backlog(s); universities require all active subjects cleared prior to unconditional admission/visa")
                score -= 25.0
            if total_b > max_bl:
                gaps.append(f"Cleared backlog history ({total_b}) exceeds institutional limit of {max_bl} attempts")
                score -= 30.0
            elif total_b >= 5:
                notes.append(
                    f"{total_b} cleared backlogs accepted ({max_bl} max); submit Consolidated Transcript + All Attempt Marksheets + Backlog Summary Certificate"
                )
            else:
                notes.append(f"Backlogs ({total_b} cleared) within tolerance ({max_bl})")
        else:
            notes.append("Direct school/PU entry assessment")

        # Differentiated Logic: PURSUING (Still Studying) vs COMPLETED (Passed Out)
        acad_status = EligibilityEngine.resolve_academic_status(academics)
        is_pursuing = (acad_status == "PURSUING")
        comp_year = getattr(academics, "completion_year", None)
        cur_year = date.today().year
        target_yr = getattr(preferences, "target_intake_year", None) if preferences else None
        target_season = (getattr(preferences, "target_intake_season", "FALL") or "FALL").upper() if preferences else "FALL"

        if is_pursuing and comp_year and target_yr:
            try:
                cy_i, ty_i = int(comp_year), int(target_yr)
                if cy_i > ty_i:
                    gaps.append(
                        f"GRAD_AFTER_INTAKE: Currently pursuing degree (expected {cy_i}) finishes after target intake ({target_season.title()} {ty_i}) — target Fall {cy_i} or later"
                    )
                    score -= 40.0
                elif cy_i == ty_i and target_season in {"SPRING", "WINTER"}:
                    gaps.append(
                        f"FINAL_YEAR_SPRING_RISK: Currently pursuing degree (expected {cy_i}) typically misses {target_season.title()} {ty_i} (Jan-Mar) final-degree deadlines — confirm completion date or switch to Fall {ty_i}"
                    )
                    score -= 15.0
            except Exception:
                pass

        # Study Gap Rules (ONLY inferred for COMPLETED / passed-out students; <=6 mo pass; >6 mo justify; >=5 yr critical visa risk)
        declared_gap = float(academics.academic_gap_years or 0.0)
        inferred_gap = 0.0
        if (not is_pursuing) and comp_year and 1990 <= int(comp_year) < cur_year:
            net_unaccounted = (cur_year - int(comp_year)) - (float(work_exp or 0) / 12.0)
            if net_unaccounted >= 2.0:
                inferred_gap = round(net_unaccounted, 1)
        gaps_years = declared_gap if is_pursuing else max(declared_gap, inferred_gap)
        gap_months = round(gaps_years * 12)
        if is_pursuing:
            notes.append(
                f"Still Studying (expected {int(comp_year) if comp_year else 'TBD'}): Conditional Offer basis — submit Bonafide/Expected Graduation letter + interim transcripts; final degree & 0 active backlogs required pre-CAS/I-20"
            )
            if university and (university.country or "").lower() == "germany":
                notes.append("Germany APS/uni-assist note: final-year applicants must supply latest semester transcripts and verify completed ECTS credits before deadline")
        elif work_exp <= 0:
            if gap_months >= 60 and not academics.gap_explanation:
                gaps.append(
                    f"CRITICAL_GAP_RISK: {gaps_years:.1f}-year ({gap_months} mo) unexplained gap with 0 work experience and no documented/medical proof — high visa refusal risk; Admission Head review required"
                )
                score -= 30.0
            elif gap_months > 6:
                if not academics.gap_explanation:
                    gaps.append(
                        f"GAP_JUSTIFICATION_REQ: {gap_months} months unexplained gap (> 6 months without work experience) — provide exam/medical/certification proof"
                    )
                    score -= 15.0
                else:
                    notes.append(f"Study gap ({gap_months} mo) documented")
            else:
                notes.append("Passed Out — eligible for Unconditional Offer (study gap <= 6 months)")
        else:
            if gap_months > 120:
                gaps.append(
                    f"Study gap of {gaps_years:.1f} years exceeds 10-year (120 months) limit; Admission Head review required"
                )
                score -= 18.0
            else:
                notes.append(f"Passed Out — Mature Applicant Track: {work_exp} months post-grad work exp covers gap")

        # Work Experience & B.Tech -> MBA Transition (PURSUING undergrad work does NOT count as post-grad full-time experience!)
        min_work = 0 if pathway_direct else EligibilityEngine.effective_mba_min_work_months(
            course.course_name,
            course.work_experience_min_months or 0,
            university.name if university else "",
        )
        eff_postgrad_work = 0 if (is_pursuing and min_work > 0) else work_exp
        if eff_postgrad_work < min_work:
            needed = min_work - eff_postgrad_work
            if is_pursuing and work_exp > 0:
                gaps.append(
                    f"Requires {min_work} months post-grad work experience (current degree still in progress; pre-grad experience does not qualify) — route to Early-Career MBA / MiM / MEM"
                )
            elif track == "MBA" and eff_postgrad_work < 12:
                gaps.append(
                    f"Requires {min_work} months post-grad work experience; student has {eff_postgrad_work} months — route to Early-Career MBA / MiM / MEM"
                )
            else:
                gaps.append(f"Requires {min_work} months work experience; student has {eff_postgrad_work} months (deficit: {needed} months)")
            score -= 20.0
        elif track == "MBA" and eff_postgrad_work < 12 and min_work == 0:
            notes.append("Fresher-Friendly MBA / Management Alternative (0 Yr Work Exp)")

        score = max(0.0, min(100.0, score))
        passed = len(gaps) == 0
        return passed, score, "; ".join(notes), gaps

    POST_EXP_MBA_UNIS = (
        "university of manchester", "university of melbourne", "university of queensland",
        "cardiff university", "queen's university belfast", "queen`s university belfast",
        "university of wollongong", "university of edinburgh", "university of birmingham",
        "university of bristol", "university of leeds", "university of glasgow",
        "durham university", "university of bath", "cranfield", "university of nottingham",
        "university of warwick", "imperial college", "london business school",
        "university of oxford", "university of cambridge", "trinity college dublin",
        "university college dublin", "university of sydney", "monash university",
        "australian national university", "western australia", "mcgill", "university of toronto",
        "university of british columbia", "york university", "western university",
        "university of ottawa", "northeastern university",
    )
    _POST_EXP_UNSW_RX = re.compile(r"\bunsw\b|\bnew\s+south\s+wales\b", re.I)

    @classmethod
    def is_post_exp_mba_university(cls, university_name: str) -> bool:
        """Word-boundary check prevents 'unsw' from falsely matching 'New Brunswick'."""
        u_low = (university_name or "").lower().replace("’", "'").strip()
        if not u_low:
            return False
        if cls._POST_EXP_UNSW_RX.search(u_low):
            return True
        return any(u in u_low for u in cls.POST_EXP_MBA_UNIS)

    @staticmethod
    def effective_mba_min_work_months(course_name: str, db_min_work_months: int = 0, university_name: str = "") -> int:
        """Guard against raw CSV rows defaulting traditional/executive/global/professional MBAs to 0 months work experience."""
        raw_min = int(db_min_work_months or 0)
        if raw_min > 0:
            return raw_min
        cname = (course_name or "").lower().strip()
        is_mba = bool(re.search(r"\bmba\b", cname)) or "master of business administration" in cname or "masters of business administration" in cname
        if not is_mba:
            return 0
        if any(k in cname for k in ("international mba", "imba", "early career", "early-career", "international master of business administration")):
            return 0
        if any(k in cname for k in ("executive mba", "emba", "mba (global)", "mba advanced", "part-time mba")):
            return 36
        if any(k in cname for k in ("global mba", "global master of business administration", "professional mba", "professional master of business administration", "professional masters of business administration")):
            return 24
        if EligibilityEngine.is_post_exp_mba_university(university_name):
            return 36
        return 0

    @staticmethod
    def classify_management_track(course_name: str, degree_level: str = "", min_work_months: int = 0, university_name: str = "") -> Optional[str]:
        """Classify management programs into the 4 counselor pathways."""
        cname = (course_name or "").lower()
        dlev = (degree_level or "").upper()
        if dlev not in {"PG", "MBA", "MASTER", "MASTERS", "POSTGRADUATE", ""} and "master" not in cname and "mba" not in cname and "msc" not in cname and "mim" not in cname and "mem" not in cname:
            return None
        if any(k in cname for k in ("engineering management", "technology management", "tech management")) or re.search(r"\bmem\b", cname):
            return "MEM"
        if re.search(r"\bmba\b", cname) or "master of business administration" in cname:
            eff_min = EligibilityEngine.effective_mba_min_work_months(course_name, min_work_months, university_name)
            return "Traditional MBA" if eff_min >= 24 else "Direct-Entry MBA"
        if any(k in cname for k in ("master in management", "master of management", "msc management", "international management", "cems", "business management")) or re.search(r"\bmim\b", cname):
            return "MiM"
        return None

    @staticmethod
    def _canonical_exam_type(raw_type: Optional[str]) -> str:
        clean = " ".join((raw_type or "").strip().upper().split())
        if not clean:
            return "OTHER"
        alias = {
            "IELTS ACADEMIC": "IELTS",
            "IELTS GENERAL": "IELTS",
            "IELTS UKVI": "IELTS",
            "TOEFL IBT": "TOEFL",
            "TOEFL HOME": "TOEFL",
            "TOEFL HOME EDITION": "TOEFL",
            "PTE ACADEMIC": "PTE",
            "PTE UKVI": "PTE",
            "DET": "DUOLINGO",
            "DUOLINGO ENGLISH TEST": "DUOLINGO",
            "GRE GENERAL": "GRE",
            "GMAT FOCUS": "GMAT",
            "GMAT FOCUS EDITION": "GMAT",
            "DIGITAL SAT": "SAT",
        }
        if clean in alias:
            return alias[clean]
        for prefix in ("IELTS", "TOEFL", "PTE", "DUOLINGO", "GMAT", "GRE", "SAT", "ACT"):
            if clean.startswith(prefix):
                return prefix
        return clean

    @staticmethod
    def _english_to_ielts_equiv(exam_type: str, overall_score: Optional[float]) -> float:
        s = float(overall_score or 0.0)
        if s <= 0:
            return 0.0
        if exam_type == "IELTS":
            return s
        if exam_type == "TOEFL":
            # ETS moved to 1-6 band scale (0.5 steps) on Jan 21, 2026 while reporting 0-120 until Jan 2028
            if s <= 6.0:
                if s >= 5.5: return 8.0
                if s >= 5.0: return 7.0
                if s >= 4.5: return 6.5
                if s >= 4.0: return 6.0
                return 5.5
            if s >= 110: return 8.0
            if s >= 100: return 7.0
            if s >= 90: return 6.5
            if s >= 80: return 6.0
            if s >= 60: return 5.5
            return 5.0
        if exam_type == "PTE":
            if s >= 79: return 8.0
            if s >= 73: return 7.5
            if s >= 65: return 7.0
            if s >= 59.5: return 6.5
            if s >= 50: return 6.0
            return 5.5
        if exam_type == "DUOLINGO":
            if s >= 150: return 8.0
            if s >= 140: return 7.5
            if s >= 130: return 7.0
            if s >= 120: return 6.5
            if s >= 110: return 6.0
            return 5.5
        return 6.0

    @staticmethod
    def toefl_120_to_band_2026(score_120: Optional[float]) -> Optional[float]:
        """Normalizes TOEFL iBT 0-120 score to ETS 2026 1-6 band scale (0.5 steps)."""
        if score_120 is None:
            return None
        s = float(score_120)
        if s <= 6.0:
            return s
        if s >= 110: return 5.5
        if s >= 100: return 5.0
        if s >= 90: return 4.5
        if s >= 80: return 4.0
        if s >= 65: return 3.5
        return 3.0

    @staticmethod
    def _parse_json_field(val: Any) -> Any:
        if val is None:
            return None
        if isinstance(val, (list, dict)):
            return val
        if isinstance(val, str):
            s = val.strip()
            if not s:
                return None
            try:
                return json.loads(s)
            except Exception:
                return None
        return None

    @staticmethod
    def _parse_iso_date(val: Any) -> Optional[date]:
        if not val:
            return None
        if isinstance(val, datetime):
            return val.date()
        if isinstance(val, date):
            return val
        try:
            return date.fromisoformat(str(val)[:10])
        except Exception:
            return None

    @staticmethod
    def _resolve_annual_tuition_local(course: Course, preferences: Optional[StudentPreferences] = None) -> float:
        """Converts TOTAL_PROGRAM / PER_SEMESTER tuition to ANNUAL before cost comparison."""
        raw_fee = EligibilityEngine._resolve_intake_tuition(course, preferences)
        if raw_fee <= 0:
            return 0.0
        basis = (getattr(course, "fee_basis", None) or "ANNUAL").upper().strip()
        dur_months = int(getattr(course, "duration_months", None) or 12)
        if basis == "TOTAL_PROGRAM" and dur_months > 12:
            return round(raw_fee / (dur_months / 12.0), 2)
        if basis == "PER_SEMESTER":
            return round(raw_fee * 2.0, 2)
        return raw_fee

    @staticmethod
    def eval_academic_pathways(student: Any, course: Course, student_pct: float) -> Tuple[Optional[str], str]:
        """
        Stage 3 branching pathway evaluator:
        - Checks core_cs_backlog_cap (e.g. Windsor: reject if >= 2 core CS backlogs)
        - Checks explicit max_cleared_backlogs override
        - Evaluates admission_pathways_json (OR-ed pathways, e.g. TU Dublin 2.1 CS / 0 mo vs 2.2 CS / 24 mo)
        Returns (decision_or_None, reason). None means fall through to baseline checks.
        """
        acad = getattr(student, "academics", None)
        if not acad:
            return None, ""
        core_bl = int(getattr(acad, "core_cs_backlogs", 0) or 0)
        cleared_bl = int(getattr(acad, "total_backlogs_history", 0) or 0)
        work_exp_mo = int(getattr(acad, "work_experience_months", 0) or 0)
        last_2yr = getattr(acad, "last_2yr_pct", None)
        core_cap = getattr(course, "core_cs_backlog_cap", None)
        max_cleared = getattr(course, "max_cleared_backlogs", None)

        if core_cap is not None and core_bl >= int(core_cap):
            return "REJECT", f"Core CS backlogs ({core_bl}) hit program cap ({int(core_cap)})"
        if max_cleared is not None and cleared_bl > int(max_cleared):
            return "REJECT", f"Cleared backlogs ({cleared_bl}) exceed program maximum ({int(max_cleared)})"

        pathways = EligibilityEngine._parse_json_field(getattr(course, "admission_pathways_json", None))
        if isinstance(pathways, list) and pathways:
            bg_str = f"{getattr(acad, 'highest_qualification', '') or ''} {getattr(acad, 'stream_specialisation', '') or ''}".lower()
            is_cs_major = any(k in bg_str for k in ("computer science", "cse", "information technology", "software engineering", "computing", "b.tech cs", "b.e. cs", "bca", "bsc cs"))
            for p in pathways:
                if not isinstance(p, dict):
                    continue
                major_ok = (not p.get("requires_cs_major")) or is_cs_major
                pct_val = float(last_2yr) if (p.get("use_last_2yr") and last_2yr is not None) else float(student_pct)
                min_pct = float(p.get("min_ug_pct", 0.0))
                min_exp = int(p.get("min_exp_mo", 0))
                if major_ok and pct_val >= min_pct and work_exp_mo >= min_exp:
                    return "DIRECT", f"Matched admission pathway ({p.get('ug_honours') or f'{min_pct:g}%'}, {min_exp}m+ exp)"
            return "CONDITIONAL_OR_REJECT", "No admission pathway satisfied (percentage/major/experience requirement)"

        return None, ""

    @staticmethod
    def _exam_validity_status(
        exam_type: str,
        exam_date: Any,
        reference_date: Optional[date] = None,
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Checks standardized international score validity windows against intake start date
        (or today when intake is not specified):
        - IELTS / TOEFL / PTE / Duolingo / OET: 2 years from test date
        - GRE / GMAT / SAT / ACT: 5 years from test date
        Returns (is_valid, expired_msg, expiring_soon_note).
        """
        if not exam_date:
            return True, None, None
        try:
            if isinstance(exam_date, datetime):
                d = exam_date.date()
            elif isinstance(exam_date, str):
                d = date.fromisoformat(exam_date[:10])
            else:
                d = exam_date
            years = 5 if exam_type in {"GRE", "GMAT", "SAT", "ACT"} else 2
            try:
                expiry = date(d.year + years, d.month, d.day)
            except ValueError:
                expiry = date(d.year + years, d.month, 28)
            ref = reference_date or date.today()
            days_left = (expiry - ref).days
            if days_left < 0:
                ref_lbl = "intake start" if reference_date else "today"
                return (
                    False,
                    f"{exam_type} scorecard (taken {d.isoformat()}) expires on {expiry.strftime('%d %b %Y')} before {ref_lbl} ({years}-yr validity exceeded) — fresh sitting required",
                    None,
                )
            if days_left <= 180:
                return (
                    True,
                    None,
                    f"{exam_type} valid until {expiry.strftime('%d %b %Y')} (expires within 6 months — submit before expiry)",
                )
            return True, None, None
        except Exception:
            return True, None, None

    @staticmethod
    def _evaluate_examinations(
        examinations: List[StudentExamination],
        course: Course,
        track: str = "POSTGRADUATE",
        eff_min_ielts: Optional[float] = None,
        university: Optional[University] = None,
        reference_date: Optional[date] = None,
    ) -> Tuple[bool, float, str, List[str], List[ProfileImprovementItem]]:
        gaps = []
        notes = []
        improvements: List[ProfileImprovementItem] = []
        score = 84.0

        norm_exams = [
            (EligibilityEngine._canonical_exam_type(e.exam_type), e)
            for e in (examinations or [])
        ]

        req_ielts = float(eff_min_ielts if eff_min_ielts is not None else (course.min_ielts_overall or 6.5))
        req_sub = float(course.min_ielts_subscore or 6.0)
        req_toefl = float(course.min_toefl_overall or max(90, int(round(60 + max(0.0, req_ielts - 6.0) * 34))))
        req_pte = float(course.min_pte_overall or max(59.5, round(50 + max(0.0, req_ielts - 6.0) * 19, 1)))
        req_det = int(getattr(course, "min_duolingo_overall", None) or max(120, int(round(110 + max(0.0, req_ielts - 6.0) * 20))))

        eng_types = {"IELTS", "TOEFL", "PTE", "DUOLINGO"}
        completed_eng = [
            (et, e) for et, e in norm_exams
            if et in eng_types and (e.status or "").upper() == "COMPLETED" and e.overall_score is not None
        ]
        booked_eng = [
            (et, e) for et, e in norm_exams
            if et in eng_types and (e.status or "").upper() == "BOOKED"
        ]

        evaluated_eng = []
        expired_eng_msgs = []
        for et, e in completed_eng:
            is_valid, exp_msg, soon_msg = EligibilityEngine._exam_validity_status(
                et, getattr(e, "exam_date", None), reference_date=reference_date
            )
            if not is_valid:
                expired_eng_msgs.append((et, e, exp_msg))
                continue
            if soon_msg:
                notes.append(soon_msg)
            equiv = EligibilityEngine._english_to_ielts_equiv(et, e.overall_score)
            if et == "IELTS":
                curr_overall = float(e.overall_score)
                sub_scores = [
                    x for x in [
                        e.score_sub_reading,
                        e.score_sub_writing,
                        e.score_sub_listening,
                        e.score_sub_speaking,
                    ] if x is not None
                ]
                min_sub = min(sub_scores) if sub_scores else None
                passed_this = curr_overall >= req_ielts and (min_sub is None or min_sub >= req_sub)
                evaluated_eng.append((passed_this, equiv, et, e, min_sub if min_sub is not None else curr_overall))
            elif et == "TOEFL":
                t_val = float(e.overall_score)
                passed_this = (t_val >= 4.5) if t_val <= 6.0 else (t_val >= req_toefl)
                evaluated_eng.append((passed_this, equiv, et, e, None))
            elif et == "PTE":
                passed_this = float(e.overall_score) >= req_pte
                evaluated_eng.append((passed_this, equiv, et, e, None))
            else:  # DUOLINGO
                det_accepted = getattr(course, "accepts_det", None)
                c_country = (university.country if university else "").strip().lower()
                is_aus_blocked = c_country == "australia" and getattr(course, "confidence_level", "") != "VERIFIED_OFFICIAL"
                passed_this = (float(e.overall_score) >= req_det) and (det_accepted is True) and (not is_aus_blocked)
                evaluated_eng.append((passed_this, equiv, et, e, None))

        if evaluated_eng:
            # Prefer passing exam with highest IELTS equivalence; otherwise highest IELTS equivalence overall
            evaluated_eng.sort(key=lambda item: (1 if item[0] else 0, item[1]), reverse=True)
            best_pass, _, best_type, best_exam, best_sub = evaluated_eng[0]

            if best_pass:
                if best_type == "IELTS":
                    notes.append(f"IELTS {best_exam.overall_score} (min sub {best_sub}) meets requirement of {req_ielts} (min {req_sub})")
                elif best_type == "TOEFL":
                    notes.append(f"TOEFL {best_exam.overall_score} meets requirement of {req_toefl}")
                elif best_type == "PTE":
                    notes.append(f"PTE {best_exam.overall_score} meets requirement of {req_pte}")
                else:
                    notes.append(f"Duolingo {best_exam.overall_score} meets requirement of {req_det}+")
                if len(evaluated_eng) > 1:
                    extra_labels = ", ".join(f"{et} {ex.overall_score}" for _, _, et, ex, _ in evaluated_eng[1:])
                    notes.append(f"Additional English scorecard(s) on file: {extra_labels}")
                score += 14.0
            else:
                if best_type == "IELTS":
                    curr_overall = float(best_exam.overall_score)
                    deficit_overall = max(0.0, req_ielts - curr_overall)
                    gap_parts = []
                    if curr_overall < req_ielts:
                        gap_parts.append(f"IELTS score {curr_overall} is below required {req_ielts}")
                    if best_sub is not None and best_sub < req_sub:
                        gap_parts.append(f"sub-score {best_sub} is below required {req_sub}")
                    gap_text = "; ".join(gap_parts) if gap_parts else f"IELTS sub-score check below required {req_sub}"
                    gaps.append(gap_text)
                    rec_action = (
                        f"Enroll in targeted IELTS prep targeting +{deficit_overall} band overall lift."
                        if deficit_overall > 0
                        else f"Retake / One Skill Retake to lift weak IELTS band(s) from {best_sub} to {req_sub}+."
                    )
                    improvements.append(ProfileImprovementItem(
                        parameter_name="IELTS_SCORE",
                        current_value=f"{curr_overall} (sub: {best_sub})",
                        required_value=f"{req_ielts} (sub: {req_sub})",
                        gap_description=gap_text,
                        is_achievable=True,
                        recommended_action=rec_action,
                        estimated_time_weeks=6,
                        expected_outcome=f"Achieve IELTS {req_ielts}+ (min {req_sub} per band) meeting direct admission language thresholds.",
                    ))
                elif best_type == "TOEFL":
                    gaps.append(f"TOEFL score {best_exam.overall_score} is below required {req_toefl}")
                    improvements.append(ProfileImprovementItem(
                        parameter_name="TOEFL_SCORE",
                        current_value=str(best_exam.overall_score),
                        required_value=str(req_toefl),
                        gap_description=f"TOEFL score {best_exam.overall_score} below required {req_toefl}",
                        is_achievable=True,
                        recommended_action="Complete targeted TOEFL mock practice focusing on weak sections.",
                        estimated_time_weeks=5,
                        expected_outcome=f"Reach TOEFL score {req_toefl}+",
                    ))
                elif best_type == "PTE":
                    gaps.append(f"PTE score {best_exam.overall_score} below required {req_pte}")
                    improvements.append(ProfileImprovementItem(
                        parameter_name="PTE_SCORE",
                        current_value=str(best_exam.overall_score),
                        required_value=str(req_pte),
                        gap_description=f"PTE score {best_exam.overall_score} below required {req_pte}",
                        is_achievable=True,
                        recommended_action="Book PTE Academic retake following 3 weeks of timed practice.",
                        estimated_time_weeks=4,
                        expected_outcome=f"Attain PTE {req_pte}+",
                    ))
                else:
                    gaps.append(f"Duolingo score {best_exam.overall_score} below required {req_det}")
                    improvements.append(ProfileImprovementItem(
                        parameter_name="DUOLINGO_SCORE",
                        current_value=str(best_exam.overall_score),
                        required_value=str(req_det),
                        gap_description=f"Duolingo score {best_exam.overall_score} below required {req_det}",
                        is_achievable=True,
                        recommended_action="Complete Duolingo English Test retake targeting section fluency.",
                        estimated_time_weeks=3,
                        expected_outcome=f"Reach Duolingo {req_det}+",
                    ))
                score -= 28.0
        elif booked_eng:
            b_type, b_exam = booked_eng[0]
            target_str = f" (target {b_exam.overall_score})" if b_exam.overall_score else ""
            gaps.append(f"{b_type} exam booked{target_str}; official scorecard required for unconditional offer")
            improvements.append(ProfileImprovementItem(
                parameter_name="ENGLISH_TEST_BOOKED",
                current_value=f"{b_type} Booked",
                required_value=f"IELTS {req_ielts} / TOEFL {req_toefl} / PTE {req_pte}",
                gap_description="Final official English test scorecard is pending release.",
                is_achievable=True,
                recommended_action=f"Complete scheduled {b_type} sitting and upload official TRF.",
                estimated_time_weeks=3,
                expected_outcome="Convert conditional offer to unconditional admission.",
            ))
            score -= 20.0
        elif expired_eng_msgs:
            exp_type, exp_exam, exp_msg = expired_eng_msgs[0]
            gaps.append(exp_msg)
            improvements.append(ProfileImprovementItem(
                parameter_name="ENGLISH_TEST_EXPIRED",
                current_value=f"{exp_type} {exp_exam.overall_score} (Expired)",
                required_value=f"Valid {exp_type} within 2 Years (IELTS {req_ielts}+ equiv)",
                gap_description=exp_msg,
                is_achievable=True,
                recommended_action=f"Book a fresh {exp_type} / PTE / TOEFL sitting; scorecards older than 2 years are invalid for CAS/I-20/Study Permit.",
                estimated_time_weeks=4,
                expected_outcome="Restore valid 2-year English proficiency certificate for visa & admission.",
            ))
            score -= 34.0
        else:
            gaps.append(f"English language test not completed; IELTS {req_ielts} or equivalent required")
            improvements.append(ProfileImprovementItem(
                parameter_name="ENGLISH_TEST_REQUIRED",
                current_value="NOT_ATTEMPTED",
                required_value=f"IELTS {req_ielts} / PTE {req_pte}",
                gap_description="Mandatory English proficiency certification is missing.",
                is_achievable=True,
                recommended_action=(
                    "Book and complete IELTS, TOEFL, or PTE Academic."
                    if ((university.country if university else "").strip().lower() == "australia" or getattr(course, "accepts_det", None) is not True)
                    else "Book and complete IELTS, TOEFL, PTE Academic, or Duolingo test."
                ),
                estimated_time_weeks=6,
                expected_outcome="Fulfill mandatory study visa and university language conditions.",
            ))
            score -= 36.0

        # Aptitude evaluation (GRE / GMAT / SAT / ACT) across multiple entered tests with 5-year validity check
        gre_exams = []
        gmat_exams = []
        sat_exams = []
        act_exams = []
        for et, e in norm_exams:
            st_u = (e.status or "").upper()
            if et not in {"GRE", "GMAT", "SAT", "ACT"} or st_u not in {"COMPLETED", "BOOKED"}:
                continue
            if st_u == "COMPLETED":
                is_apt_valid, apt_exp_msg, apt_soon_msg = EligibilityEngine._exam_validity_status(
                    et, getattr(e, "exam_date", None), reference_date=reference_date
                )
                if not is_apt_valid and apt_exp_msg:
                    gaps.append(apt_exp_msg)
                    improvements.append(ProfileImprovementItem(
                        parameter_name=f"{et}_EXPIRED",
                        current_value=f"{et} {e.overall_score} (Expired)",
                        required_value=f"Valid {et} within 5 Years",
                        gap_description=apt_exp_msg,
                        is_achievable=True,
                        recommended_action=f"Retake {et} because official scores older than 5 years cannot be reported.",
                        estimated_time_weeks=6,
                        expected_outcome=f"Valid {et} score for admission submission.",
                    ))
                    score -= 12.0
                    continue
                if apt_soon_msg:
                    notes.append(apt_soon_msg)
            if et == "GRE":
                gre_exams.append(e)
            elif et == "GMAT":
                gmat_exams.append(e)
            elif et == "SAT" and st_u == "COMPLETED" and e.overall_score:
                sat_exams.append(e)
            elif et == "ACT" and st_u == "COMPLETED" and e.overall_score:
                act_exams.append(e)

        best_gre = max(gre_exams, key=lambda x: ((x.score_sub_quant or 0), (x.overall_score or 0)), default=None)
        best_gmat = max(gmat_exams, key=lambda x: (x.overall_score or 0), default=None)

        gre_policy = (getattr(course, "gre_policy", None) or "UNKNOWN").upper().strip()
        if gre_policy == "UNKNOWN":
            gre_policy = "REQUIRED" if getattr(course, "gre_required", False) else "OPTIONAL"
        explicit_quant_min = getattr(course, "gre_quant_min", None)
        if explicit_quant_min is None:
            explicit_quant_min = getattr(course, "min_gre_quant", None)

        if track in {"POSTGRADUATE", "MBA"} and gre_policy in {"REQUIRED", "INTL_REQUIRED"}:
            if best_gre and (best_gre.status or "").upper() == "COMPLETED" and (best_gre.score_sub_quant is not None or best_gre.overall_score is not None):
                curr_quant = best_gre.score_sub_quant if best_gre.score_sub_quant is not None else int(round((best_gre.overall_score or 300) * 0.51))
                if explicit_quant_min is None:
                    # NEVER reject on a global hardcoded GRE 160 cutoff!
                    notes.append(f"GRE submitted (Quant {curr_quant}); no published minimum Quant cutoff — holistic review")
                    score += 4.0
                elif curr_quant >= int(explicit_quant_min):
                    notes.append(f"GRE Quant {curr_quant} meets requirement of {int(explicit_quant_min)}")
                    score += 8.0
                else:
                    q_def = int(explicit_quant_min) - int(curr_quant)
                    gaps.append(f"GRE Quant score {curr_quant} is below required {int(explicit_quant_min)} (deficit: {q_def})")
                    improvements.append(ProfileImprovementItem(
                        parameter_name="GRE_QUANT",
                        current_value=str(curr_quant),
                        required_value=str(int(explicit_quant_min)),
                        gap_description=f"GRE Quantitative score {curr_quant} below required cutoff of {int(explicit_quant_min)} (deficit: {q_def})",
                        is_achievable=True,
                        recommended_action="Structured GRE Quant preparation targeting weak problem types.",
                        estimated_time_weeks=8,
                        expected_outcome=f"Raise GRE Quant to {int(explicit_quant_min)}+",
                    ))
                    score -= min(22.0, max(8.0, q_def * 4.0))
            elif track == "MBA" and best_gmat and (best_gmat.status or "").upper() == "COMPLETED" and (best_gmat.overall_score or 0) >= 600:
                notes.append(f"GMAT {best_gmat.overall_score} satisfies MBA quantitative test requirement")
                score += 8.0
            else:
                req_desc = f"Quant cutoff: {int(explicit_quant_min)}" if explicit_quant_min is not None else "no published Quant cutoff"
                gaps.append(f"GRE is mandatory for this course ({req_desc}); student has not attempted GRE")
                improvements.append(ProfileImprovementItem(
                    parameter_name="GRE_MANDATORY",
                    current_value="NOT_ATTEMPTED",
                    required_value=(f"GRE Quant {int(explicit_quant_min)}+" if explicit_quant_min is not None else "GRE Scorecard"),
                    gap_description="Course requires GRE quantitative evaluation.",
                    is_achievable=True,
                    recommended_action="Register for GRE and prepare with quantitative practice sets.",
                    estimated_time_weeks=10,
                    expected_outcome=(f"Attain required GRE Quant {int(explicit_quant_min)}+" if explicit_quant_min is not None else "Submit valid GRE scorecard"),
                ))
                score -= 30.0
        else:
            if best_gre and best_gre.overall_score:
                curr_q = best_gre.score_sub_quant if best_gre.score_sub_quant is not None else int(round((best_gre.overall_score or 300) * 0.51))
                q_str = f" (Q:{curr_q})" if curr_q else ""
                if gre_policy in {"OPTIONAL", "NOT_ACCEPTED"} and curr_q and curr_q < 160:
                    notes.append(f"DO_NOT_SUBMIT_GRE advisory: GRE Quant {curr_q} is below typical competitive advisory (160); omit GRE since policy is {gre_policy}")
                else:
                    notes.append(f"GRE {best_gre.overall_score}{q_str} strengthens quantitative profile")
                    if best_gre.overall_score >= 310:
                        score += 4.0
            if best_gmat and best_gmat.overall_score:
                from app.services.dynamic_rules import check_test_relevance
                is_tech_track = track in {"POSTGRADUATE", "DOCTORATE"} and any(
                    k in (getattr(course, "course_name", "") or "").lower()
                    for k in ("computer", "ai", "artificial", "machine", "data", "software", "engineering", "computing")
                )
                if is_tech_track and not getattr(course, "gmat_required", False):
                    rel_flags = check_test_relevance("cs_ai", False, best_gmat.overall_score)
                    for rf in rel_flags:
                        notes.append(rf)
                else:
                    notes.append(f"GMAT {best_gmat.overall_score} strengthens management profile")
                    if best_gmat.overall_score >= 620:
                        score += 4.0
            if track in {"CLASS_10", "PU_12"} and sat_exams:
                best_sat = max(sat_exams, key=lambda x: x.overall_score or 0)
                notes.append(f"SAT {best_sat.overall_score} supports merit scholarships")
                if (best_sat.overall_score or 0) >= 1300:
                    score += 5.0
            if track in {"CLASS_10", "PU_12"} and act_exams:
                best_act = max(act_exams, key=lambda x: x.overall_score or 0)
                notes.append(f"ACT {best_act.overall_score} supports UG merit review")

        passed = len(gaps) == 0
        score = max(0.0, min(100.0, score))
        return passed, score, "; ".join(notes), gaps, improvements

    @staticmethod
    def _resolve_intake_tuition(course: Course, preferences: Optional[StudentPreferences] = None) -> float:
        season = (getattr(preferences, "target_intake_season", None) or "FALL").upper()
        spring_fee = getattr(course, "spring_tuition_fee", None)
        if season == "SPRING" and spring_fee is not None and float(spring_fee) > 0:
            return float(spring_fee)
        return float(course.annual_tuition_fee or 0.0)

    @staticmethod
    def _evaluate_financials(
        financials: Optional[StudentFinancials],
        course: Course,
        university: University,
        preferences: Optional[StudentPreferences] = None
    ) -> Tuple[bool, float, str, List[str], List[ProfileImprovementItem]]:
        if not financials:
            return False, 0.0, "No financial details declared.", ["Missing financial declaration"], []

        from app.services.accommodation_service import AccommodationService
        from app.services.currency_service import CurrencyService

        acc_bench = AccommodationService.get_live_accommodation_benchmark(
            country=university.country,
            city=university.city or "Central",
            university_name=university.name,
            verified_annual_local=getattr(university, "annual_accommodation_local", None),
            verified_currency=getattr(university, "accommodation_currency", None),
        )
        raw_living_local = float(acc_bench.get("total_living_annual_local") or 0.0)
        visa_floor_local = get_visa_floor_annual_local(university.country, university.city or "")
        floor_curr = (COUNTRY_VISA_FLOORS.get(university.country) or {}).get("currency") or course.tuition_fee_currency
        if visa_floor_local > raw_living_local and floor_curr:
            annual_living = float(CurrencyService.convert(visa_floor_local, floor_curr, "INR"))
        else:
            annual_living = float(acc_bench.get("total_living_annual_inr") or 1200000.0)
        eff_tuition = EligibilityEngine._resolve_annual_tuition_local(course, preferences)
        live_tuition_inr = (
            CurrencyService.convert(eff_tuition, course.tuition_fee_currency, "INR")
            if (eff_tuition > 0 and course.tuition_fee_currency)
            else float(course.annual_tuition_fee_inr or 0.0)
        )
        annual_total_cost = live_tuition_inr + annual_living

        notes = []
        gaps = []
        improvements: List[ProfileImprovementItem] = []

        available_budget = financials.total_family_budget_inr or 0.0
        annual_budget = financials.annual_budget_inr or 0.0

        co_status = getattr(financials, "student_co_applicant_status", "PARENTS_AVAILABLE") or "PARENTS_AVAILABLE"
        is_orphan = bool(
            getattr(financials, "is_orphan_applicant", False)
            or co_status in {"ORPHAN", "NONE_ORPHAN_OR_INDEPENDENT"}
        )
        is_guardian = co_status == "LEGAL_GUARDIAN_OR_SIBLING"
        is_salaried = bool(getattr(financials, "is_currently_salaried", False))
        monthly_salary = float(getattr(financials, "monthly_salary_inr", 0.0) or 0.0)

        if is_orphan:
            notes.append(
                "Independent / No Co-Applicant Track: Parent co-applicant waived; routes to self-collateral, Prodigy Finance / MPOWER, or low-tuition public options"
            )
        elif is_guardian:
            notes.append(
                "Legal Guardian / Sibling Co-Applicant Track: Eligible for SBI / Avanse education loan with earning guardian, sibling, or spouse co-applicant"
            )

        if annual_budget >= annual_total_cost:
            notes.append(f"Annual budget (₹{annual_budget:,.0f}) covers annual tuition + living (₹{annual_total_cost:,.0f})")
            score = 96.0
            passed = True
        elif available_budget >= annual_total_cost:
            notes.append(f"Total liquid budget (₹{available_budget:,.0f}) covers Year 1 cost (₹{annual_total_cost:,.0f})")
            score = 86.0
            passed = True
        elif is_orphan:
            deficit = max(0.0, annual_total_cost - max(annual_budget, available_budget))
            is_low_cost_public = live_tuition_inr <= 300000.0
            is_prodigy_eligible = (
                (course.degree_level or "").upper() in {"POSTGRADUATE", "PG"}
                and university.qs_ranking is not None
                and university.qs_ranking <= 300
            )
            if financials.has_property_collateral:
                notes.append(f"Self-Collateral / FD Route: ₹{deficit:,.0f} covered against own FD or property")
                score = 82.0
                passed = True
            elif is_salaried and monthly_salary >= 40000.0 and (deficit <= 3500000.0 or is_prodigy_eligible):
                notes.append(
                    f"Salaried Independent Route (₹{monthly_salary:,.0f}/mo): Eligible for Prodigy Finance or self-income personal loan. Counselor Visa Check required for embassy proof-of-funds acceptance."
                )
                score = 78.0
                passed = True
            elif is_low_cost_public or (is_prodigy_eligible and financials.loan_required):
                notes.append(
                    f"No-Co-Applicant Route: ₹{deficit:,.0f} matched to {'low-tuition public university' if is_low_cost_public else 'Prodigy Finance / MPOWER eligible Master’s'}"
                )
                score = 76.0
                passed = True
            else:
                gaps.append(
                    f"Requires Co-Applicant / Scholarship: ₹{deficit:,.0f} shortfall without parent co-applicant, collateral, or ₹40k+/mo salary"
                )
                improvements.append(ProfileImprovementItem(
                    parameter_name="NO_CO_APPLICANT_FUNDING",
                    current_value="No Co-Applicant / Collateral",
                    required_value=f"Scholarship or No-Co-Signer Loan for ₹{deficit:,.0f}",
                    gap_description=f"High-cost program (₹{annual_total_cost:,.0f}/yr) requires co-applicant, collateral, or external scholarship.",
                    is_achievable=True,
                    recommended_action="Target Germany public universities (€11,904 Sperrkonto), Prodigy-supported Master's, or full scholarships.",
                    estimated_time_weeks=4,
                    expected_outcome="Unlocks financially viable no-co-applicant admission & visa approval.",
                ))
                score = 50.0
                passed = False
        elif financials.loan_required:
            deficit = annual_total_cost - max(annual_budget, available_budget)
            if financials.loan_eligibility_status in ["PRE_APPROVED", "ELIGIBLE"] or financials.has_property_collateral:
                notes.append(f"Budget deficit of ₹{max(0.0, deficit):,.0f} supported via Loan Vidya education loan sanction")
                score = 78.0
                passed = True
            else:
                gaps.append(f"Estimated annual shortfall of ₹{max(0.0, deficit):,.0f}; education loan pre-qualification required")
                improvements.append(ProfileImprovementItem(
                    parameter_name="LOAN_PRE_APPROVAL",
                    current_value="UNKNOWN",
                    required_value=f"Loan Pre-sanction of ₹{max(0.0, deficit):,.0f}",
                    gap_description=f"Annual budget shortfall of ₹{max(0.0, deficit):,.0f} requires verified financing structure.",
                    is_achievable=True,
                    recommended_action="Initiate pre-visa education loan sanction via Loan Vidya (Learn Overseas loan partner).",
                    estimated_time_weeks=3,
                    expected_outcome=f"Secure sanction letter for ₹{max(0.0, deficit):,.0f} covering tuition and visa maintenance.",
                ))
                score = 52.0
                passed = False
        else:
            deficit = annual_total_cost - available_budget
            gaps.append(f"Annual cost of ₹{annual_total_cost:,.0f} exceeds family budget by ₹{deficit:,.0f}")
            improvements.append(ProfileImprovementItem(
                parameter_name="ADDITIONAL_FUNDING_REQUIRED",
                current_value=f"₹{available_budget:,.0f}",
                required_value=f"₹{annual_total_cost:,.0f}",
                gap_description=f"Shortfall of ₹{deficit:,.0f} for destination {university.country}.",
                is_achievable=True,
                recommended_action="Apply through Loan Vidya for education loan or secure additional sponsor support.",
                estimated_time_weeks=4,
                expected_outcome=f"Cover ₹{deficit:,.0f} funding gap.",
            ))
            score = 40.0
            passed = False

        return passed, score, "; ".join(notes), gaps, improvements

    @staticmethod
    def _evaluate_preferences(
        preferences: Optional[StudentPreferences],
        course: Course,
        university: University
    ) -> Tuple[bool, str]:
        if not preferences:
            return True, "No country or course constraints specified."

        notes = []
        if preferences.preferred_countries and "AUTO" not in preferences.preferred_countries and "ALL" not in preferences.preferred_countries:
            if university.country in preferences.preferred_countries:
                notes.append(f"Matches preferred country: {university.country}")
            else:
                notes.append(f"Alternative destination: {university.country}")

        if preferences.target_intake_season:
            if preferences.target_intake_season in (course.intake_availability or []):
                notes.append(f"Offers preferred intake: {preferences.target_intake_season}")

        return True, "; ".join(notes)

    @staticmethod
    def evaluate_country_suitability(student: Student) -> List[Dict[str, Any]]:
        """
        Autonomously evaluates core global study destinations against student's academics,
        study track (10th / PU 12th / UG / MBA), backlogs, test scores, and budget.
        """
        acad: Optional[StudentAcademics] = student.academics
        exams: List[StudentExamination] = student.examinations or []
        fin: Optional[StudentFinancials] = student.financials
        track = EligibilityEngine._detect_student_track(student)

        ug_pct, score_lbl = EligibilityEngine._effective_score_for_track(acad, track)
        if ug_pct <= 0.0:
            ug_pct = 65.0
        backlogs = acad.total_backlogs_history if acad and acad.total_backlogs_history is not None else 0
        active_backlogs = acad.active_backlogs if acad and acad.active_backlogs is not None else 0

        eng_exams = [
            (EligibilityEngine._canonical_exam_type(e.exam_type), e)
            for e in exams
            if EligibilityEngine._canonical_exam_type(e.exam_type) in {"IELTS", "TOEFL", "PTE", "DUOLINGO"}
            and (e.status or "").upper() != "NOT_ATTEMPTED"
            and e.overall_score is not None
        ]
        ielts_score = max(
            (EligibilityEngine._english_to_ielts_equiv(et, e.overall_score) for et, e in eng_exams),
            default=6.0,
        )
        ielts_direct = next((e for et, e in eng_exams if et == "IELTS"), None)
        ielts_writing = (ielts_direct.score_sub_writing if ielts_direct and ielts_direct.score_sub_writing else ielts_score)
        has_gre = any(EligibilityEngine._canonical_exam_type(e.exam_type) == "GRE" and (e.status or "").upper() != "NOT_ATTEMPTED" for e in exams)
        gre_quant = max((e.score_sub_quant or 0 for e in exams if EligibilityEngine._canonical_exam_type(e.exam_type) == "GRE"), default=0)

        budget = fin.total_family_budget_inr if fin and fin.total_family_budget_inr else 2000000.0
        loan_eligible = fin.loan_required if fin else True
        has_collateral = fin.has_property_collateral if fin else False

        from app.services.dynamic_rules import compute_loan_cap_inr
        effective_capacity = budget + compute_loan_cap_inr(has_collateral, loan_eligible)

        is_ug_or_school = track in {"CLASS_10", "PU_12"}
        destinations = [
            {
                "country": "United Kingdom",
                "code": "uk",
                "flag": "UK",
                "duration_desc": "36 Months (3-Yr Bachelor's / Foundation)" if is_ug_or_school else "12 Months (1-Year Master's / MBA)",
                "est_total_inr": 3200000.0 if is_ug_or_school else 4000000.0,
                "living_mandate": "£14,130 London (£1,570/mo) / £10,827 Outside (£1,203/mo) — eff. Nov 30, 2026",
                "psw_visa": "18-Month Graduate Route (from Jan 1, 2027; PhD 3 Yrs)",
                "intakes": ["Fall (Sep/Oct)", "Spring (Jan/Feb)"],
            },
            {
                "country": "Germany",
                "code": "de",
                "flag": "DE",
                "duration_desc": "36–48 Months (Studienkolleg + Bachelor's)" if is_ug_or_school else "18–24 Months (Public Master's)",
                "est_total_inr": 1100000.0,
                "living_mandate": "€11,904/year Sperrkonto Blocked Account",
                "psw_visa": "18-Month Jobseeker Residence (§20 AufenthG)",
                "intakes": ["Winter (Oct)", "Summer (Apr)"],
            },
            {
                "country": "Ireland",
                "code": "ie",
                "flag": "IE",
                "duration_desc": "36–48 Months (Honours Bachelor's)" if is_ug_or_school else "12–16 Months (Postgraduate Taught)",
                "est_total_inr": 2600000.0 if is_ug_or_school else 2800000.0,
                "living_mandate": "€10,000/yr (>8 mo) + >=€6,000 upfront tuition (6-mo bank history)",
                "psw_visa": "Stamp 1G up to 24 Mo (12+12, Level 9+)",
                "intakes": ["Autumn (Sep)", "Spring (Jan)"],
            },
            {
                "country": "United States",
                "code": "us",
                "flag": "US",
                "duration_desc": "48 Months (4-Year Bachelor's)" if is_ug_or_school else "24 Months (2-Year MS / MBA)",
                "est_total_inr": 4800000.0 if is_ug_or_school else 5500000.0,
                "living_mandate": "$17,000–$22,000/academic year (I-20 Form)",
                "psw_visa": "3-Year STEM OPT Extension (F-1 Visa)",
                "intakes": ["Fall (Aug/Sep)", "Spring (Jan)"],
            },
            {
                "country": "Canada",
                "code": "ca",
                "flag": "CA",
                "duration_desc": "24–48 Months (Diploma / Bachelor's)" if is_ug_or_school else "16–24 Months (Master's / PG Diploma)",
                "est_total_inr": 3200000.0 if is_ug_or_school else 3600000.0,
                "living_mandate": "CAD 23,448/yr (excl. tuition & transport, eff. Sep 1, 2026); Public DLI PG PAL-exempt",
                "psw_visa": "Up to 3-Year Post-Graduation Work Permit (PGWP)",
                "intakes": ["Fall (Sep)", "Winter (Jan)"],
            },
            {
                "country": "Australia",
                "code": "au",
                "flag": "AU",
                "duration_desc": "36 Months (Diploma + Bachelor's)" if is_ug_or_school else "24 Months (CRICOS Master's / MBA)",
                "est_total_inr": 3800000.0 if is_ug_or_school else 4400000.0,
                "living_mandate": "AUD 29,710/yr + AUD 2,000 travel (India); Subclass 500 fee AUD 2,500 (Jul 2026)",
                "psw_visa": "2 to 4-Year Temporary Graduate Visa (Subclass 485)",
                "intakes": ["Semester 1 (Feb)", "Semester 2 (Jul)"],
            },
        ]

        p_status = (getattr(student, "passport_status", None) or "").upper()
        p_val = (getattr(student, "passport_validity", None) or "").upper()

        scored_destinations = []
        for d in destinations:
            c = d["country"]
            acad_score = 70.0
            fin_score = 70.0
            visa_score = 86.0
            rationale_points = []
            alerts = []

            if p_status == "NOT_AVAILABLE":
                visa_score -= 18.0
                alerts.append("Passport not yet held: apply via PSK immediately (3–6 weeks) before offer/visa processing.")
            elif p_status == "EXPIRED_RENEWING" or p_val == "UNDER_6M":
                visa_score -= 15.0
                alerts.append("Passport under 6 months / renewing: complete PSK Tatkaal re-issue before visa filing.")
            elif p_val == "VALID_6_12M":
                if c == "Ireland":
                    visa_score -= 22.0
                    alerts.append("Ireland Study Visa strictly mandates >= 12 months passport validity after arrival.")
                elif c in {"Canada", "United States", "Australia"}:
                    visa_score -= 10.0
                    alerts.append(f"{c} study permit/visa duration requires renewing passport early to cover full stay.")
            elif p_val == "VALID_1_2Y" and is_ug_or_school and c in {"Canada", "United States", "Australia"}:
                visa_score -= 6.0
                alerts.append(f"For a 3–4 yr UG program in {c}, renew 1–2 yr passport early so permit covers full course.")

            if c == "Germany":
                if track == "CLASS_10":
                    acad_score = 45.0
                    alerts.append("Direct German university entry requires 12th/PU + Studienkolleg or 1st year Indian degree.")
                elif active_backlogs > 0:
                    acad_score = 15.0
                    alerts.append(f"German public universities enforce zero active backlogs ({active_backlogs} active).")
                elif backlogs > 2:
                    acad_score = 25.0
                    alerts.append(f"{backlogs} cleared backlogs exceed German public university limit (<= 1–2); focus on private EU campuses or UK/US.")
                elif ug_pct >= 72.0:
                    acad_score = 96.0
                    rationale_points.append(f"Strong {score_lbl} ({ug_pct:.1f}%) and clean backlog history qualify for low-tuition German public programs.")
                else:
                    acad_score = 65.0
                    alerts.append(f"{score_lbl} ({ug_pct:.1f}%) is borderline for competitive German public cutoffs (>= 70%).")

            elif c == "United Kingdom":
                if active_backlogs > 3:
                    acad_score = 45.0
                    alerts.append(f"{active_backlogs} active backlogs must be cleared before CAS issuance.")
                elif backlogs <= 15 and ug_pct >= 58.0:
                    acad_score = 95.0
                    msg = f"High alignment with UK entry rules ({ug_pct:.1f}% {score_lbl})"
                    if track == "CLASS_10":
                        msg = "UK International Foundation Year + Year-Zero pathways openly admit 10th/IGCSE profiles."
                    elif backlogs >= 5:
                        msg += f"; UK institutions accept {backlogs} cleared backlogs with Consolidated Marks Card + Attempt Certificate"
                    rationale_points.append(msg + ".")
                else:
                    acad_score = 72.0
                    rationale_points.append("Qualifies via UK International Foundation / Pre-Master's pathway.")

            elif c == "Ireland":
                if backlogs > 4:
                    acad_score = 48.0
                    alerts.append(f"{backlogs} cleared backlogs limit Top Irish universities (TCD/UCD cap <= 4); look at TU / private colleges.")
                elif ug_pct >= 62.0:
                    acad_score = 92.0
                    rationale_points.append(f"{score_lbl} ({ug_pct:.1f}%) aligns well with Irish Bachelor's/Master's entry standards.")
                else:
                    acad_score = 68.0

            elif c == "United States":
                if track in {"CLASS_10", "PU_12"}:
                    acad_score = 86.0 if ug_pct >= 65.0 else 68.0
                    rationale_points.append("US 4-year Bachelor's / Community College 2+2 pathways accommodate diverse 10th/12th profiles.")
                elif not has_gre and track == "POSTGRADUATE" and "science" in (acad.stream_specialisation or "").lower():
                    acad_score = 72.0
                    rationale_points.append("Scores qualify for many GRE-optional US MS/MBA universities.")
                elif gre_quant and gre_quant >= 160:
                    acad_score = 92.0
                    rationale_points.append(f"Competitive GRE Quant ({gre_quant}) unlocks strong US research programs.")
                elif ug_pct >= 65.0:
                    acad_score = 84.0
                    rationale_points.append("Meets standard US university direct entry benchmarks (per-program GRE policy applied, no global Q160 cutoff).")
                else:
                    acad_score = 60.0

            elif c == "Canada":
                if ielts_writing < 6.0:
                    acad_score = 52.0
                    alerts.append(f"IELTS writing subscore ({ielts_writing}) is below standard 6.0 band; retake IELTS or pick non-SDS route.")
                elif ug_pct >= 62.0:
                    acad_score = 88.0
                    rationale_points.append(f"{score_lbl} ({ug_pct:.1f}%) satisfies Canadian diploma, degree, and PG diploma requirements.")
                else:
                    acad_score = 64.0

            elif c == "Australia":
                if backlogs > 4 and ug_pct < 65.0:
                    acad_score = 55.0
                    alerts.append("Australian Group of Eight universities restrict > 2–4 backlogs; consider regional/modern campuses.")
                elif ug_pct >= 62.0:
                    acad_score = 90.0
                    rationale_points.append("Profile fits Australian Higher Education / Foundation + Degree standards.")
                else:
                    acad_score = 66.0

            cost = d["est_total_inr"]
            if budget >= cost:
                fin_score = 100.0
                rationale_points.append(f"Family budget (₹{budget/100000:.1f}L) fully covers Year-1 estimated cost (₹{cost/100000:.1f}L).")
            elif effective_capacity >= cost:
                ratio = budget / cost
                fin_score = round(65.0 + (ratio * 32.0), 1)
                rationale_points.append(f"Feasible using ₹{budget/100000:.1f}L budget + Loan Vidya sanction support.")
            else:
                deficit = cost - effective_capacity
                fin_score = max(18.0, round(52.0 - (deficit / 1000000.0) * 10, 1))
                alerts.append(f"Cost (₹{cost/100000:.1f}L) exceeds budget + loan ceiling by ₹{deficit/100000:.1f}L.")

            composite_score = round((acad_score * 0.45) + (fin_score * 0.35) + (visa_score * 0.20))
            composite_score = min(98, max(20, composite_score))

            if composite_score >= 88:
                tier = "TOP_RECOMMENDED"
                headline = f"Prime Destination — Highest Alignment ({composite_score}%)"
            elif composite_score >= 75:
                tier = "STRONG_MATCH"
                headline = f"Strong Alternative — Highly Feasible ({composite_score}%)"
            elif composite_score >= 55:
                tier = "VIABLE_WITH_CONDITIONS"
                headline = f"Viable with Financing / Pathway ({composite_score}%)"
            else:
                tier = "HIGH_RISK_DEFICIT"
                headline = f"High Risk / Severe Barrier ({composite_score}%)"

            scored_destinations.append({
                "country": c,
                "code": d["code"],
                "flag": d["flag"],
                "fit_score": composite_score,
                "tier": tier,
                "headline": headline,
                "duration_desc": d["duration_desc"],
                "est_total_inr": cost,
                "est_total_formatted": f"₹{cost/100000:.1f} Lakhs",
                "living_mandate": d["living_mandate"],
                "psw_visa": d["psw_visa"],
                "rationale": " ".join(rationale_points) if rationale_points else "Baseline academic eligibility met.",
                "alerts": alerts,
            })

        scored_destinations.sort(key=lambda x: x["fit_score"], reverse=True)
        return scored_destinations
