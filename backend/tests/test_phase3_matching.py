import pytest
import hmac
import hashlib
import json
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.config import settings


@pytest.mark.asyncio
async def test_phase3_catalog_seeding_and_matching():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Seed University Catalog
        seed_res = await ac.post("/api/v1/universities/seed")
        assert seed_res.status_code == 200
        assert seed_res.json()["courses_seeded"] > 0

        # Verify universities list
        unis_res = await ac.get("/api/v1/universities")
        assert unis_res.status_code == 200
        unis = unis_res.json()
        assert len(unis) >= 5
        assert any(u["country"] == "United Kingdom" for u in unis)

        # 2. Login Counsellor to get JWT
        login_res = await ac.post("/api/v1/auth/login", json={
            "email": "counsellor.test@learnoverseas.com",
            "password": "SecurePassword123!"
        })
        if login_res.status_code != 200:
            await ac.post("/api/v1/auth/register", json={
                "email": "counsellor.test@learnoverseas.com",
                "password": "SecurePassword123!",
                "full_name": "Priya Sharma",
                "role": "COUNSELLOR"
            })
            login_res = await ac.post("/api/v1/auth/login", json={
                "email": "counsellor.test@learnoverseas.com",
                "password": "SecurePassword123!"
            })
        auth_token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {auth_token}"}

        # 3. Ingest Strong Student Profile
        strong_student_payload = {
            "crm_lead_id": "LEAD-STRONG-001",
            "counsellor_email": "counsellor.test@learnoverseas.com",
            "student": {
                "first_name": "Kavya",
                "last_name": "Iyer",
                "email": "kavya.iyer@example.com",
                "phone": "+919876500001",
                "nationality": "Indian",
                "current_city": "Bengaluru"
            },
            "academics": {
                "highest_qualification": "B.Tech Computer Science",
                "completion_year": 2024,
                "stream_specialisation": "Computer Science",
                "tenth_percentage": 92.0,
                "twelfth_percentage": 89.0,
                "undergraduate_percentage": 78.5,
                "active_backlogs": 0,
                "total_backlogs_history": 0,
                "academic_gap_years": 0.0,
                "work_experience_months": 24,
                "work_experience_details": "Software Engineer at Infosys"
            },
            "examinations": [
                {
                    "exam_type": "IELTS",
                    "status": "COMPLETED",
                    "overall_score": 7.5,
                    "score_sub_reading": 7.5,
                    "score_sub_writing": 7.0,
                    "score_sub_listening": 8.0,
                    "score_sub_speaking": 7.0
                }
            ],
            "preferences": {
                "preferred_course": "MSc Advanced Computer Science",
                "target_intake_season": "FALL",
                "target_intake_year": 2027,
                "preferred_countries": ["United Kingdom", "Ireland"],
                "part_time_work_required": True,
                "post_study_work_priority": "HIGH"
            },
            "financials": {
                "total_family_budget_inr": 4500000.0,
                "annual_budget_inr": 3500000.0,
                "loan_required": False,
                "financial_sponsor": "PARENTS",
                "sponsorship_capacity_inr": 4500000.0
            }
        }
        raw_strong = json.dumps(strong_student_payload).encode("utf-8")
        sig_strong = hmac.new(settings.SUPERLEAP_WEBHOOK_SECRET.encode("utf-8"), raw_strong, hashlib.sha256).hexdigest()
        wh_res = await ac.post(
            "/api/v1/webhooks/superleap",
            content=raw_strong,
            headers={"X-Superleap-Signature": f"sha256={sig_strong}"}
        )
        assert wh_res.status_code == 202
        strong_student_id = wh_res.json()["student_id"]

        # 4. Generate Recommendations for Strong Student
        gen_res = await ac.post(f"/api/v1/recommendations/generate/{strong_student_id}", headers=headers)
        assert gen_res.status_code == 200
        recs = gen_res.json()
        assert len(recs) > 0

        # Verify categorization and explainability
        categories = [r["category"] for r in recs]
        assert "SAFE" in categories or "MODERATE" in categories
        # For Northumbria or Leeds, verify SAFE or MODERATE match
        safe_or_mod = [r for r in recs if r["category"] in ["SAFE", "MODERATE"]]
        assert len(safe_or_mod) > 0

        # Imperial requires ~59L total, student budget is 45L without loan, so financial engine flags funding gap
        imperial_rec = next((r for r in recs if "Imperial" in r["university_name"]), None)
        if imperial_rec:
            assert imperial_rec["category"] in ["COMPETITIVE", "POTENTIALLY_ELIGIBLE"]
            assert "Academic: UG % 78.5% satisfies minimum 75.0%" in imperial_rec["eligibility_explanation"]

        # 5. Ingest Student with Achievable Language Gap (IELTS 6.0 vs required 6.5)
        gap_student_payload = {
            "crm_lead_id": "LEAD-GAP-IELTS-002",
            "student": {
                "first_name": "Vikram",
                "last_name": "Patil",
                "email": "vikram.patil@example.com",
                "phone": "+919876500002",
                "nationality": "Indian"
            },
            "academics": {
                "highest_qualification": "B.E. Information Technology",
                "completion_year": 2024,
                "stream_specialisation": "Information Technology",
                "undergraduate_percentage": 68.0,
                "active_backlogs": 0,
                "total_backlogs_history": 1,
                "academic_gap_years": 0.0
            },
            "examinations": [
                {
                    "exam_type": "IELTS",
                    "status": "COMPLETED",
                    "overall_score": 6.0,
                    "score_sub_reading": 6.0,
                    "score_sub_writing": 5.5,
                    "score_sub_listening": 6.5,
                    "score_sub_speaking": 6.0
                }
            ],
            "preferences": {
                "preferred_course": "MSc Data Science",
                "target_intake_season": "FALL",
                "target_intake_year": 2027,
                "preferred_countries": ["United Kingdom", "Ireland"]
            },
            "financials": {
                "total_family_budget_inr": 3500000.0,
                "annual_budget_inr": 2500000.0,
                "loan_required": True,
                "loan_eligibility_status": "PRE_APPROVED",
                "has_property_collateral": True
            }
        }
        raw_gap = json.dumps(gap_student_payload).encode("utf-8")
        sig_gap = hmac.new(settings.SUPERLEAP_WEBHOOK_SECRET.encode("utf-8"), raw_gap, hashlib.sha256).hexdigest()
        wh_gap_res = await ac.post(
            "/api/v1/webhooks/superleap",
            content=raw_gap,
            headers={"X-Superleap-Signature": f"sha256={sig_gap}"}
        )
        gap_student_id = wh_gap_res.json()["student_id"]

        gen_gap_res = await ac.post(f"/api/v1/recommendations/generate/{gap_student_id}", headers=headers)
        assert gen_gap_res.status_code == 200
        gap_recs = gen_gap_res.json()
        
        # Check Potentially Eligible matches
        pot_eligible = [r for r in gap_recs if r["category"] == "POTENTIALLY_ELIGIBLE"]
        assert len(pot_eligible) > 0
        first_pot = pot_eligible[0]
        assert len(first_pot["improvements_needed"]) > 0
        assert first_pot["improvements_needed"][0]["is_achievable"] is True
        assert "IELTS" in first_pot["improvements_needed"][0]["parameter_name"]

        # 6. Test Counsellor Override and Audit Logging
        target_rec_id = gap_recs[0]["id"]
        override_payload = {
            "recommendation_id": target_rec_id,
            "action": "APPROVE",
            "counsellor_reason": "Student shows exceptional academic project portfolio compensating for initial draft status."
        }
        ov_res = await ac.post("/api/v1/recommendations/override", json=override_payload, headers=headers)
        assert ov_res.status_code == 200
        ov_data = ov_res.json()
        assert ov_data["is_approved"] is True
        assert "exceptional academic project" in ov_data["audit_reason"]

        # 7. Test Autonomous AI Destination Suitability Ranking
        dest_res = await ac.get(f"/api/v1/recommendations/destinations/{strong_student_id}", headers=headers)
        assert dest_res.status_code == 200
        dest_data = dest_res.json()
        assert "destinations" in dest_data
        assert len(dest_data["destinations"]) == 6
        top_dest = dest_data["destinations"][0]
        assert top_dest["fit_score"] >= 80
        assert any(d["country"] == "United Kingdom" for d in dest_data["destinations"])
        assert any(d["country"] == "Germany" for d in dest_data["destinations"])
