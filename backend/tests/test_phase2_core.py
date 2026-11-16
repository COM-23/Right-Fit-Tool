import pytest
import hmac
import hashlib
import json
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.config import settings


@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "Right Fit AI Assistant" in data["service"]

        # Test Frontend index serving
        ui_res = await ac.get("/")
        assert ui_res.status_code == 200
        assert "Learn Overseas" in ui_res.text


@pytest.mark.asyncio
async def test_auth_registration_and_login():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Register a counsellor
        reg_payload = {
            "email": "counsellor.test@learnoverseas.com",
            "password": "SecurePassword123!",
            "full_name": "Priya Sharma",
            "role": "COUNSELLOR"
        }
        res = await ac.post("/api/v1/auth/register", json=reg_payload)
        assert res.status_code in [201, 400]  # 400 if already created in rerun

        # Login
        login_res = await ac.post("/api/v1/auth/login", json={
            "email": "counsellor.test@learnoverseas.com",
            "password": "SecurePassword123!"
        })
        assert login_res.status_code == 200
        token_data = login_res.json()
        assert "access_token" in token_data
        assert token_data["role"] == "COUNSELLOR"

        # Check /me with Bearer token
        me_res = await ac.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token_data['access_token']}"}
        )
        assert me_res.status_code == 200
        assert me_res.json()["email"] == "counsellor.test@learnoverseas.com"


@pytest.mark.asyncio
async def test_superleap_webhook_signature_verification_and_ingestion():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        sample_payload = {
            "crm_lead_id": "LEAD-PHASE2-TEST-001",
            "counsellor_email": "counsellor.test@learnoverseas.com",
            "student": {
                "first_name": "Aarav",
                "last_name": "Mehta",
                "email": "aarav.mehta@example.com",
                "phone": "+919876543210",
                "date_of_birth": "2002-04-12",
                "nationality": "Indian",
                "current_city": "Mumbai"
            },
            "academics": {
                "highest_qualification": "B.Tech Mechanical Engineering",
                "completion_year": 2024,
                "stream_specialisation": "Mechanical Engineering",
                "tenth_percentage": 89.2,
                "twelfth_percentage": 84.5,
                "undergraduate_gpa": 7.6,
                "undergraduate_scale": 10.0,
                "undergraduate_percentage": 72.2,
                "active_backlogs": 0,
                "total_backlogs_history": 0,
                "academic_gap_years": 0.0,
                "work_experience_months": 12,
                "work_experience_details": "Associate Quality Engineer at Tata Motors"
            },
            "examinations": [
                {
                    "exam_type": "IELTS",
                    "status": "COMPLETED",
                    "overall_score": 6.5,
                    "score_sub_reading": 6.5,
                    "score_sub_writing": 6.0,
                    "score_sub_listening": 7.0,
                    "score_sub_speaking": 6.5
                }
            ],
            "preferences": {
                "preferred_course": "MSc Automotive & Mechanical Systems",
                "preferred_specialisation": "Electric Vehicles",
                "career_objectives": "EV Systems Design Engineer in Germany/UK",
                "target_intake_season": "FALL",
                "target_intake_year": 2027,
                "preferred_countries": ["Germany", "United Kingdom"],
                "preferred_cities": ["Munich", "Stuttgart", "Coventry"],
                "preferred_university_type": "PUBLIC",
                "preferred_course_duration": "TWO_YEAR",
                "part_time_work_required": True,
                "post_study_work_priority": "HIGH"
            },
            "financials": {
                "total_family_budget_inr": 3000000.0,
                "annual_budget_inr": 2000000.0,
                "loan_required": True,
                "loan_amount_needed_inr": 1500000.0,
                "financial_sponsor": "PARENTS",
                "sponsorship_capacity_inr": 1500000.0,
                "has_property_collateral": True
            },
            "dpdp_consent": {
                "consent_given": True,
                "consent_version": "v1.0"
            }
        }
        raw_bytes = json.dumps(sample_payload).encode("utf-8")

        # 1. Test missing signature -> 401
        res_no_sig = await ac.post("/api/v1/webhooks/superleap", content=raw_bytes)
        assert res_no_sig.status_code == 401

        # 2. Test invalid signature -> 401
        res_bad_sig = await ac.post(
            "/api/v1/webhooks/superleap",
            content=raw_bytes,
            headers={"X-Superleap-Signature": "sha256=invalidhexsignature12345"}
        )
        assert res_bad_sig.status_code == 401

        # 3. Test valid signature -> 202
        secret = settings.SUPERLEAP_WEBHOOK_SECRET.encode("utf-8")
        valid_sig = hmac.new(secret, raw_bytes, hashlib.sha256).hexdigest()
        res_valid = await ac.post(
            "/api/v1/webhooks/superleap",
            content=raw_bytes,
            headers={"X-Superleap-Signature": f"sha256={valid_sig}"}
        )
        assert res_valid.status_code == 202
        resp_data = res_valid.json()
        assert resp_data["status"] == "QUEUED"
        assert resp_data["crm_lead_id"] == "LEAD-PHASE2-TEST-001"
        assert resp_data["student_id"] is not None
        assert resp_data["idempotent_replay"] is False

        # 4. Test Idempotency (replay same payload) -> 202 with idempotent_replay=True
        res_replay = await ac.post(
            "/api/v1/webhooks/superleap",
            content=raw_bytes,
            headers={"X-Superleap-Signature": f"sha256={valid_sig}"}
        )
        assert res_replay.status_code == 202
        replay_data = res_replay.json()
        assert replay_data["idempotent_replay"] is True


@pytest.mark.asyncio
async def test_rbac_user_management_lifecycle():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Register and login admin
        admin_payload = {
            "email": "admin.rbac@learnoverseas.com",
            "password": "SecurePassword123!",
            "full_name": "Admin Director",
            "role": "ADMIN"
        }
        await ac.post("/api/v1/auth/register", json=admin_payload)
        login_res = await ac.post("/api/v1/auth/login", json={"email": admin_payload["email"], "password": admin_payload["password"]})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. List users
        users_res = await ac.get("/api/v1/auth/users", headers=headers)
        assert users_res.status_code == 200
        assert isinstance(users_res.json(), list)

        # 2. Create new user via RBAC endpoint
        new_user_payload = {
            "email": "new.counsellor@learnoverseas.com",
            "password": "Password123!",
            "full_name": "Kavita Rao",
            "role": "SENIOR_COUNSELLOR"
        }
        create_res = await ac.post("/api/v1/auth/users", json=new_user_payload, headers=headers)
        assert create_res.status_code == 201
        created_user = create_res.json()
        assert created_user["email"] == "new.counsellor@learnoverseas.com"
        assert created_user["role"] == "SENIOR_COUNSELLOR"

        # 3. Toggle user status
        user_id = created_user["id"]
        toggle_res = await ac.patch(f"/api/v1/auth/users/{user_id}/status", headers=headers)
        assert toggle_res.status_code == 200
        assert toggle_res.json()["is_active"] is False

        # 4. Delete user
        del_res = await ac.delete(f"/api/v1/auth/users/{user_id}", headers=headers)
        assert del_res.status_code == 200
        assert del_res.json()["status"] == "success"

