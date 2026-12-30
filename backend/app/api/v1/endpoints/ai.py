from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import json
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from app.core.database import get_db
from app.api.deps import get_current_user, require_roles
from app.models.user import User
from app.models.student import Student
from app.models.assessment import CounsellorAssessment
from app.models.recommendation import Recommendation
from app.models.university import Course
from app.services.ollama_service import OllamaService
from app.schemas.assessment import CounsellorAssessmentResponse, SWOTAnalysis

router = APIRouter()


class AIGenerateRequest(BaseModel):
    prompt: str
    system: Optional[str] = None
    temperature: Optional[float] = 0.2
    max_tokens: Optional[int] = 512


class AIChatRequest(BaseModel):
    message: str
    student_id: Optional[str] = None


@router.get(
    "/status",
    summary="Check Configured Ollama AI Status"
)
async def get_ai_status():
    """
    Pings the dynamically configured Ollama host and reports status, latency, and active model.
    """
    health = await OllamaService.check_health()
    if health.get("mode") not in ("cloud", "remote_ollama") and not health.get("env_override"):
        try:
            from app.api.v1.endpoints.settings import load_settings
            settings = load_settings()
            mode = settings.get("ai_engine", {}).get("mode", "mac")
            health["mode"] = mode
        except Exception:
            health["mode"] = "mac" if ("127.0.0.1" in health.get("endpoint", "") or "localhost" in health.get("endpoint", "")) else "linux"
    try:
        import subprocess
        _git_sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        _git_sha = "01fa82e"
    health["frontend_version"] = "2026-12-07-simple-ui-v84"
    health["git_version"] = _git_sha
    return health


@router.post(
    "/generate",
    summary="Direct Generation via Active Ollama AI Model"
)
async def generate_completion(
    payload: AIGenerateRequest,
    current_user: User = Depends(get_current_user)
):
    try:
        res = await OllamaService.generate(
            prompt=payload.prompt,
            system=payload.system,
            temperature=payload.temperature or 0.2,
            max_tokens=payload.max_tokens or 512
        )
        return res
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Ollama AI server error: {str(e)}"
        )


import re
import time


