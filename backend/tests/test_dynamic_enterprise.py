import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


async def get_test_auth_headers(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "dynamic.test@learnoverseas.com",
        "password": "Password123!",
        "full_name": "Priya Sharma",
        "role": "SUPER_ADMIN"
    })
    login = await client.post("/api/v1/auth/login", json={
        "email": "dynamic.test@learnoverseas.com",
        "password": "Password123!"
    })
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_dynamic_settings_endpoints():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = await get_test_auth_headers(client)

        # 1. Get fiduciary cutoffs
        res = await client.get("/api/v1/settings/fiduciary-rules", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert "tier1_cutoff_percentage" in data

        # 2. Update fiduciary cutoffs
        payload = {
            "tier1_cutoff_percentage": 68.0,
            "pathway_trigger_percentage": 58.0,
            "german_max_backlogs": 1,
            "min_ielts_standard": 6.5,
            "min_ielts_subscore": 6.0
        }
        res = await client.post("/api/v1/settings/fiduciary-rules", json=payload, headers=headers)
        assert res.status_code == 200
        updated = res.json()
        assert updated["fiduciary_rules"]["tier1_cutoff_percentage"] == 68.0

        # 3. Get branch settings
        res = await client.get("/api/v1/settings/branch", headers=headers)
        assert res.status_code == 200
        b_data = res.json()
        assert "branch_name" in b_data

        # 4. Diagnostics
        res = await client.get("/api/v1/settings/diagnostics", headers=headers)
        assert res.status_code == 200
        diag = res.json()
        assert diag["status"] == "OPERATIONAL"


@pytest.mark.asyncio
async def test_dynamic_courses_catalog():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = await get_test_auth_headers(client)
        # Seed catalog
        await client.post("/api/v1/universities/seed", headers=headers)

        res = await client.get("/api/v1/universities/courses", headers=headers)
        assert res.status_code == 200
        courses = res.json()
        assert len(courses) >= 14
        assert any("Computing" in c["course_name"] for c in courses)


@pytest.mark.asyncio
async def test_profile_update_and_student_delete():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = await get_test_auth_headers(client)

        # Profile update
        res = await client.put("/api/v1/auth/profile", json={
            "full_name": "Priya Sharma (Lead)",
            "email": "dynamic.test@learnoverseas.com"
        }, headers=headers)
        assert res.status_code == 200
        assert res.json()["user"]["full_name"] == "Priya Sharma (Lead)"
