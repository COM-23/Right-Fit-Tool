import pytest
import json
import hmac
import hashlib
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.config import settings
from app.services.financial_engine import FinancialEngine


def test_emi_calculation_formula():
    # 20 Lakhs at 9.15% for 15 years
    emi = FinancialEngine.calculate_emi(2000000.0, 9.15, 15)
    # Expected EMI ~20,469 INR
    assert 20000.0 <= emi <= 21000.0

    # 10 Lakhs at 12.5% for 10 years
    emi_unsec = FinancialEngine.calculate_emi(1000000.0, 12.5, 10)
    # Expected EMI ~14,647 INR
    assert 14000.0 <= emi_unsec <= 15500.0


@pytest.mark.asyncio
async def test_phase4_financial_feasibility_api():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Seed catalog
        await ac.post("/api/v1/universities/seed")

        # Login
        await ac.post("/api/v1/auth/register", json={
            "email": "counsellor.fin@learnoverseas.com",
            "password": "SecurePassword123!",
            "full_name": "Rajesh Nair",
            "role": "COUNSELLOR"
        })
        login_res = await ac.post("/api/v1/auth/login", json={
            "email": "counsellor.fin@learnoverseas.com",
            "password": "SecurePassword123!"
        })
        auth_token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {auth_token}"}

        # Ingest Student requiring loan
        student_payload = {
            "crm_lead_id": "LEAD-FIN-TEST-003",
            "student": {
                "first_name": "Ananya",
                "last_name": "Sen",
                "email": "ananya.sen@example.com",
                "phone": "+919876543201",
                "nationality": "Indian"
            },
            "academics": {
                "highest_qualification": "B.Tech Computer Science",
                "completion_year": 2024,
                "stream_specialisation": "Computer Science",
                "undergraduate_percentage": 76.0,
                "active_backlogs": 0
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
                "preferred_course": "MSc Advanced Computer Science",
                "target_intake_season": "FALL",
                "target_intake_year": 2027,
                "preferred_countries": ["United Kingdom"]
            },
            "financials": {
                "total_family_budget_inr": 2000000.0,
                "annual_budget_inr": 1500000.0,
                "loan_required": True,
                "loan_amount_needed_inr": 2500000.0,
                "loan_eligibility_status": "PRE_APPROVED",
                "financial_sponsor": "PARENTS",
                "sponsorship_capacity_inr": 1500000.0,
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
        student_id = wh_res.json()["student_id"]

        # Fetch universities to get a course ID
        unis_res = await ac.get("/api/v1/universities?country=United%20Kingdom")
        unis = unis_res.json()
        target_course = unis[0]["courses"][0]
        course_id = target_course["id"]

        # Get Financial Feasibility Report
        fin_res = await ac.get(f"/api/v1/financial/feasibility/{student_id}/{course_id}", headers=headers)
        assert fin_res.status_code == 200
        fin_data = fin_res.json()

        assert fin_data["student_id"] == student_id
        assert fin_data["course_name"] == target_course["course_name"]
        assert fin_data["total_estimated_study_abroad_cost_inr"] > 0
        assert fin_data["initial_funds_required_before_departure_inr"] > 0
        assert fin_data["is_financially_feasible"] is True
        assert fin_data["feasibility_status"] == "LOAN_ELIGIBLE"
        assert len(fin_data["matching_loan_options"]) > 0

        # Verify partner banks included SBI and HDFC Credila
        bank_names = [b["bank_name"] for b in fin_data["matching_loan_options"]]
        assert any("State Bank of India" in b for b in bank_names)
        assert any("HDFC Credila" in b for b in bank_names)

        # Test Country Intelligence endpoint
        intl_res = await ac.get("/api/v1/financial/intelligence/country/United%20Kingdom", headers=headers)
        assert intl_res.status_code == 200
        intl_data = intl_res.json()
        assert intl_data["immigration_intelligence"]["stay_back_duration"] == "2 Years for Master's graduates (3 Years for PhD)"
        assert intl_data["part_time_employment_intelligence"]["permitted_hours_term_time"] == 20

        # Test Government Schemes endpoint
        gov_res = await ac.get(f"/api/v1/financial/government-schemes/{student_id}", headers=headers)
        assert gov_res.status_code == 200
        schemes = gov_res.json()
        assert len(schemes) >= 3
        assert any("CSIS" in s["scheme_name"] for s in schemes)