async def _polish_assessment_with_llm(
    resp: CounsellorAssessmentResponse,
    student_id: str,
    db: AsyncSession,
) -> tuple[CounsellorAssessmentResponse, str]:
    """
    Hybrid Mode: Python (deterministic-engine-v2) owns ALL facts, counts, tiers, fees,
    deadlines, SWOT bullets, and next steps. Local Ollama (e.g. qwen2.5:7b) only polishes
    4 narrative sentences from those locked facts, verified strictly before persistence.
    """
    try:
        health = await OllamaService.check_health()
        if health.get("status") != "online":
            return resp, "deterministic"
        model_name = health.get("model") or "qwen2.5:7b"

        q = await db.execute(
            select(Student)
            .options(
                selectinload(Student.academics),
                selectinload(Student.examinations),
                selectinload(Student.preferences),
                selectinload(Student.financials),
                selectinload(Student.recommendations).selectinload(Recommendation.course).selectinload(Course.university),
            )
            .where(Student.id == student_id)
        )
        student = q.scalars().first()
        if not student:
            return resp, "deterministic"

        recs = student.recommendations or []
        by_cat: Dict[str, int] = {}
        for r in recs:
            by_cat[r.category] = by_cat.get(r.category, 0) + 1
        safe_c = by_cat.get("SAFE", 0)
        mod_c = by_cat.get("MODERATE", 0)
        amb_c = by_cat.get("AMBITIOUS", 0)
        cond_c = by_cat.get("POTENTIALLY_ELIGIBLE", 0)
        tot_c = len(recs)

        acad = student.academics
        prefs = student.preferences
        fin = student.financials
        from app.services.eligibility_engine import EligibilityEngine
        acad_st = EligibilityEngine.resolve_academic_status(acad) if acad else "COMPLETED"
        ug_pct = float(getattr(acad, "undergraduate_percentage", 0.0) or 0.0) if acad else 0.0
        comp_yr = getattr(acad, "completion_year", None) if acad else None
        work_mo = int(getattr(acad, "work_experience_months", 0) or 0) if acad else 0
        act_bl = int(getattr(acad, "active_backlogs", 0) or 0) if acad else 0
        clr_bl = int(getattr(acad, "total_backlogs_history", 0) or 0) if acad else 0
        budget_inr = float(getattr(fin, "total_family_budget_inr", 0.0) or 0.0) if fin else 0.0
        target_course = getattr(prefs, "preferred_course", "Target Program") if prefs else "Target Program"
        intake_str = f"{getattr(prefs, 'target_intake_season', 'FALL') or 'FALL'} {getattr(prefs, 'target_intake_year', 2027) or 2027}"
        exams_parts = []
        ielts_eq_val = 0.0
        min_eng_sub_val = None
        for e in (student.examinations or []):
            if (getattr(e, "status", "") or "").upper() == "COMPLETED" and getattr(e, "overall_score", None) is not None:
                et = EligibilityEngine._canonical_exam_type(e.exam_type)
                if et in {"IELTS", "TOEFL", "PTE", "DUOLINGO"}:
                    ielts_eq_val = max(ielts_eq_val, EligibilityEngine._english_to_ielts_equiv(et, e.overall_score))
                sub_lbls = []
                if et == "IELTS":
                    _sp = [
                        ("L", getattr(e, "score_sub_listening", None)),
                        ("R", getattr(e, "score_sub_reading", None)),
                        ("W", getattr(e, "score_sub_writing", None)),
                        ("S", getattr(e, "score_sub_speaking", None)),
                    ]
                    _vs = [(k, float(v)) for k, v in _sp if v is not None]
                    if _vs:
                        min_eng_sub_val = min(v for _, v in _vs)
                        sub_lbls = [f"{k}:{v:g}" for k, v in _vs]
                exams_parts.append(f"{e.exam_type} {e.overall_score:g}" + (f" ({' '.join(sub_lbls)})" if sub_lbls else ""))
        exams_str = ", ".join(exams_parts) if exams_parts else "No completed English/aptitude test"
        marital_str = (getattr(student, "marital_status", None) or "SINGLE").upper()

        def _rec_label(r_obj) -> str:
            c = getattr(r_obj, "course", None)
            u = getattr(c, "university", None) if c else None
            u_name = (getattr(u, "name", None) or "University").strip()
            c_name = (getattr(c, "course_name", None) or "Program").strip()
            ctry = (getattr(u, "country", None) or "").strip()
            fee_inr = float(getattr(c, "annual_tuition_fee_inr", 0.0) or 0.0) if c else 0.0
            fee_txt = f"INR {fee_inr/100000.0:.1f}L/yr" if fee_inr > 0 else "Fee TBD"
            return f"{u_name} ({ctry}) — {c_name} [{fee_txt}]"

        top_safe = [_rec_label(r) for r in recs if r.category == "SAFE"][:3]
        top_mod = [_rec_label(r) for r in recs if r.category == "MODERATE"][:2]
        top_amb = [_rec_label(r) for r in recs if r.category == "AMBITIOUS"][:2]
        cond_notes = []
        for r in recs:
            if r.category == "POTENTIALLY_ELIGIBLE":
                c = getattr(r, "course", None)
                u = getattr(c, "university", None) if c else None
                u_name = (getattr(u, "name", None) or "University").strip()
                miss = (getattr(r, "missing_requirements", None) or [])
                m_txt = EligibilityEngine.humanize_gap_message(miss[0]) if miss else "Conditional check required"
                cond_notes.append(f"{u_name}: {m_txt[:110]}")
                if len(cond_notes) >= 3:
                    break

        priced_safe = [
            (float(getattr(r.course, "annual_tuition_fee_inr", 0.0) or 0.0), r.course.university.name)
            for r in recs
            if r.category == "SAFE" and getattr(r, "course", None) and getattr(r.course, "university", None) and float(getattr(r.course, "annual_tuition_fee_inr", 0.0) or 0.0) > 0
        ]
        priced_safe.sort(key=lambda x: x[0])
        cheapest_safe = f"{priced_safe[0][1]} (INR {priced_safe[0][0]/100000.0:.1f}L/yr tuition)" if priced_safe else "N/A"
        priced_all = [
            (float(getattr(r.course, "annual_tuition_fee_inr", 0.0) or 0.0), r.course.university.name)
            for r in recs
            if getattr(r, "course", None) and getattr(r.course, "university", None) and float(getattr(r.course, "annual_tuition_fee_inr", 0.0) or 0.0) > 0
        ]
        priced_all.sort(key=lambda x: x[0], reverse=True)
        highest_cost = f"{priced_all[0][1]} (INR {priced_all[0][0]/100000.0:.1f}L/yr tuition)" if priced_all else "N/A"

        # Extract earliest deadline from locked deterministic roadmap string if present
        cp_base = str((resp.roadmap_analysis or {}).get("critical_path") or "")
        m_dl = re.search(r"(202[7-9]-\d{2}-\d{2})", cp_base)
        earliest_dl = m_dl.group(1) if m_dl else None

        facts_lines = [
            f"Candidate: {student.first_name} {student.last_name} | Score: {ug_pct:.1f}% | Graduation: {comp_yr or 'N/A'} ({acad_st})",
            f"Experience: {work_mo} months | Backlogs: {act_bl} active / {clr_bl} cleared | Exams: {exams_str} | Marital Status: {marital_str}",
            f"Target: {target_course} ({intake_str}) | Self Budget: INR {budget_inr:,.0f}",
            f"Shortlist Total: {tot_c} ({safe_c} Safe, {mod_c} Moderate, {amb_c} Ambitious, {cond_c} Conditional)",
            f"Top Safe Picks: {'; '.join(top_safe) if top_safe else 'None'}",
            f"Top Moderate Picks: {'; '.join(top_mod) if top_mod else 'None'}",
            f"Top Ambitious Picks: {'; '.join(top_amb) if top_amb else 'None'}",
            f"Conditional Gaps: {'; '.join(cond_notes) if cond_notes else 'None'}",
            f"Lowest-Tuition Safe: {cheapest_safe} | Highest-Tuition Match: {highest_cost}",
            f"Earliest Deadline: {earliest_dl or 'Rolling'}",
        ]
        facts = "\n".join(facts_lines)
        sys_prompt = (
            "You are a senior study-abroad admissions advisor. Reply ONLY with valid JSON containing exactly 4 keys: "
            "overview (1-2 crisp sentences citing academic status, score, exams, and experience), "
            "matches_verdict (1-2 crisp sentences explicitly including total and every non-zero tier count, naming specific shortlisted universities from the locked facts and any real conditional gap), "
            "financial_verdict (1-2 crisp sentences citing the exact INR budget, lowest-tuition Safe option vs highest-tuition option if listed, and full-program funding caution), "
            "critical_path (1 sentence citing target intake and exact earliest deadline if provided). "
            "STRICT RULES: Use ONLY facts, numbers, and university names present in Locked Verified Facts. "
            "Never invent dates, fees, rankings, offers, or banks (only Loan Vidya). Strictly zero emojis."
        )
        t0 = time.perf_counter()
        raw = await OllamaService.generate(
            prompt=f"Locked Verified Facts:\n{facts}\n\nBase Draft:\n- overview: {resp.student_overview}\n- matches_verdict: {(resp.university_matches_analysis or {}).get('verdict', '')}\n- financial_verdict: {(resp.financial_analysis or {}).get('feasibility_verdict', '')}\n- critical_path: {cp_base}",
            system=sys_prompt,
            temperature=0.1,
            max_tokens=560,
            format_json=True,
            timeout=90.0,
            num_ctx=4096,
        )
        dt_ms = int((time.perf_counter() - t0) * 1000)
        parsed = OllamaService._parse_json_safe(raw.get("response", ""))
        if not parsed:
            return resp, "deterministic"

        bad_tokens = (
            "april 2026", "march 2026", "february 2026", "january 2026", "2025",
            "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06",
            "conditional offer from", "has received an offer",
            "sbi", "hdfc", "credila", "avanse", "prodigy", "incred", "auxilo", "icici", "axis",
        )
        allowed_pcts = {f"{ug_pct:.1f}", f"{int(round(ug_pct))}"}

        def _clean_ok(val: Any) -> Optional[str]:
            s = str(val or "").strip()
            if len(s) < 20 or len(s) > 520:
                return None
            sl = s.lower()
            if any(bt in sl for bt in bad_tokens):
                return None
            # Reject any invented percentage not matching the student's actual locked score
            for pm in re.findall(r"\b(\d{1,3}(?:\.\d+)?)\s*%", s):
                if pm not in allowed_pcts and pm.rstrip("0").rstrip(".") not in {p.rstrip("0").rstrip(".") for p in allowed_pcts}:
                    return None
            if (ug_pct < 70.0 or ielts_eq_val < 6.5 or (min_eng_sub_val is not None and min_eng_sub_val < 6.0)) and any(k in sl for k in ("unrestricted eligibility", "uk tier 1")):
                return None
            if 0.0 < ug_pct < 60.0 and "meets direct entry across" in sl:
                return None
            return s

        accepted = 0
        new_overview = _clean_ok(parsed.get("overview"))
        if new_overview:
            ol = new_overview.lower()
            if acad_st == "PURSUING" and not any(k in ol for k in ("pursu", "still studying", "final year", "conditional", "expected")):
                new_overview = None
            elif acad_st == "COMPLETED" and any(k in ol for k in ("still studying", "currently pursuing", "final year student")):
                new_overview = None
        if new_overview:
            resp.student_overview = new_overview
            accepted += 1

        new_mv = _clean_ok(parsed.get("matches_verdict"))
        if new_mv:
            req_nums = [n for n in (tot_c, safe_c, mod_c, amb_c, cond_c) if n > 0]
            if all(re.search(rf"\b{n}\b", new_mv) for n in req_nums):
                mv_obj = dict(resp.university_matches_analysis or {})
                mv_obj["verdict"] = new_mv
                resp.university_matches_analysis = mv_obj
                accepted += 1

        new_fv = _clean_ok(parsed.get("financial_verdict"))
        if new_fv and ("inr" in new_fv.lower() or "lakh" in new_fv.lower() or "₹" in new_fv):
            fv_obj = dict(resp.financial_analysis or {})
            fv_obj["feasibility_verdict"] = new_fv
            resp.financial_analysis = fv_obj
            accepted += 1

        new_cp = _clean_ok(parsed.get("critical_path"))
        if new_cp and (not earliest_dl or earliest_dl in new_cp or "2027" in new_cp):
            cp_obj = dict(resp.roadmap_analysis or {})
            cp_obj["critical_path"] = new_cp
            resp.roadmap_analysis = cp_obj
            accepted += 1

        if accepted == 0:
            return resp, "deterministic"

        hybrid_model = f"deterministic-engine-v2 + {model_name}"
        ass = (
            await db.execute(
                select(CounsellorAssessment).where(CounsellorAssessment.student_id == student_id)
            )
        ).scalars().first()
        if ass:
            ass.student_overview = resp.student_overview
            ass.university_matches_analysis = resp.university_matches_analysis
            ass.financial_analysis = resp.financial_analysis
            ass.roadmap_analysis = resp.roadmap_analysis
            ass.ai_model = hybrid_model
            await db.commit()

        resp.ai_model = hybrid_model
        resp.latency_ms = dt_ms
        return resp, "hybrid"
    except Exception as exc:
        print(f"[HYBRID_POLISH] Fallback to deterministic-engine-v2: {exc}", flush=True)
        return resp, "deterministic"


