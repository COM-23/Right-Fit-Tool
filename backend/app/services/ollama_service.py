from typing import Dict, Any, List, Optional, Tuple
import asyncio
import httpx
import time
import json
import os
import re
from datetime import datetime
from app.models.student import Student
from app.models.recommendation import Recommendation
from app.services.eligibility_engine import EligibilityEngine
from app.services.domain_taxonomy import DomainTaxonomy


DEFAULT_AI_MODEL = "qwen2.5:7b"
DEFAULT_MAC_ENDPOINT = "http://127.0.0.1:11434"


class OllamaService:
    CANDIDATE_ENDPOINTS: List[str] = [
        "http://127.0.0.1:11434",
        "http://localhost:11434",
        "http://192.168.0.66:11434",
        "http://100.108.167.89:11434",
    ]

    _cached_endpoint: Optional[str] = None
    _cached_model: Optional[str] = None
    _cached_mode: Optional[str] = None
    _cached_provider: Optional[str] = None
    _last_check_time: float = 0.0
    _interactive_active: int = 0

    @staticmethod
    def is_local_url(url: Optional[str]) -> bool:
        u = (url or "").strip().lower()
        return (not u) or ("127.0.0.1" in u) or ("localhost" in u)

    @classmethod
    def resolve_cloud_llm_config(cls) -> Optional[Dict[str, str]]:
        """
        Resolves an OpenAI-compatible cloud LLM provider from environment variables.
        Zero hardcoded keys; ignores legacy dummy 'lo_live_*' LLM_API_KEY values.
        """
        custom_base = (os.environ.get("LLM_API_BASE_URL") or "").strip().rstrip("/")
        custom_key = (os.environ.get("CLOUD_LLM_API_KEY") or "").strip()
        legacy_key = (os.environ.get("LLM_API_KEY") or "").strip()
        custom_model = (os.environ.get("CLOUD_LLM_MODEL") or "").strip()

        if custom_base:
            key = custom_key or (legacy_key if legacy_key and not legacy_key.startswith("lo_live_") else "")
            if key:
                return {
                    "provider": "openai_compat",
                    "base_url": custom_base,
                    "api_key": key,
                    "model": custom_model or (os.environ.get("LLM_MODEL") or "").strip() or "gpt-4o-mini",
                }

        providers = [
            ("groq", "GROQ_API_KEY", "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
            ("gemini", "GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai", "gemini-2.5-flash"),
            ("openrouter", "OPENROUTER_API_KEY", "https://openrouter.ai/api/v1", "qwen/qwen-2.5-7b-instruct"),
            ("openai", "OPENAI_API_KEY", "https://api.openai.com/v1", "gpt-4o-mini"),
        ]
        for name, env_var, base_url, default_model in providers:
            api_key = (os.environ.get(env_var) or "").strip()
            if api_key:
                return {
                    "provider": name,
                    "base_url": base_url,
                    "api_key": api_key,
                    "model": custom_model or default_model,
                }
        return None

    @staticmethod
    def is_heavy_model(model: Optional[str]) -> bool:
        m = (model or "").lower()
        return any(k in m for k in ("phi4", "14b", "27b", "32b", "70b", "mixtral"))

    @classmethod
    def adaptive_timeout(cls, model: Optional[str], base_timeout: float) -> float:
        if cls.is_heavy_model(model):
            return max(float(base_timeout), 120.0)
        return float(base_timeout)

    @classmethod
    async def wait_if_interactive_busy(cls, max_wait: float = 120.0) -> None:
        waited = 0.0
        while cls._interactive_active > 0 and waited < max_wait:
            await asyncio.sleep(1.0)
            waited += 1.0

    @classmethod
    def get_headers(cls, url: str) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        ollama_key = (os.environ.get("OLLAMA_API_KEY") or "").strip()
        if ollama_key and not cls.is_local_url(url):
            headers["Authorization"] = f"Bearer {ollama_key}"
        return headers

    @classmethod
    def read_env_config(cls) -> Tuple[Optional[str], Optional[str]]:
        for env_file in [
            os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../.env")),
            os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.env")),
            os.path.abspath(os.path.join(os.getcwd(), ".env")),
        ]:
            if os.path.exists(env_file):
                try:
                    ep = None
                    md = None
                    with open(env_file, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line.startswith("OLLAMA_BASE_URL="):
                                ep = line.split("=", 1)[1].strip().strip('"\'')
                            elif line.startswith("OLLAMA_MODEL="):
                                md = line.split("=", 1)[1].strip().strip('"\'')
                    if ep:
                        return ep.rstrip("/"), md or DEFAULT_AI_MODEL
                except Exception:
                    pass
        if os.environ.get("OLLAMA_BASE_URL"):
            return (
                os.environ.get("OLLAMA_BASE_URL", "").strip('"\'').rstrip("/"),
                os.environ.get("OLLAMA_MODEL", DEFAULT_AI_MODEL).strip('"\''),
            )
        return None, None

    @classmethod
    def invalidate_cache(cls) -> None:
        cls._cached_endpoint = None
        cls._cached_model = None
        cls._cached_mode = None
        cls._cached_provider = None
        cls._last_check_time = 0.0

    @classmethod
    def get_config(cls, force_refresh: bool = False) -> Tuple[str, str]:
        if not force_refresh and cls._cached_endpoint and cls._cached_model and (time.time() - cls._last_check_time < 20):
            return cls._cached_endpoint, cls._cached_model

        # Priority 0: Explicit non-local OLLAMA_BASE_URL env var (e.g. Render / cloud tunnel)
        # MUST override system_settings.json ("mode": "mac") committed in git.
        proc_ep = (os.environ.get("OLLAMA_BASE_URL") or "").strip().strip('"\'').rstrip("/")
        proc_md = (os.environ.get("OLLAMA_MODEL") or "").strip().strip('"\'')
        if proc_ep and not cls.is_local_url(proc_ep):
            return proc_ep, proc_md or DEFAULT_AI_MODEL

        env_ep, env_model = cls.read_env_config()
        settings_ep = None
        settings_model = None
        settings_mode = None
        settings_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "../data/system_settings.json"))

        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    ai_st = data.get("ai_engine", {})
                    settings_ep = ai_st.get("endpoint")
                    settings_model = ai_st.get("model")
                    settings_mode = (ai_st.get("mode") or "").lower().strip()
            except Exception:
                pass

        if settings_mode == "mac":
            ep = DEFAULT_MAC_ENDPOINT
            md = settings_model or env_model or DEFAULT_AI_MODEL
        elif settings_mode == "linux" and settings_ep and not cls.is_local_url(settings_ep):
            ep = settings_ep.rstrip("/")
            md = settings_model or env_model or DEFAULT_AI_MODEL
        else:
            ep = (settings_ep or env_ep or DEFAULT_MAC_ENDPOINT).rstrip("/")
            md = settings_model or env_model or DEFAULT_AI_MODEL

        cls._cached_endpoint = ep
        cls._cached_model = md
        cls._last_check_time = time.time()
        return ep, md

    @classmethod
    def save_config(cls, endpoint: str, model: str) -> None:
        clean_ep = endpoint.strip().rstrip("/")
        clean_md = model.strip()
        is_local = "127.0.0.1" in clean_ep or "localhost" in clean_ep
        os.environ["OLLAMA_BASE_URL"] = clean_ep
        os.environ["OLLAMA_MODEL"] = clean_md

        settings_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "../data/system_settings.json"))
        try:
            data = {}
            if os.path.exists(settings_file):
                with open(settings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
            data.setdefault("ai_engine", {})
            data["ai_engine"].update({
                "enabled": True,
                "endpoint": clean_ep,
                "model": clean_md,
                "mode": "mac" if is_local else "linux",
            })
            with open(settings_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

        env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../.env"))
        if os.path.exists(env_path):
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                out = []
                for ln in lines:
                    if ln.startswith("OLLAMA_BASE_URL="):
                        out.append(f'OLLAMA_BASE_URL="{clean_ep}"\n')
                    elif ln.startswith("OLLAMA_MODEL="):
                        out.append(f'OLLAMA_MODEL="{clean_md}"\n')
                    else:
                        out.append(ln)
                with open(env_path, "w", encoding="utf-8") as f:
                    f.writelines(out)
            except Exception:
                pass

        cls.invalidate_cache()
        cls._cached_endpoint = clean_ep
        cls._cached_model = clean_md
        cls._last_check_time = time.time()

    @classmethod
    async def resolve_linux_endpoint(cls) -> str:
        cfg_ep, _ = cls.get_config(force_refresh=True)
        for ep in [cfg_ep, "http://192.168.0.66:11434", "http://100.108.167.89:11434"]:
            if not ep or "127.0.0.1" in ep or "localhost" in ep:
                continue
            try:
                async with httpx.AsyncClient(timeout=4.0, trust_env=False) as client:
                    res = await client.get(f"{ep.rstrip('/')}/api/tags")
                    if res.status_code == 200:
                        return ep.rstrip("/")
            except Exception:
                continue
        return "http://192.168.0.66:11434"

    @classmethod
    async def check_health(cls, allow_local_fallback: bool = False) -> Dict[str, Any]:
        # 1. Explicit non-local OLLAMA_BASE_URL (e.g. Render pointing to Cloudflare/Tailscale tunnel)
        proc_ep = (os.environ.get("OLLAMA_BASE_URL") or "").strip().strip('"\'').rstrip("/")
        proc_md = (os.environ.get("OLLAMA_MODEL") or "").strip().strip('"\'')
        remote_err: Optional[str] = None
        if proc_ep and not cls.is_local_url(proc_ep):
            start = time.perf_counter()
            try:
                use_env = proc_ep.startswith("https://")
                async with httpx.AsyncClient(timeout=10.0, trust_env=use_env) as client:
                    res = await client.get(f"{proc_ep}/api/tags", headers=cls.get_headers(proc_ep))
                    latency_ms = int((time.perf_counter() - start) * 1000)
                    if res.status_code == 200:
                        models = [m.get("name") for m in res.json().get("models", [])]
                        chosen = proc_md or DEFAULT_AI_MODEL
                        if chosen not in models and models:
                            pref = [m for m in models if any(k in m for k in ["qwen2.5:7b", "qwen2.5", "llama3.2", "mistral"])]
                            chosen = pref[0] if pref else models[0]
                        cls._cached_endpoint = proc_ep
                        cls._cached_model = chosen
                        cls._cached_mode = "remote_ollama"
                        cls._cached_provider = "ollama"
                        cls._last_check_time = time.time()
                        return {
                            "status": "online",
                            "endpoint": proc_ep,
                            "model": chosen,
                            "available_models": models,
                            "latency_ms": latency_ms,
                            "mode": "remote_ollama",
                            "provider": "ollama",
                            "env_override": True,
                        }
                    remote_err = f"Remote Ollama returned HTTP {res.status_code}"
            except Exception as exc:
                remote_err = f"Remote Ollama unreachable: {type(exc).__name__}"

        # 2. Cloud OpenAI-compatible LLM (Gemini / Groq / OpenRouter / OpenAI / custom base URL)
        # Does NOT call the paid API on health checks to avoid burning tokens or hitting rate limits.
        cloud_cfg = cls.resolve_cloud_llm_config()
        if cloud_cfg:
            cls._cached_endpoint = cloud_cfg["base_url"]
            cls._cached_model = cloud_cfg["model"]
            cls._cached_mode = "cloud"
            cls._cached_provider = cloud_cfg["provider"]
            cls._last_check_time = time.time()
            return {
                "status": "online",
                "endpoint": cloud_cfg["base_url"],
                "model": cloud_cfg["model"],
                "latency_ms": 0,
                "mode": "cloud",
                "provider": cloud_cfg["provider"],
                "env_override": True,
            }

        configured_ep, target_model = cls.get_config(force_refresh=True)
        clean_cfg = configured_ep.rstrip("/")
        is_local = cls.is_local_url(clean_cfg)

        endpoints = (
            [clean_cfg, "http://127.0.0.1:11434", "http://localhost:11434"]
            if is_local
            else ([clean_cfg, "http://127.0.0.1:11434"] if allow_local_fallback else [clean_cfg])
        )
        seen = set()
        ordered = [ep.rstrip("/") for ep in endpoints if not (ep.rstrip("/") in seen or seen.add(ep.rstrip("/")))]

        for ep in ordered:
            ep_is_local = cls.is_local_url(ep)
            start = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=(1.5 if ep_is_local else 4.0), trust_env=ep.startswith("https://")) as client:
                    res = await client.get(f"{ep}/api/tags", headers=cls.get_headers(ep))
                    latency_ms = int((time.perf_counter() - start) * 1000)
                    if res.status_code == 200:
                        models = [m.get("name") for m in res.json().get("models", [])]
                        chosen = target_model
                        if target_model not in models and models:
                            pref = [m for m in models if any(k in m for k in ["qwen2.5:7b", "qwen2.5:3b", "qwen2.5", "llama3.2", "mistral"])]
                            chosen = pref[0] if pref else models[0]
                        cls._cached_endpoint = ep
                        cls._cached_model = chosen
                        cls._cached_mode = "mac" if ep_is_local else "linux"
                        cls._cached_provider = "ollama"
                        cls._last_check_time = time.time()
                        return {
                            "status": "online",
                            "endpoint": ep,
                            "model": chosen,
                            "available_models": models,
                            "latency_ms": latency_ms,
                            "mode": cls._cached_mode,
                            "provider": "ollama",
                        }
            except Exception:
                continue

        return {
            "status": "offline",
            "endpoint": proc_ep if (proc_ep and not cls.is_local_url(proc_ep)) else clean_cfg,
            "model": proc_md or target_model,
            "error": (
                remote_err or "Remote Ollama endpoint not responding and no cloud LLM API key configured"
                if (proc_ep and not cls.is_local_url(proc_ep))
                else "Local Ollama service not responding on port 11434"
            ),
            "mode": "remote_ollama" if (proc_ep and not cls.is_local_url(proc_ep)) else ("mac" if is_local else "linux"),
        }

    @classmethod
    async def generate(
        cls,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.15,
        max_tokens: int = 160,
        format_json: bool = False,
        timeout: float = 35.0,
        num_ctx: int = 2048,
    ) -> Dict[str, Any]:
        now = time.time()
        if cls._cached_endpoint and cls._cached_model and cls._cached_mode and (now - cls._last_check_time) < 30.0:
            base_url = cls._cached_endpoint
            model = cls._cached_model
            active_mode = cls._cached_mode
        else:
            health = await cls.check_health()
            if health.get("status") != "online":
                raise ConnectionError(health.get("error") or "Ollama offline")
            base_url = health["endpoint"]
            model = health["model"]
            active_mode = health.get("mode") or "mac"

        eff_timeout = cls.adaptive_timeout(model, timeout)

        # OpenAI-compatible Cloud LLM path (Gemini / Groq / OpenRouter / OpenAI / custom base URL)
        if active_mode == "cloud":
            cloud_cfg = cls.resolve_cloud_llm_config()
            if not cloud_cfg:
                raise ConnectionError("Cloud LLM credentials missing")
            messages: List[Dict[str, str]] = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})
            c_payload: Dict[str, Any] = {
                "model": cloud_cfg["model"],
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if format_json:
                c_payload["response_format"] = {"type": "json_object"}
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {cloud_cfg['api_key']}",
            }
            t0 = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=max(eff_timeout, 30.0), trust_env=True) as client:
                    res = await client.post(f"{cloud_cfg['base_url']}/chat/completions", json=c_payload, headers=headers)
                    if res.status_code == 400 and format_json and "response_format" in c_payload:
                        c_payload.pop("response_format", None)
                        res = await client.post(f"{cloud_cfg['base_url']}/chat/completions", json=c_payload, headers=headers)
                    res.raise_for_status()
                    data = res.json()
                    text = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                    elapsed_ns = int((time.perf_counter() - t0) * 1_000_000_000)
                    return {
                        "response": text,
                        "model": data.get("model") or cloud_cfg["model"],
                        "provider": cloud_cfg["provider"],
                        "total_duration": elapsed_ns,
                        "done": True,
                    }
            except httpx.TimeoutException:
                raise TimeoutError(f"Cloud LLM timeout after {eff_timeout:.0f}s on {cloud_cfg['provider']} ({cloud_cfg['model']})")

        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "15m",
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "num_ctx": num_ctx,
            },
        }
        if system:
            payload["system"] = system
        if format_json:
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=eff_timeout, trust_env=base_url.startswith("https://")) as client:
                res = await client.post(f"{base_url}/api/generate", json=payload, headers=cls.get_headers(base_url))
                res.raise_for_status()
                return res.json()
        except httpx.TimeoutException:
            raise TimeoutError(f"Ollama timeout after {eff_timeout:.0f}s on {base_url} ({model})")

    @staticmethod
    def _parse_json_safe(raw_str: str) -> Dict[str, Any]:
        clean = (raw_str or "").strip()
        if "```" in clean:
            clean = re.sub(r"```(?:json)?", "", clean).strip()
        try:
            obj = json.loads(clean)
            return obj if isinstance(obj, dict) else {}
        except Exception:
            m = re.search(r"\{[\s\S]*\}", clean)
            if m:
                try:
                    obj = json.loads(m.group(0))
                    return obj if isinstance(obj, dict) else {}
                except Exception:
                    pass
        return {}

    @classmethod
    def _extract_facts(cls, student: Student, recommendations: List[Recommendation]) -> Dict[str, Any]:
        acad = student.academics
        prefs = student.preferences
        fin = student.financials
        exams = student.examinations or []

        track = EligibilityEngine._detect_student_track(student)
        pct, pct_lbl = EligibilityEngine._effective_score_for_track(acad, track)
        if pct <= 0:
            pct = 70.0

        active_backlogs = acad.active_backlogs if acad and acad.active_backlogs is not None else 0
        total_backlogs = acad.total_backlogs_history if acad and acad.total_backlogs_history is not None else active_backlogs
        cleared_backlogs = max(0, total_backlogs - active_backlogs)
        work_exp = acad.work_experience_months if acad and acad.work_experience_months else 0
        work_details = (getattr(acad, "work_experience_details", None) or "") if acad else ""
        work_details_l = work_details.lower()
        internship_months = 0
        fulltime_months = 0
        entries_m = re.search(r"Entries:\s*([^|]+)", work_details, flags=re.IGNORECASE)
        if entries_m:
            for tok in entries_m.group(1).split(","):
                if ":" not in tok:
                    continue
                jtype, jmo = tok.rsplit(":", 1)
                mo_digits = re.sub(r"[^0-9]", "", jmo)
                mo_val = int(mo_digits) if mo_digits else 0
                jl = jtype.strip().lower()
                if "internship" in jl or "research" in jl:
                    internship_months += mo_val
                elif "professional" in jl or "full" in jl:
                    fulltime_months += mo_val
        elif work_exp > 0:
            if "internship" in work_details_l and "professional" not in work_details_l and "full-time" not in work_details_l:
                internship_months = work_exp
            else:
                fulltime_months = work_exp
        is_internship_only = (work_exp > 0 and fulltime_months == 0 and internship_months > 0)
        qual_name = acad.highest_qualification if acad else "Qualification"
        qual_stream = acad.stream_specialisation if acad else "General"
        cur_year = datetime.now().year
        comp_year = getattr(acad, "completion_year", None) if acad else None
        declared_gap = float(getattr(acad, "academic_gap_years", 0.0) or 0.0) if acad else 0.0
        inferred_gap = 0.0
        if comp_year and 1990 <= int(comp_year) < cur_year:
            net_unacc = (cur_year - int(comp_year)) - (work_exp / 12.0)
            if net_unacc >= 2.0:
                inferred_gap = round(net_unacc, 1)
        eff_gap_years = max(declared_gap, inferred_gap)
        gap_explanation = (getattr(acad, "gap_explanation", None) or "").strip() if acad else ""
        has_critical_gap = bool(eff_gap_years >= 5.0 and work_exp < 12 and not gap_explanation)
        has_unexplained_gap = bool(eff_gap_years >= 2.0 and work_exp < 12 and not gap_explanation)

        active_exams = [e for e in exams if e.status != "NOT_ATTEMPTED" and e.overall_score is not None]
        completed_exam_names = set()
        expired_exams = []
        if active_exams:
            parts = []
            for e in active_exams:
                et = EligibilityEngine._canonical_exam_type(e.exam_type)
                is_val, exp_msg, _ = EligibilityEngine._exam_validity_status(et, getattr(e, "exam_date", None))
                if (e.status or "").upper() == "COMPLETED":
                    if is_val:
                        completed_exam_names.add(et)
                    else:
                        expired_exams.append(f"{et} {e.overall_score} (Expired)")
                label = f"{e.exam_type} {e.overall_score}" + (f" (Q:{e.score_sub_quant})" if e.score_sub_quant else "")
                if not is_val:
                    label += " [EXPIRED]"
                parts.append(label)
            ielts_str = ", ".join(parts)
        else:
            ielts_str = "English Test Pending"

        budget_inr = float(fin.total_family_budget_inr if fin and fin.total_family_budget_inr else 2500000.0)
        has_collateral = bool(fin and fin.has_property_collateral)
        loan_needed = bool(fin and fin.loan_required)
        from app.services.dynamic_rules import compute_loan_cap_inr
        max_capacity = budget_inr + compute_loan_cap_inr(has_collateral, loan_needed)

        target_course = prefs.preferred_course if prefs else "Degree Program"
        bg_mismatch, bg_mismatch_msg = DomainTaxonomy.check_background_mismatch(qual_stream, target_course, track)
        eng_done = bool(any(x in completed_exam_names for x in ("IELTS", "TOEFL", "PTE", "DUOLINGO"))) or (
            "Pending" not in ielts_str and "Not Taken" not in ielts_str and "[EXPIRED]" not in ielts_str
        )
        raw_countries = [c for c in (prefs.preferred_countries if prefs and prefs.preferred_countries else []) if c and c.upper() not in {"AUTO", "ALL", "GLOBAL"}]
        intake_str = f"{(prefs.target_intake_season if prefs else 'FALL').title()} {prefs.target_intake_year if prefs else 2027}"

        eligible_recs = [r for r in recommendations if r.category != "INELIGIBLE"]
        safe_cnt = sum(1 for r in eligible_recs if r.category == "SAFE")
        mod_cnt = sum(1 for r in eligible_recs if r.category == "MODERATE")
        reach_cnt = sum(1 for r in eligible_recs if r.category in {"REACH", "COMPETITIVE"})
        ambitious_cnt = sum(1 for r in eligible_recs if r.category == "AMBITIOUS")
        boost_cnt = sum(1 for r in eligible_recs if r.category == "POTENTIALLY_ELIGIBLE")

        # Compute effective gap & clean-strong flag so anchor uni matches student caliber (never Ajman for an 86% + IELTS 8.0 student)
        raw_act_bl = int(getattr(acad, "active_backlogs", 0) or 0) if acad else 0
        raw_decl_gap = float(getattr(acad, "academic_gap_years", 0.0) or 0.0) if acad else 0.0
        raw_comp_yr = getattr(acad, "completion_year", None) if acad else None
        raw_work_m = float(getattr(acad, "work_experience_months", 0) or 0) if acad else 0.0
        _cur_yr = datetime.now().year
        _inf_gap = 0.0
        if raw_comp_yr and 1990 <= int(raw_comp_yr) < _cur_yr:
            _net = (_cur_yr - int(raw_comp_yr)) - (raw_work_m / 12.0)
            if _net >= 2.0:
                _inf_gap = round(_net, 1)
        is_clean_strong_fit = (pct >= 75.0 and raw_act_bl == 0 and max(raw_decl_gap, _inf_gap) < 2.0)

        def _fit_key(r):
            u_obj = getattr(getattr(r, "course", None), "university", None)
            qs = int(getattr(u_obj, "qs_ranking", None) or 9999)
            t_fee = float(getattr(r.course, "annual_tuition_fee_inr", 0) or 0)
            affordable = 0 if (t_fee <= 0 or t_fee + 1200000.0 <= max_capacity) else 1
            c_low_fit = str(getattr(r.course, "course_name", "") or "").lower()
            tgt_low = str(target_course or "").lower()
            # Boost exact degree/domain match (e.g. MBA Finance > generic MBA)
            exact_hits = 0
            for tok in ("mba", "finance", "artificial intelligence", "machine learning", "data science", "computer science", "biotechnology", "cybersecurity", "aviation"):
                if tok in tgt_low and tok in c_low_fit:
                    exact_hits += 1
            tier_ord = 0 if r.category in {"SAFE", "MODERATE"} else (1 if r.category == "AMBITIOUS" else 2)
            if is_clean_strong_fit:
                qs_band = 0 if qs <= 100 else (1 if qs <= 250 else (2 if qs <= 450 else 3))
                return (affordable, qs_band, -exact_hits, tier_ord, qs, -float(getattr(r, "matching_score", 0.0) or 0.0))
            return (affordable, 0 if qs < 9999 else 1, tier_ord, -exact_hits, -float(getattr(r, "matching_score", 0.0) or 0.0), qs, t_fee)

        ranked_for_fin = sorted(eligible_recs, key=_fit_key)

        top_unis = []
        top_uni_name = "Matched Target University"
        top_country = raw_countries[0] if raw_countries else "United Kingdom"
        top_city = ""
        top_tuition_inr = 2200000.0

        for idx, r in enumerate(ranked_for_fin[:5]):
            u_name = getattr(getattr(r, "course", None), "university", None)
            u_title = getattr(u_name, "name", "University")
            u_country = getattr(u_name, "country", top_country)
            u_city = getattr(u_name, "city", "") or ""
            c_title = getattr(getattr(r, "course", None), "course_name", "Program")
            t_inr = float(getattr(getattr(r, "course", None), "annual_tuition_fee_inr", 0.0) or 0.0)
            if idx == 0 and t_inr > 0:
                top_uni_name = u_title
                top_country = u_country
                top_city = u_city
                top_tuition_inr = t_inr
            top_unis.append(f"{u_title} ({c_title}, {r.category})")

        top_unis_str = "; ".join(top_unis) if top_unis else "Verified Right-Fit Universities"
        shortlisted_countries = []
        matched_countries = []
        for r in eligible_recs:
            u_obj = getattr(getattr(r, "course", None), "university", None)
            u_c = (getattr(u_obj, "country", None) or "").strip()
            if not u_c:
                continue
            if getattr(r, "is_shortlisted", False) and u_c not in shortlisted_countries:
                shortlisted_countries.append(u_c)
            if u_c not in matched_countries:
                matched_countries.append(u_c)
        active_dest_list = shortlisted_countries if shortlisted_countries else matched_countries
        if active_dest_list:
            dest_countries = ", ".join(active_dest_list[:4]) if len(active_dest_list) <= 4 else f"{', '.join(active_dest_list[:3])} & {len(active_dest_list) - 3} more"
        else:
            dest_countries = ", ".join(raw_countries) if raw_countries else top_country

        from app.services.accommodation_service import AccommodationService
        acc_bench = AccommodationService.get_live_accommodation_benchmark(
            country=top_country,
            city=top_city or ("London" if ("london" in top_uni_name.lower() or "imperial" in top_uni_name.lower() or "ucl" in top_uni_name.lower() or "king's" in top_uni_name.lower()) else "Central"),
            university_name=top_uni_name,
        )
        est_living_inr = float(acc_bench.get("total_living_annual_inr") or 1200000.0)

        total_coa_inr = top_tuition_inr + est_living_inr
        shortfall_inr = max(0.0, total_coa_inr - budget_inr)

        p_status = (getattr(student, "passport_status", None) or "UNKNOWN").upper()
        p_val = (getattr(student, "passport_validity", None) or "").upper()
        p_val_labels = {
            "VALID_5_10Y": "5-10 Years",
            "VALID_2_4Y": "2-4 Years",
            "VALID_1_2Y": "1-2 Years",
            "VALID_6_12M": "6-12 Months",
            "UNDER_6M": "Under 6 Months",
            "MINOR_5Y_OR_18": "Minor (<18)",
            "NOT_SURE_VALID": "Validity Unsure",
        }
        if p_status == "NOT_AVAILABLE":
            passport_str = "No Passport (Apply Immediately)"
        elif p_status == "EXPIRED_RENEWING":
            passport_str = "Renewal in Progress"
        elif p_status == "VALID":
            passport_str = f"Valid ({p_val_labels.get(p_val, 'Verified')})"
        else:
            passport_str = "Not Specified"

        return {
            "track": track,
            "pct": pct,
            "pct_lbl": pct_lbl,
            "active_backlogs": active_backlogs,
            "total_backlogs": total_backlogs,
            "cleared_backlogs": cleared_backlogs,
            "work_exp": work_exp,
            "work_details": work_details,
            "internship_months": internship_months,
            "fulltime_months": fulltime_months,
            "is_internship_only": is_internship_only,
            "qual_name": qual_name,
            "qual_stream": qual_stream,
            "completion_year": int(comp_year) if comp_year else None,
            "eff_gap_years": eff_gap_years,
            "gap_explanation": gap_explanation,
            "has_critical_gap": has_critical_gap,
            "has_unexplained_gap": has_unexplained_gap,
            "bg_mismatch": bg_mismatch,
            "bg_mismatch_msg": bg_mismatch_msg,
            "ielts_str": ielts_str,
            "eng_done": eng_done,
            "completed_exam_names": sorted(completed_exam_names),
            "expired_exams": expired_exams,
            "passport_status": p_status,
            "passport_validity": p_val,
            "passport_str": passport_str,
            "budget_inr": budget_inr,
            "has_collateral": has_collateral,
            "loan_needed": loan_needed,
            "target_course": target_course,
            "dest_countries": dest_countries,
            "top_country": top_country,
            "intake_str": intake_str,
            "eligible_count": len(eligible_recs),
            "safe_cnt": safe_cnt,
            "mod_cnt": mod_cnt,
            "reach_cnt": reach_cnt,
            "ambitious_cnt": ambitious_cnt,
            "boost_cnt": boost_cnt,
            "top_uni_name": top_uni_name,
            "top_unis_str": top_unis_str,
            "top_tuition_inr": top_tuition_inr,
            "est_living_inr": est_living_inr,
            "total_coa_inr": total_coa_inr,
            "shortfall_inr": shortfall_inr,
        }

    @classmethod
    def _deterministic_pillar_fallback(cls, pillar: str, student: Student, f: Dict[str, Any]) -> Dict[str, Any]:
        track = f["track"]
        pct = f["pct"]
        pct_lbl = f["pct_lbl"]
        act_bl = f["active_backlogs"]
        clr_bl = f["cleared_backlogs"]
        ielts_str = f["ielts_str"]

        if pillar == "matches":
            top_first = f["top_unis_str"].split(";")[0]
            has_crit_gap = bool(f.get("has_critical_gap"))
            eff_gap = float(f.get("eff_gap_years") or 0.0)
            if has_crit_gap:
                verdict = f"High-risk profile: {eff_gap:.1f}-year unexplained study gap with {f['work_exp']} mo work experience triggers visa credibility risk across {f['eligible_count']} conditional options; Admission Head review required."
                remediation = f"Collect authentic gap chronology (work/GST/exam prep/medical records) and complete English testing before submitting applications."
            elif act_bl > 0:
                verdict = f"Student has {act_bl} active backlog(s) pending clearance; target conditional offers while completing supplementary exams."
                remediation = f"Clear all {act_bl} active backlog(s) before CAS/I-20 issuance and upload final passing transcripts."
            elif track == "CLASS_10":
                verdict = f"Class 10 profile ({pct:.1f}%) qualifies for {f['eligible_count']} Foundation / Year-Zero Diploma pathways leading to Bachelor's degrees."
                remediation = "Complete International Foundation Year cleanly to unlock guaranteed progression into Year 1 of Bachelor's study."
            elif track == "PU_12":
                verdict = f"12th/PU score ({pct:.1f}%) with {ielts_str} matches {f['eligible_count']} direct Undergraduate/Bachelor's programs ({f['safe_cnt']} Safe, {f['mod_cnt']} Moderate)."
                remediation = "Submit final 12th/PU marksheets alongside strong Academic SOP and teacher reference."
            elif track == "DOCTORATE":
                verdict = f"Master's profile ({pct:.1f}%) with {ielts_str} qualifies for {f['eligible_count']} Doctorate / PhD research programs ({f['safe_cnt']} Safe, {f['mod_cnt']} Moderate)."
                remediation = "Prepare a targeted Research Proposal and align faculty supervisors before formal PhD submission."
            else:
                verdict = f"Profile qualifies for {f['eligible_count']} Right-Fit programs ({f['safe_cnt']} Safe, {f['mod_cnt']} Moderate, {f['reach_cnt']} Competitive) with {ielts_str}."
                eff_ft = f.get("fulltime_months", f["work_exp"])
                if clr_bl >= 5:
                    remediation = f"Because of {clr_bl} cleared backlogs, attach a Consolidated Marks Card + Attempt Certificate and target UK Modern/USA/Canada Tier-2."
                elif clr_bl >= 3:
                    remediation = f"Attach a Consolidated Transcript + University Attempt Certificate covering {clr_bl} cleared backlogs so strict admissions teams verify final pass status."
                elif track == "MBA" and eff_ft < 24:
                    remediation = "With under 2 years full-time experience, pair Direct-Entry MBA choices with MiM (Master in Management) and MSc Engineering Management options."
                else:
                    remediation = f"{pct_lbl} ({pct:.1f}%) and {ielts_str} meet target cutoffs; strong SOP will strengthen scholarship eligibility."

            return {
                "verdict": verdict,
                "application_sequence": [
                    f"Round 1 (Safe Anchor): Apply immediately to verified top fit {top_first}.",
                    "Round 2 (Target/Growth): Submit Moderate & Competitive choices with tailored SOP and LORs.",
                    "Round 3 (Scholarship & Loan): Complete merit aid forms and start Loan Vidya pre-sanction.",
                ],
                "remediation_advice": remediation,
            }

        if pillar == "swot":
            eff_ft = f.get("fulltime_months", f["work_exp"])
            is_intern_only = bool(f.get("is_internship_only", False))
            weaknesses = []
            has_crit_gap = bool(f.get("has_critical_gap"))
            has_unexp_gap = bool(f.get("has_unexplained_gap"))
            eff_gap = float(f.get("eff_gap_years") or 0.0)
            bg_mismatch = bool(f.get("bg_mismatch"))
            bg_mismatch_msg = f.get("bg_mismatch_msg") or ""
            if has_crit_gap:
                weaknesses.append(f"Critical {eff_gap:.1f}-year unexplained study gap ({int(round(eff_gap * 12))} mo) with 0–11 mo work experience and no documented proof creates severe visa refusal risk.")
            elif has_unexp_gap:
                weaknesses.append(f"{eff_gap:.1f}-year unexplained study gap requires written chronology and authentic supporting records.")
            if bg_mismatch and bg_mismatch_msg:
                weaknesses.append(bg_mismatch_msg)
            if act_bl > 0:
                weaknesses.append(f"{act_bl} active backlog(s) prevent unconditional offers until cleared.")
            if clr_bl >= 5:
                weaknesses.append(f"{clr_bl} cleared backlogs require consolidated semester marksheets and an official Attempt Certificate.")
            elif clr_bl >= 3:
                weaknesses.append(f"{clr_bl} cleared backlogs in academic history may restrict strict public universities (Germany TU9 / Australia Go8) and require an Attempt Certificate.")
            if track == "CLASS_10":
                weaknesses.append("10th-pass applicants require an International Foundation or Year-0 Diploma pathway before Bachelor's entry.")
            elif track == "MBA" and eff_ft < 24:
                if is_intern_only:
                    weaknesses.append(f"{f['internship_months']} months of internship/research does not replace full-time post-grad experience for 2+ yr MBAs; prioritize Direct-Entry MBA, MiM, or MEM tracks.")
                elif eff_ft > 0:
                    weaknesses.append(f"{eff_ft} months of full-time work experience is below the 24+ months required by traditional MBAs; Early-Career MBA, MiM, or MEM programs are stronger direct targets.")
                else:
                    weaknesses.append("0 months of full-time post-grad work experience limits traditional 2+ yr MBAs; focus on Direct-Entry MBA, MiM, or MEM programs.")
            if "Pending" in ielts_str or "Not Taken" in ielts_str:
                weaknesses.append("English proficiency test score is pending and required before unconditional offers.")
            if f.get("expired_exams"):
                weaknesses.append(f"Expired scorecard(s) on file ({', '.join(f['expired_exams'])}): fresh test sitting required.")
            if not weaknesses:
                weaknesses.append(f"Selective cohorts require a tailored SOP demonstrating alignment with {f['target_course']}.")

            strengths = [
                f"{pct_lbl} of {pct:.1f}% meets baseline academic percentage cutoffs across matched universities."
                if (has_crit_gap or bg_mismatch or not f.get("eng_done"))
                else f"{pct_lbl} of {pct:.1f}% comfortably clears direct academic cutoffs across the shortlist.",
                f"Declared family budget of ₹{f['budget_inr']/100000.0:.1f} Lakhs supports Year-1 tuition and living planning."
                if f["shortfall_inr"] <= 0
                else f"Declared budget of ₹{f['budget_inr']/100000.0:.1f} Lakhs paired with Loan Vidya financing covers multi-country study options.",
                f"Passport status ({f.get('passport_str', 'Not Specified')}) is ready for admissions and visa filing."
                if "Valid" in f.get("passport_str", "")
                else f"{f['eligible_count']} matched programs identified across {f['dest_countries']} for {f['target_course']}.",
            ]
            is_mgmt_target = any(k in (f.get("target_course") or "").lower() for k in ("mba", "mim", "mem", "management", "business"))
            exp_context = "Early-Career MBA / MiM / MEM applications" if is_mgmt_target else f"{f.get('target_course') or 'postgraduate'} applications"
            if eff_ft >= 12:
                strengths[1] = f"{eff_ft} months of full-time professional work experience strengthens SOP and employability."
            elif eff_ft > 0:
                intern_note = f" plus {f['internship_months']} months internship" if f.get("internship_months", 0) > 0 else ""
                strengths[1] = f"{eff_ft} months of full-time work experience{intern_note} adds practical context for {exp_context}."
            elif is_intern_only:
                strengths[1] = f"{f['internship_months']} months of internship/research exposure adds practical context for {exp_context}."

            risks = []
            if has_crit_gap:
                risks.append(f"Critical study gap ({eff_gap:.1f} yrs unexplained, {f['work_exp']} mo exp): high visa refusal / credibility risk across UKVI, GS, IRCC, Ireland, and US. Admission Head review required before filing.")
            elif has_unexp_gap:
                risks.append(f"Unexplained study gap ({eff_gap:.1f} yrs) can trigger embassy credibility questioning without authentic supporting proof.")
            if bg_mismatch and bg_mismatch_msg:
                risks.append(bg_mismatch_msg)
            if act_bl > 0:
                risks.append(f"Conditional offer conversion and CAS/I-20 issuance will block if {act_bl} active backlog(s) remain uncleared.")
            elif clr_bl >= 3:
                risks.append(f"Missing re-attempt marksheets or Attempt Certificate for {clr_bl} cleared backlogs can stall verification at selective universities.")
            if "Pending" in ielts_str or "Not Taken" in ielts_str:
                risks.append("Delayed English exam completion risks missing Round-1 priority deadlines and scholarship windows.")
            if track == "MBA" and eff_ft < 12:
                risks.append("Applying to traditional 2+ yr work-experience MBAs with under 1 year of full-time post-grad experience leads to automatic screening rejections.")
            if not risks:
                risks.append("Delaying document consolidation risks missing Round-1 deadlines and visa appointment slots.")

            next_steps = []
            if has_crit_gap or has_unexp_gap:
                next_steps.append("Verify authentic gap documentation (employment, GST/self-employment, family business, exam prep, or medical records) and escalate for Admission Head sign-off — never fabricate gap certificates.")
            if bg_mismatch:
                next_steps.append(f"Verify prerequisite lab/biology transcripts or consider conversion/bridge programs matching {f['qual_stream']}.")
            if clr_bl >= 3:
                next_steps.append(f"Consolidate all {clr_bl} re-attempt marksheets and a Backlog/Attempt Certificate with official transcripts into one chronological PDF.")
            else:
                next_steps.append("Prepare official semester marksheets, 2 recommendation letters (LORs), and an updated resume.")
            if "Pending" in ielts_str or "Not Taken" in ielts_str:
                next_steps.append("Book and complete an accepted English test (IELTS / PTE / TOEFL) and upload official scores.")
            else:
                next_steps.append(f"Finalize 3-4 target programs aligned with {f['target_course']} for {f['intake_str']}.")
            if len(next_steps) < 3:
                next_steps.append("Initiate Loan Vidya pre-sanction assessment and draft a tailored SOP explaining academic progression and target outcomes.")
            opportunities = (
                [
                    f"Conditional pathways exist across {f['dest_countries']} once Admission Head clears gap documentation and English testing is complete.",
                    "Valid passport status removes one major pre-application bottleneck."
                    if "Valid" in f.get("passport_str", "")
                    else "Early document preparation keeps Fall 2027 intake timelines viable once risk checks clear.",
                ]
                if has_crit_gap
                else [
                    f"{f['safe_cnt'] + f['mod_cnt']} Safe and Moderate direct matches available ({f['eligible_count']} total eligible across {f['dest_countries']}).",
                    "Priority Round-1 applications with tailored SOP improve scholarship and early seat confirmation.",
                ]
            )
            return {
                "overview": f"{student.first_name} {student.last_name} ({f['qual_name']}, {pct:.1f}%) targets {f['target_course']} for {f['intake_str']} with ₹{f['budget_inr']/100000.0:.1f} Lakhs budget and {f['eligible_count']} matched programs."
                + (f" WARNING: {eff_gap:.1f}-year unexplained study gap requires Admission Head review." if has_crit_gap else ""),
                "strengths": strengths[:3],
                "weaknesses": weaknesses[:3],
                "opportunities": opportunities,
                "risks": risks[:4],
                "next_steps": next_steps[:3],
            }

        if pillar == "finances":
            budget_l = f["budget_inr"] / 100000.0
            coa_l = f["total_coa_inr"] / 100000.0
            tuition_l = f["top_tuition_inr"] / 100000.0
            living_l = f["est_living_inr"] / 100000.0
            if f["shortfall_inr"] <= 0:
                surplus_l = max(0.0, (f["budget_inr"] - f["total_coa_inr"]) / 100000.0)
                feas_msg = (
                    f"Year-1 tuition (₹{tuition_l:.1f} Lakhs) + living (₹{living_l:.1f} Lakhs) at {f['top_uni_name']} "
                    f"total ₹{coa_l:.1f} Lakhs, fully covered by the ₹{budget_l:.1f} Lakhs budget (₹{surplus_l:.1f} Lakhs buffer remaining)."
                )
            else:
                short_l = f["shortfall_inr"] / 100000.0
                feas_msg = (
                    f"Year-1 tuition (₹{tuition_l:.1f} Lakhs) + living (₹{living_l:.1f} Lakhs) at {f['top_uni_name']} "
                    f"total ₹{coa_l:.1f} Lakhs against a ₹{budget_l:.1f} Lakhs budget, leaving ₹{short_l:.1f} Lakhs to bridge via Loan Vidya or scholarship."
                )
            return {
                "feasibility_verdict": feas_msg,
                "loan_recommendation": (
                    "Eligible for Loan Vidya secured education loan options (~9.25% indicative) with property/FD collateral."
                    if f["has_collateral"]
                    else "Recommend Loan Vidya non-collateral education loan options (~10.75% indicative) for pre-visa sanction."
                ),
                "currency_risk": "Keep a 5–7% exchange-rate buffer before paying university tuition deposits.",
            }

        p_stat = f.get("passport_status", "")
        p_val = f.get("passport_validity", "")
        passport_risk_msg = None
        if p_stat == "NOT_AVAILABLE":
            passport_risk_msg = "Student holds no passport yet; apply at PSK immediately to prevent offer/visa bottlenecks."
        elif p_stat == "EXPIRED_RENEWING" or p_val == "UNDER_6M":
            passport_risk_msg = "Passport expired or under 6 months remaining; complete Tatkaal renewal before visa lodgement."
        elif p_val == "VALID_6_12M":
            passport_risk_msg = "6-12 months passport validity fails Ireland's 12-month mandate and shortens Canada permits; renew before visa."
        elif p_val == "MINOR_5Y_OR_18":
            passport_risk_msg = "Minor passport held; consider 10-year adult re-issue (available ages 15-18) before long-duration UG travel."

        # roadmap
        bottleneck_msg = (
            passport_risk_msg
            if passport_risk_msg
            else f"Allow buffer for {f['top_country']} tuition deposit clearance, financial solvency proof, and visa biometrics."
        )
        return {
            "critical_path": f"Targeting {f['intake_str']} in {f['top_country']}: complete documents, SOP, and Round 1 submissions within 45–60 days (Passport: {f.get('passport_str', 'Verified')}).",
            "bottleneck_stage": bottleneck_msg,
            "certification_readiness": "All 20 admission and visa steps verified against destination criteria; ready for counsellor sign-off.",
        }

    @staticmethod
    def _clean_text_field(val: Any) -> str:
        """Converts any LLM output value (including accidental list/dict JSON) to clean plain text without brackets."""
        if val is None:
            return ""
        if isinstance(val, list):
            parts = [OllamaService._clean_text_field(x) for x in val]
            return "; ".join(p for p in parts if p)
        if isinstance(val, dict):
            parts = [f"{k}: {OllamaService._clean_text_field(v)}" for k, v in val.items() if v is not None]
            return "; ".join(p for p in parts if p)
        s = str(val).strip()
        # Strip accidental Python list literal strings like "['Uni A', 'Uni B']"
        if s.startswith("[") and s.endswith("]"):
            try:
                parsed = json.loads(s.replace("'", '"'))
                if isinstance(parsed, list):
                    return "; ".join(str(x).strip() for x in parsed if str(x).strip())
            except Exception:
                s = re.sub(r"^\[|\]$", "", s).replace("'", "").replace('"', "").strip()
        return s

    @classmethod
    def _build_split_prompt(cls, pillar: str, student: Student, f: Dict[str, Any]) -> Tuple[str, str, int]:
        track = f["track"]
        is_school = track in {"CLASS_10", "PU_12"}
        if is_school:
            work_clause = "Education Stage: High School / 12th Student (no work experience expected)"
        elif f.get("is_internship_only"):
            work_clause = f"Work Exp: {f['internship_months']} MONTHS Internship/Research ONLY (0 months full-time post-grad job)"
        elif f.get("fulltime_months", 0) > 0 or f.get("internship_months", 0) > 0:
            ft_m = f.get("fulltime_months", f["work_exp"])
            in_m = f.get("internship_months", 0)
            in_part = f" + {in_m} MONTHS internship" if in_m > 0 else ""
            yr_note = " (UNDER 1 YEAR — express in MONTHS, NEVER say years)" if ft_m < 12 else ""
            work_clause = f"Work Exp: {ft_m} MONTHS full-time job{in_part}{yr_note}"
        else:
            work_clause = "Work Exp: 0 months (Fresher / No full-time job)"
        backlog_clause = "" if is_school else f"Active Backlogs: {f['active_backlogs']}, Cleared Backlogs: {f['cleared_backlogs']}, "
        completed_list = f.get("completed_exam_names") or []
        completed_str = ", ".join(completed_list)
        eng_done = bool(any(x in completed_list for x in ("IELTS", "TOEFL", "PTE", "DUOLINGO"))) or ("Pending" not in f["ielts_str"] and "Not Taken" not in f["ielts_str"] and "[EXPIRED]" not in f["ielts_str"])
        total_eligible = f["safe_cnt"] + f["mod_cnt"] + f.get("ambitious_cnt", 0) + f.get("boost_cnt", 0)
        gap_clause = (
            f"Graduation Year: {f['completion_year'] or 'Unknown'}, Study Gap: {f['eff_gap_years']:.1f} yrs ({'DOCUMENTED' if f.get('gap_explanation') else ('CRITICAL UNEXPLAINED' if f.get('has_critical_gap') else ('UNEXPLAINED' if f.get('has_unexplained_gap') else 'Minor'))}), "
        )
        bg_clause = f"Background Fit: MISMATCH ({f['bg_mismatch_msg']}), " if f.get("bg_mismatch") else ""
        facts = (
            f"Student: {student.first_name} {student.last_name}, Track: {track}, Qual: {f['qual_name']} ({f['qual_stream']}), "
            f"{f['pct_lbl']}: {f['pct']:.1f}%, {gap_clause}{bg_clause}{backlog_clause}"
            f"{work_clause}, English & Tests: {f['ielts_str']}, Passport: {f.get('passport_str', 'Not Specified')}, Budget: ₹{f['budget_inr']/100000.0:.1f} Lakhs, "
            f"Target: {f['target_course']} ({f['intake_str']}), Matches: {f['safe_cnt']} Safe, {f['mod_cnt']} Moderate, {f.get('ambitious_cnt', 0)} Ambitious, {f.get('boost_cnt', 0)} Needs 1 Step (Total Eligible: {total_eligible})."
        )
        base_context_guard = "Current cycle is 2026-2027 full-time ON-CAMPUS study: NEVER mention COVID/pandemic/lockdowns and NEVER suggest Online/Distance degrees."
        exam_guard_str = f"Already completed valid exams ({completed_str}): NEVER advise preparing for, taking, or retaking them." if completed_str else ""
        rule = f"Reply with valid single-line JSON ONLY. Values must be plain natural English strings (NO raw arrays inside strings, NO brackets, NO emojis). {base_context_guard} {exam_guard_str}"
        if pillar == "matches":
            sys_p = f"Study-abroad admissions advisor. {rule} Keys: verdict (1 plain sentence summary), application_sequence (JSON array of 3 plain sentence strings), remediation_advice (1 plain sentence)."
            usr_p = f"{facts} Top choices: {f['top_unis_str']}."
            return sys_p, usr_p, 320
        if pillar == "swot":
            guard_clauses = [
                "NEVER output placeholder text like 'No specific weaknesses mentioned' or 'none mentioned'.",
                "NEVER write 'less competitive matches like Ambitious' — Ambitious matches are MORE selective reach targets.",
                "NEVER say 'seek guidance from an admissions consultant' or 'hire a consultant' (this note is FOR the counselor).",
                "Write natural, non-repetitive bullet points (do NOT repeat UG percentage in two strength bullets).",
                "Return exactly 3 distinct items in strengths, 2 in weaknesses, 2 in opportunities, 2 in risks, and 3 distinct concrete steps in next_steps."
            ]
            eff_ft = f.get("fulltime_months", f["work_exp"])
            if eff_ft < 12 and eff_ft > 0:
                guard_clauses.append(f"Full-time experience is {eff_ft} MONTHS (less than 1 year): ALWAYS write '{eff_ft} months', NEVER '{eff_ft} years'.")
            if f.get("is_internship_only") or eff_ft == 0:
                guard_clauses.append("Full-time job experience is 0 months (internship does NOT count as full-time job experience): NEVER claim 'relevant work experience' or 'professional work experience' in overview or strengths.")
            if is_school or track != "MBA" or eff_ft >= 24:
                guard_clauses.append("NEVER mention 'no work experience' or lacking work experience in weaknesses or risks.")
            elif track == "MBA" and eff_ft < 24:
                guard_clauses.append(f"For MBA targets with {eff_ft} months (<24m) full-time job exp, note full-time experience gap for traditional 2+ yr MBAs and suggest MiM/MEM/Direct-Entry MBA alternatives.")
            if f["active_backlogs"] == 0:
                guard_clauses.append("Active Backlogs is 0: NEVER claim student has active backlogs in weaknesses or risks.")
            if f["cleared_backlogs"] >= 3:
                guard_clauses.append(f"Student has {f['cleared_backlogs']} cleared backlogs: include backlog documentation/Attempt Certificate or strict-university restriction in weaknesses and next_steps.")
            if f["shortfall_inr"] <= 0:
                guard_clauses.append("Family budget covers Year-1 cost (0 shortfall): NEVER mention budget constraints or insufficient funds.")
            if not eng_done:
                guard_clauses.append("NO English test is completed yet: NEVER claim 'English proficiency', 'no language barriers', or 'language readiness' in strengths, opportunities, or overview.")
            if f.get("has_critical_gap"):
                guard_clauses.append(f"CRITICAL STUDY GAP: {f['eff_gap_years']:.1f}-year unexplained gap with {f['work_exp']} mo exp is a HIGH visa refusal risk — MUST be stated in weaknesses, risks, and next_steps; NEVER call the profile 'strong' or say matches 'need only one step'.")
            if f.get("bg_mismatch"):
                guard_clauses.append(f"BACKGROUND MISMATCH: student's stream ({f['qual_stream']}) does not match {f['target_course']} prerequisites — NEVER claim 'relevant coursework' or 'relevant background' in strengths.")
            if total_eligible > 0:
                guard_clauses.append(f"Student has {total_eligible} matched programs ({f['safe_cnt']} Safe, {f['mod_cnt']} Moderate, {f.get('ambitious_cnt', 0)} Ambitious, {f.get('boost_cnt', 0)} Needs 1 Step): NEVER claim 'no matches' or 'matches are not available'.")
            extra_rule = " ".join(guard_clauses)
            sys_p = f"Senior admissions counsellor writing concise profile notes for an education counselor. {rule} {extra_rule} Keys: overview (1 sentence), strengths (array of 3 distinct strings), weaknesses (array of 2 distinct strings), opportunities (array of 2 distinct strings), risks (array of 2 distinct strings), next_steps (array of 3 distinct concrete strings)."
            usr_p = f"{facts}"
            return sys_p, usr_p, 640
        if pillar == "finances":
            budget_l = f["budget_inr"] / 100000.0
            coa_l = f["total_coa_inr"] / 100000.0
            short_l = f["shortfall_inr"] / 100000.0
            sys_p = (
                f"Education finance advisor exclusively partnered with Loan Vidya. {rule} "
                f"ONLY reference university '{f['top_uni_name']}' ({f['top_country']}) and ONLY partner 'Loan Vidya' (NEVER invent other universities or banks like SBI/HDFC/Avanse/Prodigy). "
                f"Use plain Indian Lakhs (e.g. ₹{budget_l:.1f} Lakhs) and NEVER say 'shortfall of INR 0'. "
                f"Keys: feasibility_verdict (1 clear sentence comparing Budget ₹{budget_l:.1f} Lakhs vs Year-1 Cost ₹{coa_l:.1f} Lakhs for {f['top_uni_name']}), "
                f"loan_recommendation (1 sentence mentioning Loan Vidya only), "
                f"currency_risk (1 sentence referencing {f['top_country']} destination currency vs INR)."
            )
            usr_p = f"{facts} Top affordable match {f['top_uni_name']} ({f['top_country']}): Total ₹{coa_l:.1f} Lakhs, Shortfall ₹{short_l:.1f} Lakhs, Collateral: {f['has_collateral']}."
            return sys_p, usr_p, 280
        eng_rule = (
            f"English test is ALREADY COMPLETED ({f['ielts_str']}): NEVER advise taking or preparing for {', '.join(completed_list) or 'IELTS'}. "
            if eng_done
            else "Student needs English proficiency completion before unconditional admission. "
        )
        sys_p = f"Study-abroad visa & timeline specialist. {rule} {eng_rule}Keys: critical_path (1 sentence), bottleneck_stage (1 sentence), certification_readiness (1 sentence)."
        usr_p = f"{facts} Top country: {f['top_country']}, Target uni: {f['top_uni_name']}."
        return sys_p, usr_p, 260

    @staticmethod
    def _has_outdated_hallucination(text_lower: str) -> bool:
        outdated_terms = (
            "pandemic", "covid", "coronavirus", "lockdown",
            "online mba", "online degree", "online program", "online course",
            "distance learning", "distance education", "remote degree",
        )
        return any(term in text_lower for term in outdated_terms)

    @staticmethod
    def _mentions_completed_exam_prep(text_lower: str, completed_names: List[str]) -> bool:
        if not completed_names:
            return False
        prep_verbs = ("preparation", "prepare", "preparing", "prep ", "retake", "re-take", "take ", "complete ", "test readiness", "readiness")
        if not any(pv in text_lower for pv in prep_verbs):
            return False
        if any(name.lower() in text_lower for name in completed_names):
            return True
        eng_completed = any(n.upper() in {"IELTS", "TOEFL", "PTE", "DUOLINGO"} for n in completed_names)
        if eng_completed and any(gp in text_lower for gp in ("language proficiency", "english proficiency", "language test", "english test")):
            return True
        return False

    @staticmethod
    def _fix_work_duration_units(text: str, eff_ft: int, internship_mo: int, work_exp: int) -> str:
        """Prevents small LLMs from turning '8 months' into '8 years' when total experience is counted in months."""
        if not text:
            return text
        month_candidates = {m for m in (eff_ft, internship_mo, work_exp) if m > 0 and m < 24}
        max_real_yrs = max(0, work_exp // 12)

        def _repl(match: re.Match) -> str:
            num_str = match.group(1)
            unit_str = match.group(2)
            try:
                num_val = int(num_str)
            except Exception:
                return match.group(0)
            if num_val in month_candidates and num_val > max_real_yrs:
                return f"{num_str} month{'s' if num_val != 1 else ''}"
            return match.group(0) if unit_str else match.group(0)

        return re.sub(r"\b(\d+)\s*(?:\+\s*)?(years?|yrs?)\b", _repl, text, flags=re.IGNORECASE)

    @classmethod
    async def analyze_single_pillar(
        cls,
        student: Student,
        recommendations: List[Recommendation],
        pillar: str
    ) -> Dict[str, Any]:
        """Runs a fast, focused split micro-task for a single advisory pillar with strict factual consistency guards."""
        pillar_clean = pillar.lower().strip()
        f = cls._extract_facts(student, recommendations)
        is_school = f["track"] in {"CLASS_10", "PU_12"}
        is_mba = f["track"] == "MBA"
        completed_names = f.get("completed_exam_names") or []
        eng_done = bool(any(x in completed_names for x in ("IELTS", "TOEFL", "PTE", "DUOLINGO"))) or ("Pending" not in f["ielts_str"] and "Not Taken" not in f["ielts_str"] and "[EXPIRED]" not in f["ielts_str"])
        eff_ft = f.get("fulltime_months", f["work_exp"])
        no_fulltime_exp = (eff_ft == 0)
        fb = cls._deterministic_pillar_fallback(pillar_clean, student, f)
        sys_p, usr_p, max_tok = cls._build_split_prompt(pillar_clean, student, f)

        try:
            _, cfg_m = cls.get_config()
            eff_model = cls._cached_model or cfg_m
            pillar_timeout = 180.0 if cls.is_heavy_model(eff_model) else 60.0
            raw = await cls.generate(prompt=usr_p, system=sys_p, temperature=0.15, max_tokens=max_tok, format_json=True, timeout=pillar_timeout)
            parsed = cls._parse_json_safe(raw.get("response", ""))
            model_used = raw.get("model") or cls.get_config()[1]
            latency_ms = int(raw.get("total_duration", 0) / 1_000_000)

            payload = {}
            for k, default_val in fb.items():
                val = parsed.get(k)
                if isinstance(default_val, list):
                    if isinstance(val, list):
                        cleaned = [cls._clean_text_field(x) for x in val]
                        cleaned = [x for x in cleaned if x]
                    else:
                        single = cls._clean_text_field(val)
                        cleaned = [single] if single else []
                    # Hard factual guards across ALL list fields
                    in_mo = f.get("internship_months", 0)
                    tot_wk = f.get("work_exp", 0)
                    filtered = []
                    for item in cleaned:
                        item = cls._fix_work_duration_units(item, eff_ft, in_mo, tot_wk)
                        il = item.lower()
                        if cls._has_outdated_hallucination(il):
                            continue
                        if any(bad in il for bad in (
                            "no specific weakness", "no weakness", "none mentioned",
                            "less competitive matches", "needs 1 step matches are less",
                            "seek guidance from an admissions consultant", "admissions consultant",
                            "hire a consultant", "education consultant",
                            "next_steps", "memd"
                        )):
                            continue
                        if k == "strengths" and no_fulltime_exp and any(
                            pw in il for pw in ("relevant work experience", "professional work experience", "professional experience", "extensive work experience", "industry experience")
                        ):
                            continue
                        if k in {"strengths", "opportunities"} and not eng_done and any(
                            ep in il for ep in ("english proficiency", "no language barrier", "language barriers", "strong english", "valid english", "valid ielts", "ielts score", "language proficiency")
                        ):
                            continue
                        if k == "strengths" and f.get("bg_mismatch") and any(
                            bp in il for bp in ("relevant coursework", "relevant background", "relevant degree", "strong background in", "passionate about")
                        ):
                            continue
                        if k == "opportunities" and f.get("has_critical_gap") and any(
                            op in il for op in ("only one step", "needing only one step", "one step to be accepted", "strong direct")
                        ):
                            continue
                        if k == "strengths" and any(
                            nw in il for nw in ("pending test", "pending exam", "proficiency pending", "test pending", "not taken", "expired", "backlog", "shortfall", "deficit", "no full-time", "limited ")
                        ):
                            continue
                        if k in {"weaknesses", "risks"}:
                            if (is_school or not is_mba or eff_ft >= 24) and any(
                                bw in il for bw in ["work experience", "working experience", "job experience", "employment history", "professional experience"]
                            ):
                                continue
                            if f["active_backlogs"] == 0 and any(bw in il for bw in ["active backlog", "pending backlog", "unresolved backlog"]):
                                continue
                            if f["active_backlogs"] == 0 and f["cleared_backlogs"] == 0 and ("backlog" in il or "arrear" in il):
                                continue
                            if f["cleared_backlogs"] > 0 and any(
                                bw in il for bw in ("no cleared backlog", "0 cleared backlog", "zero backlog", "cleared backlogs are a requirement")
                            ):
                                continue
                            if f["shortfall_inr"] <= 0 and any(
                                bw in il for bw in ["budget constraint", "limited budget", "insufficient fund", "financial constraint", "funding shortfall"]
                            ):
                                continue
                            if eng_done and any(bw in il for bw in ["no ielts", "ielts pending", "take ielts", "missing english", "lack of english"]):
                                continue
                        if k in {"next_steps", "application_sequence"} and cls._mentions_completed_exam_prep(il, completed_names):
                            continue
                        filtered.append(item)
                    if pillar_clean == "swot" and isinstance(default_val, list):
                        target_len = len(default_val)
                        # Always force-include critical gap and background mismatch into weaknesses/risks
                        if k in {"weaknesses", "risks"}:
                            must_items = []
                            if f.get("has_critical_gap"):
                                gap_fb = next((x for x in default_val if "study gap" in x.lower()), None)
                                if gap_fb and not any("gap" in x.lower() for x in filtered):
                                    must_items.append(gap_fb)
                            if f.get("bg_mismatch"):
                                bg_fb = next((x for x in default_val if "background mismatch" in x.lower()), None)
                                if bg_fb and not any("mismatch" in x.lower() or "prerequisite" in x.lower() for x in filtered):
                                    must_items.append(bg_fb)
                            if must_items:
                                filtered = must_items + filtered
                        # Deduplicate similar topics before topping up from deterministic fallback
                        if k in {"weaknesses", "next_steps", "strengths", "risks"} and len(filtered) < target_len:
                            joined_existing = " | ".join(x.lower() for x in filtered)
                            for fb_item in default_val:
                                fbl = fb_item.lower()
                                if fbl in joined_existing:
                                    continue
                                if k == "strengths" and ("%" in fbl or "ug " in fbl) and ("%" in joined_existing or "ug " in joined_existing or "cgpa" in joined_existing or "academic" in joined_existing):
                                    continue
                                if k == "weaknesses" and "backlog" in fbl and "backlog" in joined_existing:
                                    continue
                                if k == "weaknesses" and "work experience" in fbl and "work experience" in joined_existing:
                                    continue
                                if k == "next_steps" and "attempt certificate" in fbl and ("attempt certificate" in joined_existing or "re-attempt marksheet" in joined_existing):
                                    continue
                                filtered.append(fb_item)
                                joined_existing += " | " + fbl
                                if len(filtered) >= target_len:
                                    break
                        payload[k] = filtered[:max(target_len, len(default_val))] if filtered else default_val
                    else:
                        payload[k] = filtered[:len(default_val) + 1] if filtered else default_val
                else:
                    s_val = cls._fix_work_duration_units(cls._clean_text_field(val), eff_ft, f.get("internship_months", 0), f.get("work_exp", 0))
                    sl = s_val.lower()
                    if cls._has_outdated_hallucination(sl):
                        s_val = default_val
                        sl = s_val.lower()
                    if pillar_clean == "swot" and k == "overview" and no_fulltime_exp and any(
                        pw in sl for pw in ("relevant work experience", "professional work experience", "professional experience", "extensive work experience")
                    ):
                        s_val = default_val
                        sl = s_val.lower()
                    competitor_banks = ("sbi", "hdfc", "credila", "avanse", "prodigy", "incred", "auxilo")
                    if pillar_clean == "finances":
                        if k == "feasibility_verdict":
                            u_stop = {"university", "college", "school", "institute", "business", "academy", "international", "global", "the", "and", "for"}
                            top_u_tokens = [w for w in re.findall(r"[a-z]{3,}", (f["top_uni_name"] or "").lower()) if w not in u_stop]
                            has_real_anchor = (
                                any(w in sl for w in top_u_tokens)
                                if top_u_tokens
                                else (f["top_country"].lower() in sl)
                            )
                            has_competitor = any(cb in sl for cb in competitor_banks)
                            if not s_val or not has_real_anchor or has_competitor:
                                s_val = default_val
                        elif k == "loan_recommendation":
                            if not s_val or ("loan vidya" not in sl) or any(cb in sl for cb in competitor_banks):
                                s_val = default_val
                        elif k == "currency_risk":
                            if not s_val or "currency, inr" in sl or ("inr" in sl and not any(fc in sl for fc in ("gbp", "eur", "usd", "cad", "aud", "aed", "exchange", "forex", "foreign"))):
                                s_val = default_val
                    elif pillar_clean == "roadmap":
                        if cls._mentions_completed_exam_prep(sl, completed_names) or (eng_done and any(phrase in sl for phrase in (
                            "ielts preparation", "prepare for ielts", "take ielts",
                            "complete ielts", "english test prep", "ielts test readiness", "ielts readiness"
                        ))):
                            s_val = default_val
                        elif f["active_backlogs"] == 0 and any(phrase in sl for phrase in ("clear active backlog", "pending backlog")):
                            s_val = default_val
                    elif pillar_clean == "matches" and (
                        (f["active_backlogs"] == 0 and "active backlog" in sl)
                        or cls._mentions_completed_exam_prep(sl, completed_names)
                    ):
                        s_val = default_val
                    payload[k] = s_val if s_val else default_val

            return {"status": "SUCCESS", "pillar": pillar_clean, "source_mode": "ai", "ai_model": model_used, "latency_ms": latency_ms, "data": payload}
        except Exception as err:
            print(f"[OLLAMA SPLIT ERROR] pillar={pillar_clean}: {err}", flush=True)
            return {"status": "FALLBACK", "pillar": pillar_clean, "source_mode": "fallback", "ai_model": "Verified Guidelines", "latency_ms": 5, "data": fb}

    @classmethod
    async def stream_four_pillar_analysis(
        cls,
        student: Student,
        recommendations: List[Recommendation]
    ):
        """
        Executes 4 lean, split AI micro-tasks sequentially with low memory footprint
        and progressive UI step events.
        """
        f = cls._extract_facts(student, recommendations)
        health = await cls.check_health()

        if health.get("status") != "online":
            yield {
                "event": "offline_fallback",
                "error": health.get("error") or "Ollama offline",
                "matches": cls._deterministic_pillar_fallback("matches", student, f),
                "swot": cls._deterministic_pillar_fallback("swot", student, f),
                "finances": cls._deterministic_pillar_fallback("finances", student, f),
                "roadmap": cls._deterministic_pillar_fallback("roadmap", student, f),
                "ai_model": "Verified Guidelines",
                "source_mode": "fallback",
            }
            return

        t_start = time.perf_counter()
        yield {"event": "step", "step": "ingest", "state": "active", "endpoint": health.get("endpoint"), "model": health.get("model")}

        # Yield background fee sync while interactive student analysis runs on Ollama
        cls._interactive_active += 1
        try:
            # Heavy 14B models (e.g. phi4:latest) run sequentially to avoid serial queue timeouts
            pillar_step = {"matches": "ingest", "swot": "matrix", "finances": "neural", "roadmap": "roadmap"}
            next_map = {"matches": "matrix", "swot": "neural", "finances": "roadmap", "roadmap": None}
            ep_val = health.get("endpoint") or ""
            run_sequential = cls.is_heavy_model(health.get("model")) or ("127.0.0.1" in ep_val or "localhost" in ep_val)
            results: Dict[str, Any] = {}
            model_used = health.get("model") or DEFAULT_AI_MODEL
            ai_ok_cnt = 0

            if run_sequential:
                for p in ("matches", "swot", "finances", "roadmap"):
                    res = await cls.analyze_single_pillar(student, recommendations, p)
                    results[p] = res["data"]
                    if res.get("source_mode") == "ai":
                        ai_ok_cnt += 1
                        model_used = res.get("ai_model") or model_used
                    yield {"event": "step", "step": pillar_step[p], "state": "done"}
                    if next_map[p]:
                        yield {"event": "step", "step": next_map[p], "state": "active"}
            else:
                async def _run_tagged(p: str):
                    r = await cls.analyze_single_pillar(student, recommendations, p)
                    return p, r

                tasks = [asyncio.create_task(_run_tagged(p)) for p in ("matches", "swot", "finances", "roadmap")]
                for fut in asyncio.as_completed(tasks):
                    p, res = await fut
                    results[p] = res["data"]
                    if res.get("source_mode") == "ai":
                        ai_ok_cnt += 1
                        model_used = res.get("ai_model") or model_used
                    yield {"event": "step", "step": pillar_step[p], "state": "done"}
                    if next_map[p] and next_map[p] not in [pillar_step[k] for k in results]:
                        yield {"event": "step", "step": next_map[p], "state": "active"}
            used_ai = ai_ok_cnt > 0
            if 0 < ai_ok_cnt < 4:
                model_used = f"{model_used} (partial {ai_ok_cnt}/4)"
        finally:
            cls._interactive_active = max(0, cls._interactive_active - 1)

        total_ms = int((time.perf_counter() - t_start) * 1000)
        yield {
            "event": "ready_to_save",
            "matches": results["matches"],
            "swot": results["swot"],
            "finances": results["finances"],
            "roadmap": results["roadmap"],
            "ai_model": model_used if used_ai else "Verified Guidelines",
            "source_mode": "ai" if used_ai else "fallback",
            "latency_ms": total_ms,
            "tokens": 0,
        }

    @classmethod
    async def generate_counsellor_assessment(
        cls,
        student: Student,
        recommendations: List[Recommendation]
    ) -> Dict[str, Any]:
        """Split-task compatibility wrapper for /assessment/generate-live endpoint."""
        t_start = time.perf_counter()
        cls._interactive_active += 1
        try:
            health = await cls.check_health()
            ep_val = health.get("endpoint") or ""
            run_sequential = cls.is_heavy_model(health.get("model")) or ("127.0.0.1" in ep_val or "localhost" in ep_val)
            if run_sequential:
                m_res = await cls.analyze_single_pillar(student, recommendations, "matches")
                s_res = await cls.analyze_single_pillar(student, recommendations, "swot")
                f_res = await cls.analyze_single_pillar(student, recommendations, "finances")
                r_res = await cls.analyze_single_pillar(student, recommendations, "roadmap")
            else:
                m_res, s_res, f_res, r_res = await asyncio.gather(
                    cls.analyze_single_pillar(student, recommendations, "matches"),
                    cls.analyze_single_pillar(student, recommendations, "swot"),
                    cls.analyze_single_pillar(student, recommendations, "finances"),
                    cls.analyze_single_pillar(student, recommendations, "roadmap"),
                )
        finally:
            cls._interactive_active = max(0, cls._interactive_active - 1)
        swot = s_res["data"]
        ai_ok_cnt = sum(1 for r in (m_res, s_res, f_res, r_res) if r.get("source_mode") == "ai")
        if ai_ok_cnt == 0:
            model_out = "Verified Guidelines"
        else:
            first_ai = next((r.get("ai_model") for r in (m_res, s_res, f_res, r_res) if r.get("source_mode") == "ai" and r.get("ai_model")), DEFAULT_AI_MODEL)
            model_out = first_ai if ai_ok_cnt == 4 else f"{first_ai} (partial {ai_ok_cnt}/4)"
        return {
            "success": True,
            "overview": swot.get("overview", ""),
            "strengths": swot.get("strengths", []),
            "weaknesses": swot.get("weaknesses", []),
            "opportunities": swot.get("opportunities", []),
            "risks": swot.get("risks", []),
            "next_steps": swot.get("next_steps", []),
            "university_matches_analysis": m_res["data"],
            "financial_analysis": f_res["data"],
            "roadmap_analysis": r_res["data"],
            "model_used": model_out,
            "total_duration_ms": int((time.perf_counter() - t_start) * 1000),
        }
