import csv
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.university import Course, CourseStaging, QuarantineLog, University
from app.services.currency_service import CurrencyService

VALID_CURRENCIES = {"GBP", "AUD", "USD", "CAD", "EUR", "AED", "NZD", "INR", "SGD", "CHF"}
VALID_LEVELS = {"DIPLOMA", "UG", "PG", "PHD"}

COUNTRY_NORMALIZE = {
    "united states of america": "United States",
    "usa": "United States",
    "us": "United States",
    "uk": "United Kingdom",
    "united kingdom": "United Kingdom",
    "ireland": "Ireland",
    "germany": "Germany",
    "canada": "Canada",
    "australia": "Australia",
    "united arab emirates": "United Arab Emirates",
    "uae": "United Arab Emirates",
    "new zealand": "New Zealand",
    "france": "France",
    "netherlands": "Netherlands",
    "singapore": "Singapore",
}


def _to_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in {"null", "none", "na", "n/a", "-"}:
        return None
    cleaned = re.sub(r"[^\d.\-]", "", s)
    if not cleaned or cleaned in {"-", "."}:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _to_int(val: Any) -> Optional[int]:
    f = _to_float(val)
    return int(round(f)) if f is not None else None


def _to_bool(val: Any) -> bool:
    return str(val or "").strip().lower() in {"true", "1", "yes", "y"}


def _normalize_country(raw: str) -> str:
    s = (raw or "").strip()
    return COUNTRY_NORMALIZE.get(s.lower(), s or "Global")