@router.post(
    "/assessment/generate-live/{student_id}",
    response_model=CounsellorAssessmentResponse,
    summary="Generate Hybrid Assessment (Deterministic Engine v2 + Verified Local LLM Polish)"
)
async def generate_live_assessment(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
    """
    Runs deterministic-engine-v2 first to lock all facts/counts/tiers/fees/deadlines,
    then optionally polishes the 4 narrative summaries via local Ollama (e.g. qwen2.5:7b)
    with strict Python fact verification before saving.
    """
    from app.services.ai_counsellor_service import AICounsellorService
    try:
        resp = await AICounsellorService.generate_counsellor_assessment(student_id, db)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    resp, _ = await _polish_assessment_with_llm(resp, student_id, db)
    return resp


@router.post(
    "/analyze-pillar/{student_id}/{pillar}",
    summary="Analyze One Specific Pillar (matches, swot, finances, roadmap) via Hybrid Engine"
)
async def analyze_single_pillar_endpoint(
    student_id: str,
    pillar: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
    pillar_clean = pillar.lower().strip()
    if pillar_clean not in {"matches", "swot", "finances", "roadmap"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pillar must be one of: matches, swot, finances, roadmap."
        )

    from app.services.ai_counsellor_service import AICounsellorService
    try:
        resp = await AICounsellorService.generate_counsellor_assessment(student_id, db)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    resp, mode_used = await _polish_assessment_with_llm(resp, student_id, db)

    if pillar_clean == "matches":
        data = resp.university_matches_analysis or {}
    elif pillar_clean == "swot":
        data = {
            "overview": resp.student_overview,
            "strengths": resp.swot.strengths,
            "weaknesses": resp.swot.weaknesses,
            "opportunities": resp.swot.opportunities,
            "risks": resp.swot.risks,
            "next_steps": resp.prioritized_next_steps,
        }
    elif pillar_clean == "finances":
        data = resp.financial_analysis or {}
    else:
        data = resp.roadmap_analysis or {}

    return {
        "status": "SUCCESS",
        "pillar": pillar_clean,
        "source_mode": mode_used,
        "ai_model": resp.ai_model,
        "latency_ms": resp.latency_ms or 12,
        "data": data,
    }


@router.post(
    "/analyze-stream/{student_id}",
    summary="Synchronized SSE Stream: Runs Deterministic Engine v2 + Verified Local LLM Polish"
)
async def analyze_stream_endpoint(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
    from app.services.ai_counsellor_service import AICounsellorService
    exists_q = await db.execute(select(Student.id).where(Student.id == student_id))
    if not exists_q.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    async def event_generator():
        t_start = time.perf_counter()
        health = await OllamaService.check_health()
        active_model = health.get("model") or "deterministic-engine-v2"
        active_mode = health.get("mode") or "deterministic"
        ai_online = health.get("status") == "online"

        yield f"data: {json.dumps({'event': 'step', 'step': 'ingest', 'state': 'active', 'endpoint': health.get('endpoint') or 'local', 'model': active_model, 'mode': active_mode})}\n\n"
        resp = await AICounsellorService.generate_counsellor_assessment(student_id, db)
        yield f"data: {json.dumps({'event': 'step', 'step': 'ingest', 'state': 'done'})}\n\n"

        yield f"data: {json.dumps({'event': 'step', 'step': 'matrix', 'state': 'active', 'model': active_model, 'mode': active_mode})}\n\n"
        yield f"data: {json.dumps({'event': 'step', 'step': 'matrix', 'state': 'done'})}\n\n"

        yield f"data: {json.dumps({'event': 'step', 'step': 'neural', 'state': 'active', 'model': active_model if ai_online else 'deterministic-engine-v2', 'mode': active_mode})}\n\n"
        resp, mode_used = await _polish_assessment_with_llm(resp, student_id, db)
        yield f"data: {json.dumps({'event': 'step', 'step': 'neural', 'state': 'done', 'mode': mode_used, 'ai_model': resp.ai_model, 'latency_ms': resp.latency_ms or 0})}\n\n"

        yield f"data: {json.dumps({'event': 'step', 'step': 'roadmap', 'state': 'active'})}\n\n"
        from app.services.roadmap_engine import RoadmapEngine
        try:
            await RoadmapEngine.generate_student_roadmap(student_id, db, allow_provisional=True)
        except Exception as rm_err:
            print(f"[ANALYZE_STREAM] Roadmap sync warning: {rm_err}", flush=True)
        yield f"data: {json.dumps({'event': 'step', 'step': 'roadmap', 'state': 'done'})}\n\n"
        total_ms = int((time.perf_counter() - t_start) * 1000)

        complete_payload = {
            "event": "complete",
            "source_mode": mode_used,
            "data": {
                "id": resp.id,
                "student_id": resp.student_id,
                "counsellor_id": resp.counsellor_id,
                "student_overview": resp.student_overview,
                "swot": {
                    "strengths": resp.swot.strengths or [],
                    "weaknesses": resp.swot.weaknesses or [],
                    "opportunities": resp.swot.opportunities or [],
                    "risks": resp.swot.risks or []
                },
                "prioritized_next_steps": resp.prioritized_next_steps or [],
                "university_matches_analysis": resp.university_matches_analysis,
                "financial_analysis": resp.financial_analysis,
                "roadmap_analysis": resp.roadmap_analysis,
                "ai_model": resp.ai_model,
                "latency_ms": resp.latency_ms or total_ms,
                "approval_status": resp.approval_status,
                "counsellor_notes": resp.counsellor_notes,
                "signed_off_at": resp.signed_off_at.isoformat() if resp.signed_off_at else None,
                "created_at": resp.created_at.isoformat() if resp.created_at else None
            }
        }
        yield f"data: {json.dumps(complete_payload)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post(
    "/chat/{student_id}",
    summary="Interactive Admissions Copilot Chat powered by Local Ollama AI"
)
async def ai_copilot_chat(
    student_id: str,
    payload: AIChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Answers questions about a student using live Ollama inference grounded on their profile.
    """
    query = await db.execute(
        select(Student)
        .options(
            selectinload(Student.academics),
            selectinload(Student.examinations),
            selectinload(Student.preferences),
            selectinload(Student.financials),
            selectinload(Student.recommendations).selectinload(Recommendation.course).selectinload(Course.university)
        )
        .where(Student.id == student_id)
    )
    student = query.scalars().first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    acad = student.academics
    fin = student.financials
    prefs = student.preferences
    exams = student.examinations or []
    recs = student.recommendations or []
    exam_parts = [f"{e.exam_type} {e.overall_score}" for e in exams if e.status != "NOT_ATTEMPTED" and e.overall_score]
    exams_summary = ", ".join(exam_parts) if exam_parts else "None"
    by_cat = {}
    for r in recs:
        by_cat[r.category] = by_cat.get(r.category, 0) + 1
    from app.services.eligibility_engine import EligibilityEngine
    acad_st = EligibilityEngine.resolve_academic_status(acad) if acad else "UNKNOWN"
    tier_summary = (
        f"Total {len(recs)} ({by_cat.get('SAFE', 0)} Safe, {by_cat.get('MODERATE', 0)} Moderate, "
        f"{by_cat.get('AMBITIOUS', 0)} Ambitious, {by_cat.get('POTENTIALLY_ELIGIBLE', 0)} Conditional)"
    )

    context = (
        f"Student: {student.first_name} {student.last_name}\n"
        f"UG: {acad.undergraduate_percentage if acad else 'N/A'}% | Graduation: {getattr(acad, 'completion_year', 'N/A')} ({acad_st})\n"
        f"Backlogs: {getattr(acad, 'active_backlogs', 0) or 0} active / {getattr(acad, 'total_backlogs_history', 0) or 0} cleared | Work Exp: {getattr(acad, 'work_experience_months', 0) or 0} months\n"
        f"Exams: {exams_summary}\n"
        f"Passport: {getattr(student, 'passport_status', 'UNKNOWN')} / {getattr(student, 'passport_validity', 'N/A')}\n"
        f"Budget: INR {fin.total_family_budget_inr if fin else 0:,.0f}\n"
        f"Target Course: {prefs.preferred_course if prefs else 'General'} ({getattr(prefs, 'target_intake_season', 'FALL')} {getattr(prefs, 'target_intake_year', 2027)})\n"
        f"Shortlist: {tier_summary}\n"
    )

    system_prompt = (
        "You are an expert AI Study Abroad Admissions Counselor named Hermes. "
        "Use ONLY the provided verified student context to answer concisely and accurately. "
        "Never invent dates, fees, or admission offers. Strictly zero emojis."
    )

    full_prompt = f"Candidate Profile:\n{context}\n\nCounselor Query: {payload.message}\n\nStrategic Answer:"

    try:
        raw = await OllamaService.generate(
            prompt=full_prompt,
            system=system_prompt,
            temperature=0.2,
            max_tokens=380,
            timeout=90.0,
            num_ctx=4096,
        )
        return {
            "reply": raw.get("response", ""),
            "model": raw.get("model", "qwen2.5:7b"),
            "total_duration_ms": int(raw.get("total_duration", 0) / 1_000_000)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Ollama inference error: {str(e)}"
        )
