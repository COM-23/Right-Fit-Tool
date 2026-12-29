import pytest
import json
import hmac
import hashlib
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.config import settings


@pytest.mark.asyncio
async def test_phase5_and_6_reporting_and_roadmap_workflow():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Seed catalog
        await ac.post("/api/v1/universities/seed")

        # Login Counsellor
        await ac.post("/api/v1/auth/register", json={
            "email": "lead.counsellor@learnoverseas.com",
            "password": "SecurePassword123!",
            "full_name": "Meera Krishnan",
            "role": "COUNSELLOR"
        })
        login_res = await ac.post("/api/v1/auth/login", json={
            "email": "lead.counsellor@learnoverseas.com",
            "password": "SecurePassword123!"
        })
        auth_token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {auth_token}"}

        # 1. Ingest Student
        student_payload = {
            "crm_lead_id": "LEAD-ROADMAP-TEST-004",
            "student": {
                "first_name": "Dev",
                "last_name": "Sharma",
                "email": "dev.sharma@example.com",
                "phone": "+919876543299",
                "nationality": "Indian",
                "current_city": "Delhi"
            },
            "academics": {
                "highest_qualification": "B.Tech Computer Science",
                "completion_year": 2024,
                "stream_specialisation": "Computer Science",
                "undergraduate_percentage": 73.0,
                "active_backlogs": 0,
                "total_backlogs_history": 0,
                "academic_gap_years": 0.0,
                "work_experience_months": 18
            },
            "examinations": [
                {
                    "exam_type": "IELTS",
                    "status": "COMPLETED",
                    "overall_score": 7.0,
                    "score_sub_reading": 7.0,
                    "score_sub_writing": 6.5,
                    "score_sub_listening": 7.5,
                    "score_sub_speaking": 7.0
                }
            ],
            "preferences": {
                "preferred_course": "MSc Data Science",
                "target_intake_season": "FALL",
                "target_intake_year": 2027,
                "preferred_countries": ["United Kingdom"]
            },
            "financials": {
                "total_family_budget_inr": 3500000.0,
                "annual_budget_inr": 2500000.0,
                "loan_required": True,
                "loan_eligibility_status": "PRE_APPROVED",
                "has_property_collateral": True
            }
        }
        raw_bytes = json.dumps(student_payload).encode("utf-8")
        sig = hmac.new(settings.SUPERLEAP_WEBHOOK_SECRET.encode("utf-8"), raw_bytes, hashlib.sha256).hexdigest()
        wh_res = await ac.post(
            "/api/v1/webhooks/superleap",
            content=raw_bytes,
            headers={"X-Superleap-Signature": f"sha256={sig}"}
        )
        assert wh_res.status_code == 202
        student_id = wh_res.json()["student_id"]

        # Generate recommendations first
        rec_gen_res = await ac.post(f"/api/v1/recommendations/generate/{student_id}", headers=headers)
        assert rec_gen_res.status_code == 200
        recs = rec_gen_res.json()
        assert len(recs) > 0
        rec_id = recs[0]["id"]

        # 2. Phase 5: Generate AI Counsellor Assessment Report
        ass_res = await ac.post(f"/api/v1/reports/assessment/generate/{student_id}", headers=headers)
        assert ass_res.status_code == 200
        ass_data = ass_res.json()
        assert ass_data["approval_status"] == "PENDING_REVIEW"
        assert len(ass_data["swot"]["strengths"]) > 0
        assert len(ass_data["prioritized_next_steps"]) >= 4

        # 3. Phase 6 Gate Check: Attempt to generate roadmap BEFORE approval -> 403 Forbidden
        rm_blocked_res = await ac.post(f"/api/v1/roadmaps/generate/{student_id}", headers=headers)
        assert rm_blocked_res.status_code == 403
        assert "Counsellor review and sign-off is mandatory" in rm_blocked_res.json()["detail"]

        # 4. Counsellor Signs Off & Approves
        signoff_payload = {
            "student_id": student_id,
            "action": "APPROVE",
            "counsellor_notes": "Student profile verified. Confirmed target course and funding plan.",
            "confirmed_recommendation_ids": [rec_id]
        }
        sign_res = await ac.post("/api/v1/reports/assessment/sign-off", json=signoff_payload, headers=headers)
        assert sign_res.status_code == 200
        assert sign_res.json()["approval_status"] == "APPROVED"

        # 5. Now Generate Roadmap -> 200 OK
        rm_res = await ac.post(f"/api/v1/roadmaps/generate/{student_id}", headers=headers)
        assert rm_res.status_code == 200
        rm_data = rm_res.json()
        assert rm_data["target_intake"] == "FALL 2027"
        # 20 core stages + 1B Passport & Travel Readiness
        assert len(rm_data["tasks"]) == 21

        # Verify task ownership and dependencies
        owners = set(t["owner_type"] for t in rm_data["tasks"])
        assert "COUNSELLOR" in owners
        assert "STUDENT" in owners
        assert "SHARED" in owners

        # Check stage names
        stage_names = [t["stage_name"] for t in rm_data["tasks"]]
        assert "1. Student Profiling" in stage_names
        assert "7. Application Submission" in stage_names
        assert "15. Visa Application & Biometrics" in stage_names
        assert "20. Departure & University Enrolment" in stage_names

        # 6. Update Task Status
        first_pending_task = next(t for t in rm_data["tasks"] if t["status"] == "PENDING")
        task_id = first_pending_task["id"]
        update_res = await ac.patch(
            f"/api/v1/roadmaps/tasks/{task_id}/status",
            json={"status": "COMPLETED", "notes": "Done ahead of deadline"},
            headers=headers
        )
        assert update_res.status_code == 200
        assert update_res.json()["task_status"] == "COMPLETED"

        # 7. Export PDF
        pdf_res = await ac.get(f"/api/v1/roadmaps/export/pdf/{student_id}", headers=headers)
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF-")
        assert len(pdf_res.content) > 5000  # Multi-page complete report