def _compute_row_hash(payload: Dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class PortalProgramRow(BaseModel):
    program_id: str
    source_file: str
    university_name: str
    country: str
    city: str = "Main Campus"
    qs_ranking: Optional[int] = None
    official_website: str = "https://www.learnoverseas.com"
    course_name: str
    degree_level: str
    specialisation: Optional[str] = None
    duration_months: int = 12
    tuition_fee_currency: str = "GBP"
    annual_tuition_fee: float = 0.0
    annual_tuition_fee_inr: float = 0.0
    initial_deposit_required: float = 0.0
    tuition_tbd: bool = False
    min_10th_pct: Optional[float] = None
    min_12th_pct: Optional[float] = None
    min_ug_percentage: float = 60.0
    min_pg_pct: Optional[float] = None
    min_ielts_overall: Optional[float] = None
    min_ielts_subscore: Optional[float] = None
    min_toefl_overall: Optional[float] = None
    min_pte_overall: Optional[float] = None
    min_duolingo_overall: Optional[int] = None
    accepts_det: bool = False
    is_moi_waiver: bool = False
    gre_required: bool = False
    gmat_required: bool = False
    max_backlogs_allowed: int = 10
    max_academic_gap_years: float = 5.0
    work_experience_min_months: int = 0
    accepts_any_background: bool = False
    is_pathway_program: bool = False
    application_deadline_fall: Optional[str] = None
    application_deadline_spring: Optional[str] = None
    intake_availability: List[str] = Field(default_factory=lambda: ["FALL"])
    intake_status: str = "OPEN"
    application_fee_amount: float = 0.0
    application_fee_currency: Optional[str] = None
    app_fee_waiver_available: bool = False
    source_url: str = "https://www.learnoverseas.com"

    @model_validator(mode="after")
    def validate_criteria(self) -> "PortalProgramRow":
        if not self.program_id.strip():
            raise ValueError("ERR_MISSING_ID: program_id is empty")
        if not self.university_name.strip() or not self.course_name.strip():
            raise ValueError("ERR_MISSING_ID: university_name or course_name is missing")
        if self.degree_level not in VALID_LEVELS:
            raise ValueError(f"ERR_INVALID_LEVEL: unsupported degree_level '{self.degree_level}'")

        for lbl, val in [
            ("min_10th_pct", self.min_10th_pct),
            ("min_12th_pct", self.min_12th_pct),
            ("min_ug_percentage", self.min_ug_percentage),
            ("min_pg_pct", self.min_pg_pct),
        ]:
            if val is not None and not (35.0 <= val <= 100.0):
                raise ValueError(f"ERR_SCORE_OUT_OF_RANGE: {lbl}={val} outside 35.0-100.0")

        if self.max_backlogs_allowed < -1 or self.max_backlogs_allowed > 30:
            raise ValueError(f"ERR_INVALID_BACKLOG: max_backlogs_allowed={self.max_backlogs_allowed}")

        if self.min_ielts_overall is not None and self.min_ielts_overall > 0:
            if not (4.5 <= self.min_ielts_overall <= 9.0):
                raise ValueError(f"ERR_INVALID_ENGLISH_SCORE: IELTS {self.min_ielts_overall} outside 4.5-9.0")
        if self.min_pte_overall is not None and self.min_pte_overall > 0:
            if not (36.0 <= self.min_pte_overall <= 90.0):
                raise ValueError(f"ERR_INVALID_ENGLISH_SCORE: PTE {self.min_pte_overall} outside 36-90")
        if self.min_duolingo_overall is not None and self.min_duolingo_overall > 0:
            if not (85 <= self.min_duolingo_overall <= 160):
                raise ValueError(f"ERR_INVALID_ENGLISH_SCORE: Duolingo {self.min_duolingo_overall} outside 85-160")
        if self.min_toefl_overall is not None and self.min_toefl_overall > 0:
            if not (1.0 <= self.min_toefl_overall <= 120.0):
                raise ValueError(f"ERR_INVALID_ENGLISH_SCORE: TOEFL {self.min_toefl_overall} outside 1-120")

        if self.tuition_fee_currency not in VALID_CURRENCIES:
            self.tuition_fee_currency = "USD"
        if self.annual_tuition_fee <= 0:
            self.tuition_tbd = True
            self.annual_tuition_fee = 0.0
            self.annual_tuition_fee_inr = 0.0
        else:
            from app.services.fee_validator import normalize_and_validate_fee
            chk = normalize_and_validate_fee(
                raw_fee_native=self.annual_tuition_fee,
                billing_unit="per_year",
                duration_years=max(0.5, (self.duration_months or 12) / 12.0),
                currency=self.tuition_fee_currency,
                course_name=self.course_name,
            )
            if chk["status"] == "quarantined":
                raise ValueError(f"ERR_FEE_SANITY_CAP: {chk['reason']}")
        return self


class PortalIngestionService:
    """
    Two-stage CSV Ingestion & Quarantine Engine for portal-data-2026-12-11 (KC, SIUK, FlowAI).
    1. Validates every row with Pydantic PortalProgramRow; invalid rows go to quarantine_logs.
    2. Stages valid rows in courses_staging, computes row_hash, and atomically upserts changed rows.
    """

    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
    DEFAULT_PORTAL_DIR = os.path.join(BASE_DIR, "portal-data-2026-12-11")
    _last_signature: Optional[str] = None

    @staticmethod
    def _extract_kc_pct(row: Dict[str, str], prefix: str) -> Optional[float]:
        p100 = _to_float(row.get(f"{prefix}OutOf100"))
        if p100 is not None and p100 > 0:
            return round(p100, 2)
        c10 = _to_float(row.get(f"{prefix}OutOf10"))
        if c10 is not None and 3.5 <= c10 <= 10.0:
            return round(min(100.0, c10 * 9.5), 2)
        c7 = _to_float(row.get(f"{prefix}OutOf7"))
        if c7 is not None and 2.0 <= c7 <= 7.0:
            return round(min(100.0, (c7 / 7.0) * 100.0), 2)
        c4 = _to_float(row.get(f"{prefix}OutOf4"))
        if c4 is not None and 1.5 <= c4 <= 4.0:
            return round(min(100.0, (c4 / 4.0) * 100.0), 2)
        return None

    @staticmethod
    def _map_kc_level(raw_lvl: str, course_name: str) -> Tuple[str, bool]:
        s = (raw_lvl or "").strip().lower()
        c_low = (course_name or "").lower()
        if any(k in s for k in ["short-term", "summer", "english language", "esl", "semester study abroad"]):
            return "EXCLUDED", False
        is_pathway = "pathway" in s or "foundation" in c_low or "pre-master" in c_low
        if "phd" in s or "doctor" in c_low:
            return "PHD", False
        if "postgraduate" in s or "(pg)" in s or "pg diploma" in s:
            return "PG", is_pathway
        if "ug diploma" in s or "certificate" in s or "associate" in s:
            return "DIPLOMA", is_pathway
        if "undergraduate" in s or "(ug)" in s:
            return "UG", is_pathway
        return "EXCLUDED", False

    @classmethod
    def parse_kc_row(cls, row: Dict[str, str]) -> PortalProgramRow:
        if (row.get("hidden_reason") or "").strip():
            raise ValueError(f"ERR_HIDDEN_PROGRAM: {row.get('hidden_reason')}")

        c_name = (row.get("Name") or "").strip()
        u_name = (row.get("universityName") or "").strip()
        level, is_pathway = cls._map_kc_level(row.get("Studylvl", ""), c_name)
        if level == "EXCLUDED":
            raise ValueError(f"ERR_INVALID_LEVEL: excluded study level '{row.get('Studylvl')}'")

        twelfth_pct = cls._extract_kc_pct(row, "EntryRequirementTwelfth")
        ug_pct = cls._extract_kc_pct(row, "EntryRequirementUg")
        if level in {"UG", "DIPLOMA"} and twelfth_pct is None and ug_pct is not None:
            raise ValueError("ERR_TIER_MISMATCH: UG/Diploma row missing 12th requirement")

        min_ug = ug_pct if level in {"PG", "PHD"} and ug_pct is not None else (twelfth_pct if twelfth_pct is not None else 60.0)
        currency = (row.get("TuitionFeeCurrency") or row.get("CurrencyCode") or "USD").strip().upper()
        fee = _to_float(row.get("Amount")) or 0.0
        fee_inr = CurrencyService.convert(fee, currency, "INR") if fee > 0 else 0.0

        backlog_raw = row.get("BacklogRange") or row.get("backlog")
        max_bl = _to_int(backlog_raw)
        if max_bl is None:
            max_bl = 0 if str(row.get("backlog", "")).strip().lower() == "false" else 10

        ielts = _to_float(row.get("IeltsOverall"))
        ielts_sub = _to_float(row.get("IeltsNoBandLessThan"))
        pte = _to_float(row.get("PteScore"))
        toefl = _to_float(row.get("ToeflScore"))
        det = _to_int(row.get("DETScore"))
        if ielts == 0:
            ielts = None
        if pte == 0:
            pte = None
        if toefl == 0:
            toefl = None
        if det == 0:
            det = None

        qs_rank = _to_int(row.get("QSRanking"))
        if qs_rank is not None and qs_rank <= 0:
            qs_rank = None

        dur_raw = _to_int(row.get("Duration"))
        dur_months = dur_raw if (dur_raw and 3 <= dur_raw <= 72) else (36 if level == "UG" else 12)

        intakes_closed = _to_bool(row.get("IntakesClosed"))
        intake_status = "CLOSED" if intakes_closed else "OPEN"
        raw_intakes = (row.get("Intakes") or "FALL").upper()
        intakes_list = [x.strip() for x in raw_intakes.split(",") if x.strip()] or ["FALL"]

        prog_id = f"KC:{row.get('Id') or hashlib.md5(f'{u_name}|{c_name}|{level}'.encode()).hexdigest()[:16]}"
        return PortalProgramRow(
            program_id=prog_id,
            source_file="KC/programs.csv",
            university_name=u_name,
            country=_normalize_country(row.get("universityCountry") or row.get("country_name") or ""),
            city=(row.get("universityCity") or row.get("Campus") or "Main Campus").strip()[:100],
            qs_ranking=qs_rank,
            course_name=c_name[:255],
            degree_level=level,
            specialisation=(row.get("Concentration") or "").strip()[:200] or None,
            duration_months=dur_months,
            tuition_fee_currency=currency,
            annual_tuition_fee=fee,
            annual_tuition_fee_inr=fee_inr,
            initial_deposit_required=_to_float(row.get("DepositSortAmount")) or 0.0,
            tuition_tbd=(fee <= 0),
            min_12th_pct=twelfth_pct,
            min_ug_percentage=min_ug,
            min_pg_pct=ug_pct if level == "PHD" else None,
            min_ielts_overall=ielts,
            min_ielts_subscore=ielts_sub,
            min_toefl_overall=toefl,
            min_pte_overall=pte,
            min_duolingo_overall=det,
            accepts_det=_to_bool(row.get("DETRequired")) or (det is not None),
            is_moi_waiver=_to_bool(row.get("IsMOIWaiver")),
            gre_required=_to_bool(row.get("GreRequired")),
            gmat_required=_to_bool(row.get("GmatRequired")),
            max_backlogs_allowed=max_bl,
            work_experience_min_months=(_to_int(row.get("WorkExp")) or 0) * 12 if (_to_int(row.get("WorkExp")) or 0) <= 10 else (_to_int(row.get("WorkExp")) or 0),
            is_pathway_program=is_pathway,
            application_deadline_fall=(row.get("ApplicationDeadline") or "").strip()[:50] or None,
            intake_availability=intakes_list,
            intake_status=intake_status,
            application_fee_amount=_to_float(row.get("ApplicationFeeAmt")) or 0.0,
            application_fee_currency=(row.get("ApplicationFeeCurrency") or currency).strip()[:10],
            app_fee_waiver_available=_to_bool(row.get("AppFeeWaiverAvailable")),
        )

    @classmethod
    def parse_siuk_row(cls, row: Dict[str, str]) -> PortalProgramRow:
        if (row.get("hidden_reason") or "").strip():
            raise ValueError(f"ERR_HIDDEN_PROGRAM: {row.get('hidden_reason')}")
        c_name = (row.get("name") or "").strip()
        u_name = (row.get("universityName") or row.get("university_name") or "").strip()
        ct_raw = (row.get("courseType") or "").strip().lower()
        if "postgraduate" in ct_raw or "master" in ct_raw:
            level = "PG"
        elif "undergraduate" in ct_raw or "bachelor" in ct_raw:
            level = "UG"
        elif "phd" in ct_raw or "doctor" in ct_raw or "research" in ct_raw:
            level = "PHD"
        elif "diploma" in ct_raw or "foundation" in ct_raw:
            level = "DIPLOMA"
        else:
            raise ValueError(f"ERR_INVALID_LEVEL: SIUK courseType '{row.get('courseType')}'")

        country = _normalize_country(row.get("country_name") or row.get("country") or "United Kingdom")
        sym = (row.get("currencySymbol") or "").strip()
        currency = "EUR" if (country == "Ireland" or "€" in sym) else "GBP"
        fee = _to_float(row.get("tuition")) or 0.0
        fee_inr = CurrencyService.convert(fee, currency, "INR") if fee > 0 else 0.0

        ielts = _to_float(row.get("ieltsOverall"))
        ielts_sub = _to_float(row.get("ieltsMinimum"))
        if ielts == 0:
            ielts = None
        if ielts_sub == 0:
            ielts_sub = None
        qs_rank = None  # SIUK 'ranking' is UK domestic rank, not QS World Ranking; preserve true QS ranks from KC
        avail = (row.get("courseAvailability") or "Open").strip().lower()
        intake_status = "CLOSED" if avail == "closed" else "OPEN"

        prog_id = f"SIUK:{row.get('id') or hashlib.md5(f'{u_name}|{c_name}|{level}'.encode()).hexdigest()[:16]}"
        return PortalProgramRow(
            program_id=prog_id,
            source_file="SIUK/programs.csv",
            university_name=u_name,
            country=country,
            city=(row.get("location") or "United Kingdom").strip()[:100],
            qs_ranking=qs_rank,
            official_website=(row.get("university_website") or row.get("universityURL") or "https://www.learnoverseas.com").strip()[:500],
            course_name=c_name[:255],
            degree_level=level,
            tuition_fee_currency=currency,
            annual_tuition_fee=fee,
            annual_tuition_fee_inr=fee_inr,
            tuition_tbd=(fee <= 0),
            min_ug_percentage=60.0,
            min_ielts_overall=ielts,
            min_ielts_subscore=ielts_sub,
            intake_status=intake_status,
            application_fee_amount=_to_float(row.get("application_fees")) or 0.0,
            application_fee_currency=currency,
            source_url=(row.get("link") or row.get("university_website") or "https://www.learnoverseas.com").strip()[:500],
        )

    @classmethod
    def parse_flowai_row(cls, row: Dict[str, str], uni_lookup: Dict[str, Dict[str, Any]]) -> PortalProgramRow:
        if (row.get("hidden_reason") or "").strip():
            raise ValueError(f"ERR_HIDDEN_PROGRAM: {row.get('hidden_reason')}")
        c_name = (row.get("name") or "").strip()
        try:
            school = json.loads(row.get("school") or "{}")
        except Exception:
            school = {}
        u_name = (school.get("name") or "").strip()
        c_low = c_name.lower()
        if any(k in c_low for k in ["phd", "doctor of", "dphil", "doctorate"]):
            level = "PHD"
        elif any(k in c_low for k in ["master", "msc", "mba", "meng", "ma ", "m.sc", "llm", "mph", "postgraduate"]):
            level = "PG"
        elif any(k in c_low for k in ["diploma", "certificate", "associate"]):
            level = "DIPLOMA"
        else:
            level = "UG"

        try:
            tf = json.loads(row.get("tuition_fee") or "{}")
        except Exception:
            tf = {}
        currency = (tf.get("currency") or "USD").strip().upper()
        fee = _to_float(tf.get("maximum_cost") or tf.get("minimum_cost")) or 0.0
        fee_inr = CurrencyService.convert(fee, currency, "INR") if fee > 0 else 0.0

        specs = []
        try:
            specs = [s.get("name") for s in json.loads(row.get("specializations") or "[]") if s.get("name")]
        except Exception:
            pass
        uni_meta = uni_lookup.get(u_name.lower(), {})
        prog_id = f"FLOWAI:{row.get('id') or hashlib.md5(f'{u_name}|{c_name}|{level}'.encode()).hexdigest()[:16]}"
        return PortalProgramRow(
            program_id=prog_id,
            source_file="FlowAI/programs.csv",
            university_name=u_name,
            country=_normalize_country(row.get("country_name") or school.get("country") or ""),
            city=(uni_meta.get("state") or "Main Campus").strip()[:100],
            official_website=(uni_meta.get("website") or "https://www.learnoverseas.com").strip()[:500],
            course_name=c_name[:255],
            degree_level=level,
            specialisation=", ".join(specs[:3])[:200] if specs else None,
            duration_months=_to_int(row.get("course_duration_min")) or (36 if level == "UG" else 12),
            tuition_fee_currency=currency,
            annual_tuition_fee=fee,
            annual_tuition_fee_inr=fee_inr,
            tuition_tbd=(fee <= 0),
            min_ug_percentage=60.0,
            app_fee_waiver_available=bool(uni_meta.get("offer_fee_waiver")),
        )

    @classmethod
    def compute_folder_signature(cls, folder_path: str) -> str:
        parts = []
        for root, _, files in os.walk(folder_path):
            for fn in sorted(files):
                if fn.endswith(".csv"):
                    fp = os.path.join(root, fn)
                    st = os.stat(fp)
                    parts.append(f"{fn}:{st.st_mtime_ns}:{st.st_size}")
        return hashlib.sha256("|".join(parts).encode()).hexdigest()

    @classmethod
    async def ingest_portal_folder(
        cls,
        db: AsyncSession,
        folder_path: Optional[str] = None,
        batch_size: int = 500,
        max_rows_per_source: Optional[int] = None,
    ) -> Dict[str, Any]:
        target_dir = folder_path or cls.DEFAULT_PORTAL_DIR
        if not os.path.exists(target_dir):
            return {"status": "SKIPPED", "reason": f"Folder not found: {target_dir}"}

        uni_lookup: Dict[str, Dict[str, Any]] = {}
        flow_uni_path = os.path.join(target_dir, "FlowAI", "universities.csv")
        if os.path.exists(flow_uni_path):
            with open(flow_uni_path, "r", encoding="utf-8-sig", errors="replace") as f:
                for row in csv.DictReader(f):
                    nm = (row.get("name") or "").strip().lower()
                    if nm:
                        uni_lookup[nm] = {
                            "state": row.get("state"),
                            "website": row.get("website"),
                            "offer_fee_waiver": _to_bool(row.get("offer_fee_waiver")),
                        }

        sources: List[Tuple[str, str]] = [
            ("KC", os.path.join(target_dir, "KC", "programs.csv")),
            ("SIUK", os.path.join(target_dir, "SIUK (partial - UK + Ireland only)", "programs.csv")),
            ("FLOWAI", os.path.join(target_dir, "FlowAI", "programs.csv")),
        ]

        await db.execute(delete(CourseStaging))
        await db.commit()

        stats = {"staged": 0, "quarantined": 0, "inserted": 0, "updated": 0, "unchanged": 0}
        quarantine_buf: List[QuarantineLog] = []
        staging_buf: List[CourseStaging] = []

        for src_type, csv_path in sources:
            if not os.path.exists(csv_path):
                continue
            with open(csv_path, "r", encoding="utf-8-sig", errors="replace") as f:
                reader = csv.DictReader(f)
                for row_num, raw_row in enumerate(reader, start=2):
                    if max_rows_per_source and row_num - 1 > max_rows_per_source:
                        break
                    try:
                        if src_type == "KC":
                            parsed = cls.parse_kc_row(raw_row)
                        elif src_type == "SIUK":
                            parsed = cls.parse_siuk_row(raw_row)
                        else:
                            parsed = cls.parse_flowai_row(raw_row, uni_lookup)

                        row_dict = parsed.model_dump()
                        r_hash = _compute_row_hash(row_dict)
                        staging_buf.append(CourseStaging(row_hash=r_hash, **row_dict))
                        stats["staged"] += 1
                    except Exception as exc:
                        err_msg = str(exc)
                        err_code = err_msg.split(":", 1)[0].strip() if ":" in err_msg else "ERR_VALIDATION"
                        quarantine_buf.append(
                            QuarantineLog(
                                source_file=os.path.relpath(csv_path, target_dir),
                                row_number=row_num,
                                program_id=str(raw_row.get("Id") or raw_row.get("id") or "")[:120] or None,
                                error_code=err_code[:60],
                                error_reason=err_msg[:500],
                                raw_payload={"name": raw_row.get("Name") or raw_row.get("name"), "uni": raw_row.get("universityName")},
                            )
                        )
                        stats["quarantined"] += 1

                    if len(staging_buf) >= batch_size:
                        db.add_all(staging_buf)
                        await db.commit()
                        staging_buf.clear()
                    if len(quarantine_buf) >= batch_size:
                        db.add_all(quarantine_buf)
                        await db.commit()
                        quarantine_buf.clear()

        if staging_buf:
            db.add_all(staging_buf)
        if quarantine_buf:
            db.add_all(quarantine_buf)
        await db.commit()

        # Atomic Delta Upsert from courses_staging -> universities + courses
        existing_unis = {
            u.name.lower(): u for u in (await db.execute(select(University))).scalars().all()
        }
        existing_courses = {
            c.program_id: c for c in (await db.execute(select(Course).where(Course.program_id.isnot(None)))).scalars().all()
        }

        staged_rows = (await db.execute(select(CourseStaging))).scalars().all()
        now = datetime.now(timezone.utc)

        for idx, st in enumerate(staged_rows, start=1):
            u_key = st.university_name.lower()
            uni = existing_unis.get(u_key)
            if not uni:
                uni = University(
                    name=st.university_name,
                    country=st.country,
                    city=st.city,
                    qs_ranking=st.qs_ranking,
                    official_website=st.official_website,
                    public_or_private="PUBLIC",
                    accreditations=[],
                    campus_setting="URBAN",
                )
                db.add(uni)
                await db.flush()
                existing_unis[u_key] = uni

            existing_c = existing_courses.get(st.program_id)
            if existing_c and existing_c.row_hash == st.row_hash:
                stats["unchanged"] += 1
                continue

            if existing_c:
                for field in [
                    "course_name", "degree_level", "specialisation", "duration_months",
                    "tuition_fee_currency", "annual_tuition_fee", "annual_tuition_fee_inr",
                    "initial_deposit_required", "tuition_tbd", "min_10th_pct", "min_12th_pct",
                    "min_ug_percentage", "min_pg_pct", "min_ielts_overall", "min_ielts_subscore",
                    "min_toefl_overall", "min_pte_overall", "min_duolingo_overall", "accepts_det",
                    "is_moi_waiver", "gre_required", "gmat_required", "max_backlogs_allowed",
                    "max_academic_gap_years", "work_experience_min_months", "accepts_any_background",
                    "is_pathway_program", "application_deadline_fall", "application_deadline_spring",
                    "intake_availability", "intake_status", "application_fee_amount",
                    "application_fee_currency", "app_fee_waiver_available", "source_url", "row_hash",
                ]:
                    setattr(existing_c, field, getattr(st, field))
                existing_c.needs_ai_remediation = True
                existing_c.updated_at = now
                stats["updated"] += 1
            else:
                new_c = Course(
                    university_id=uni.id,
                    program_id=st.program_id,
                    course_name=st.course_name,
                    degree_level=st.degree_level,
                    specialisation=st.specialisation,
                    duration_months=st.duration_months,
                    tuition_fee_currency=st.tuition_fee_currency,
                    annual_tuition_fee=st.annual_tuition_fee,
                    annual_tuition_fee_inr=st.annual_tuition_fee_inr,
                    initial_deposit_required=st.initial_deposit_required,
                    tuition_tbd=st.tuition_tbd,
                    min_10th_pct=st.min_10th_pct,
                    min_12th_pct=st.min_12th_pct,
                    min_ug_percentage=st.min_ug_percentage,
                    min_pg_pct=st.min_pg_pct,
                    min_ielts_overall=st.min_ielts_overall,
                    min_ielts_subscore=st.min_ielts_subscore,
                    min_toefl_overall=st.min_toefl_overall,
                    min_pte_overall=st.min_pte_overall,
                    min_duolingo_overall=st.min_duolingo_overall,
                    accepts_det=st.accepts_det,
                    is_moi_waiver=st.is_moi_waiver,
                    gre_required=st.gre_required,
                    gmat_required=st.gmat_required,
                    max_backlogs_allowed=st.max_backlogs_allowed,
                    max_academic_gap_years=st.max_academic_gap_years,
                    work_experience_min_months=st.work_experience_min_months,
                    accepts_any_background=st.accepts_any_background,
                    is_pathway_program=st.is_pathway_program,
                    application_deadline_fall=st.application_deadline_fall,
                    application_deadline_spring=st.application_deadline_spring,
                    intake_availability=st.intake_availability,
                    intake_status=st.intake_status,
                    application_fee_amount=st.application_fee_amount,
                    application_fee_currency=st.application_fee_currency,
                    app_fee_waiver_available=st.app_fee_waiver_available,
                    source_url=st.source_url,
                    row_hash=st.row_hash,
                    needs_ai_remediation=True,
                    last_verified_at=now,
                    updated_at=now,
                )
                db.add(new_c)
                existing_courses[st.program_id] = new_c
                stats["inserted"] += 1

            if idx % batch_size == 0:
                await db.commit()

        await db.commit()
        cls._last_signature = cls.compute_folder_signature(target_dir)
        return {"status": "SUCCESS", "folder": target_dir, **stats}
