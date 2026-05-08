import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User


@pytest.fixture
async def auth_headers(client: AsyncClient, db_session: AsyncSession):
    role = Role(name="TelecallerTest", hierarchy_level=1, permissions={})
    db_session.add(role)
    await db_session.flush()
    user = User(
        email="tele_test@example.com",
        password_hash=hash_password("Tele@1234"),
        full_name="Tele Test",
        role_id=role.id,
        hierarchy_level=1,
        status="active",
    )
    db_session.add(user)
    await db_session.commit()
    login = await client.post("/api/v1/auth/login", json={"email": "tele_test@example.com", "password": "Tele@1234"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_create_lead(client: AsyncClient, auth_headers: dict):
    payload = {
        "contact_name": "Test Contact",
        "company_name": "Test Corp",
        "email": "contact@testcorp.com",
        "phone": "1234567890",
        "source": "cold_call",
        "status": "new",
        "priority": "medium",
    }
    response = await client.post("/api/v1/leads", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["contact_name"] == "Test Contact"
    assert data["status"] == "new"


@pytest.mark.asyncio
async def test_list_leads(client: AsyncClient, auth_headers: dict):
    response = await client.get("/api/v1/leads", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total_count" in data
