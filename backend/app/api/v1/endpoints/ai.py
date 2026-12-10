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
    health["frontend_version"] = "2026-12-07-simple-ui-v83"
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


@router.post(
    "/assessment/generate-live/{student_id}",
    response_model=CounsellorAssessmentResponse,
    summary="Generate Live AI Assessment via Active Ollama Model"
)
async def generate_live_assessment(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
    """
    Performs split 4-pillar AI synthesis of student profile using the configured Ollama model.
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

    recs = student.recommendations or []
    print(f"[GENERATE_LIVE] Initiating 4-pillar AI assessment for student {student_id} ({student.first_name} {student.last_name})...", flush=True)
    try:
        ai_result = await OllamaService.generate_counsellor_assessment(student, recs)
    except Exception as e:
        print(f"[GENERATE_LIVE] Exception in OllamaService: {e}", flush=True)
        ai_result = {"success": False, "error": str(e)}

    print(f"[GENERATE_LIVE] OllamaService result: success={ai_result.get('success')}, model={ai_result.get('model_used')}, latency={ai_result.get('total_duration_ms')}ms, error={ai_result.get('error')}", flush=True)

    if not ai_result.get("success"):
        # Graceful fallback to verified fiduciary benchmarks so UI never crashes with 502
        print(f"[GENERATE_LIVE] Falling back to fiduciary benchmark rules due to: {ai_result.get('error')}", flush=True)
        from app.services.ai_counsellor_service import AICounsellorService
        return await AICounsellorService.generate_counsellor_assessment(student_id, db)

    # Upsert CounsellorAssessment
    ass_query = await db.execute(
        select(CounsellorAssessment).where(CounsellorAssessment.student_id == student.id)
    )
    assessment = ass_query.scalars().first()
    overview = ai_result.get("overview") or "Synthesized by Local AI Advisory Engine."
    strengths = ai_result.get("strengths") or []
    weaknesses = ai_result.get("weaknesses") or []
    opportunities = ai_result.get("opportunities") or []
    risks = ai_result.get("risks") or []
    next_steps = ai_result.get("next_steps") or []

    if not assessment:
        assessment = CounsellorAssessment(
            student_id=student.id,
            student_overview=overview,
            strengths_analysis=strengths,
            weaknesses_analysis=weaknesses,
            opportunities_analysis=opportunities,
            risks_analysis=risks,
            counsellor_next_steps=next_steps,
            university_matches_analysis=ai_result.get("university_matches_analysis"),
            financial_analysis=ai_result.get("financial_analysis"),
            roadmap_analysis=ai_result.get("roadmap_analysis"),
            ai_model=ai_result.get("model_used") or "qwen2.5:3b",
            approval_status="PENDING_REVIEW"
        )
        db.add(assessment)
    else:
        assessment.student_overview = overview
        assessment.strengths_analysis = strengths
        assessment.weaknesses_analysis = weaknesses
        assessment.opportunities_analysis = opportunities
        assessment.risks_analysis = risks
        assessment.counsellor_next_steps = next_steps
        assessment.university_matches_analysis = ai_result.get("university_matches_analysis")
        assessment.financial_analysis = ai_result.get("financial_analysis")
        assessment.roadmap_analysis = ai_result.get("roadmap_analysis")
        assessment.ai_model = ai_result.get("model_used") or "qwen2.5:3b"

    await db.commit()
    await db.refresh(assessment)

    swot = SWOTAnalysis(
        strengths=assessment.strengths_analysis or [],
        weaknesses=assessment.weaknesses_analysis or [],
        opportunities=assessment.opportunities_analysis or [],
        risks=assessment.risks_analysis or []
    )

    return CounsellorAssessmentResponse(
        id=assessment.id,
        student_id=assessment.student_id,
        counsellor_id=assessment.counsellor_id,
        student_overview=assessment.student_overview,
        swot=swot,
        prioritized_next_steps=assessment.counsellor_next_steps or [],
        university_matches_analysis=assessment.university_matches_analysis,
        financial_analysis=assessment.financial_analysis,
        roadmap_analysis=assessment.roadmap_analysis,
        ai_model=assessment.ai_model or "qwen2.5:3b",
        latency_ms=ai_result.get("total_duration_ms"),
        approval_status=assessment.approval_status,
        counsellor_notes=assessment.counsellor_notes,
        signed_off_at=assessment.signed_off_at,
        created_at=assessment.created_at
    )


@router.post(
    "/analyze-pillar/{student_id}/{pillar}",
    summary="Analyze One Specific Pillar (matches, swot, finances, roadmap) with Live AI"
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

    recs = student.recommendations or []
    result = await OllamaService.analyze_single_pillar(student, recs, pillar_clean)
    payload = result.get("data") or {}
    model_used = result.get("ai_model") or "Verified Guidelines"

    # Persist into CounsellorAssessment so all 4 pillars remain saved across reloads
    ass_query = await db.execute(
        select(CounsellorAssessment).where(CounsellorAssessment.student_id == student.id)
    )
    assessment = ass_query.scalars().first()
    if not assessment:
        assessment = CounsellorAssessment(
            student_id=student.id,
            student_overview=f"{student.first_name} {student.last_name} evaluation initialized.",
            strengths_analysis=[],
            weaknesses_analysis=[],
            opportunities_analysis=[],
            risks_analysis=[],
            counsellor_next_steps=[],
            ai_model=model_used,
            approval_status="PENDING_REVIEW"
        )
        db.add(assessment)

    if pillar_clean == "matches":
        assessment.university_matches_analysis = payload
    elif pillar_clean == "swot":
        assessment.student_overview = payload.get("overview") or assessment.student_overview
        assessment.strengths_analysis = payload.get("strengths") or []
        assessment.weaknesses_analysis = payload.get("weaknesses") or []
        assessment.opportunities_analysis = payload.get("opportunities") or []
        assessment.risks_analysis = payload.get("risks") or []
        assessment.counsellor_next_steps = payload.get("next_steps") or []
    elif pillar_clean == "finances":
        assessment.financial_analysis = payload
    elif pillar_clean == "roadmap":
        assessment.roadmap_analysis = payload

    if result.get("source_mode") == "ai" or not assessment.ai_model:
        assessment.ai_model = model_used

    await db.commit()
    return result


@router.post(
    "/analyze-stream/{student_id}",
    summary="Synchronized SSE Stream: Analyzes all 4 pillars in 1 Ollama pass and completes ONLY when AI finishes"
)
async def analyze_stream_endpoint(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("COUNSELLOR", "ADMIN", "ADVISOR"))
):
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

    recs = student.recommendations or []

    async def event_generator():
        async for ev in OllamaService.stream_four_pillar_analysis(student, recs):
            ev_name = ev.get("event")
            if ev_name in {"ready_to_save", "offline_fallback"}:
                m_out = ev["matches"]
                s_out = ev["swot"]
                f_out = ev["finances"]
                r_out = ev["roadmap"]
                model_used = ev["ai_model"]

                ass_query = await db.execute(
                    select(CounsellorAssessment).where(CounsellorAssessment.student_id == student.id)
                )
                assessment = ass_query.scalars().first()
                if not assessment:
                    assessment = CounsellorAssessment(
                        student_id=student.id,
                        student_overview=s_out.get("overview") or f"{student.first_name} {student.last_name} assessment.",
                        strengths_analysis=s_out.get("strengths") or [],
                        weaknesses_analysis=s_out.get("weaknesses") or [],
                        opportunities_analysis=s_out.get("opportunities") or [],
                        risks_analysis=s_out.get("risks") or [],
                        counsellor_next_steps=s_out.get("next_steps") or [],
                        university_matches_analysis=m_out,
                        financial_analysis=f_out,
                        roadmap_analysis=r_out,
                        ai_model=model_used,
                        approval_status="PENDING_REVIEW"
                    )
                    db.add(assessment)
                else:
                    assessment.student_overview = s_out.get("overview") or assessment.student_overview
                    assessment.strengths_analysis = s_out.get("strengths") or []
                    assessment.weaknesses_analysis = s_out.get("weaknesses") or []
                    assessment.opportunities_analysis = s_out.get("opportunities") or []
                    assessment.risks_analysis = s_out.get("risks") or []
                    assessment.counsellor_next_steps = s_out.get("next_steps") or []
                    assessment.university_matches_analysis = m_out
                    assessment.financial_analysis = f_out
                    assessment.roadmap_analysis = r_out
                    assessment.ai_model = model_used

                await db.commit()
                await db.refresh(assessment)

                complete_payload = {
                    "event": "complete",
                    "source_mode": ev.get("source_mode", "ai"),
                    "data": {
                        "id": assessment.id,
                        "student_id": assessment.student_id,
                        "counsellor_id": assessment.counsellor_id,
                        "student_overview": assessment.student_overview,
                        "swot": {
                            "strengths": assessment.strengths_analysis or [],
                            "weaknesses": assessment.weaknesses_analysis or [],
                            "opportunities": assessment.opportunities_analysis or [],
                            "risks": assessment.risks_analysis or []
                        },
                        "prioritized_next_steps": assessment.counsellor_next_steps or [],
                        "university_matches_analysis": assessment.university_matches_analysis,
                        "financial_analysis": assessment.financial_analysis,
                        "roadmap_analysis": assessment.roadmap_analysis,
                        "ai_model": assessment.ai_model,
                        "latency_ms": ev.get("latency_ms", 0),
                        "approval_status": assessment.approval_status,
                        "counsellor_notes": assessment.counsellor_notes,
                        "signed_off_at": assessment.signed_off_at.isoformat() if assessment.signed_off_at else None,
                        "created_at": assessment.created_at.isoformat() if assessment.created_at else None
                    }
                }
                yield f"data: {json.dumps(complete_payload)}\n\n"
            else:
                yield f"data: {json.dumps(ev)}\n\n"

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
    exams = student.examinations or []
    exam_parts = [f"{e.exam_type} {e.overall_score}" for e in exams if e.status != "NOT_ATTEMPTED" and e.overall_score]
    exams_summary = ", ".join(exam_parts) if exam_parts else "None"

    context = (
        f"Student: {student.first_name} {student.last_name}\n"
        f"UG: {acad.undergraduate_percentage if acad else 70.0}%\n"
        f"Exams: {exams_summary}\n"
        f"Passport: {getattr(student, 'passport_status', 'UNKNOWN')} / {getattr(student, 'passport_validity', 'N/A')}\n"
        f"Budget: ₹{fin.total_family_budget_inr if fin else 0:,.0f}\n"
        f"Target Course: {student.preferences.preferred_course if student.preferences else 'General'}\n"
    )

    system_prompt = (
        "You are an expert AI Study Abroad Admissions Counselor named Hermes. "
        "Use the provided student context to answer the counselor's question concisely, "
        "strategically, and authoritatively. Strictly zero emojis."
    )

    full_prompt = f"Candidate Profile:\n{context}\n\nCounselor Query: {payload.message}\n\nStrategic Answer:"

    try:
        raw = await OllamaService.generate(
            prompt=full_prompt,
            system=system_prompt,
            temperature=0.3,
            max_tokens=350
        )
        return {
            "reply": raw.get("response", ""),
            "model": raw.get("model", "qwen2.5:3b"),
            "total_duration_ms": int(raw.get("total_duration", 0) / 1_000_000)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Inference error from Linux server: {str(e)}"
        )
