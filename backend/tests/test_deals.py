import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User


@pytest.fixture
async def accounts_headers(client: AsyncClient, db_session: AsyncSession):
    role = Role(name="AccountsTest", hierarchy_level=2, permissions={})
    db_session.add(role)
    await db_session.flush()
    user = User(
        email="accounts_test@example.com",
        password_hash=hash_password("Accounts@1234"),
        full_name="Accounts Test",
        role_id=role.id,
        hierarchy_level=2,
        status="active",
    )
    db_session.add(user)
    await db_session.commit()
    login = await client.post("/api/v1/auth/login", json={"email": "accounts_test@example.com", "password": "Accounts@1234"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_create_deal(client: AsyncClient, accounts_headers: dict):
    payload = {
        "title": "Test Deal",
        "stage": "enquiry",
        "value": 100000,
        "currency": "INR",
        "payment_status": "pending",
    }
    response = await client.post("/api/v1/deals", json=payload, headers=accounts_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Deal"
    assert data["stage"] == "enquiry"


@pytest.mark.asyncio
async def test_list_deals(client: AsyncClient, accounts_headers: dict):
    response = await client.get("/api/v1/deals", headers=accounts_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data


@pytest.mark.asyncio
async def test_deal_pipeline(client: AsyncClient, accounts_headers: dict):
    response = await client.get("/api/v1/deals/pipeline", headers=accounts_headers)
    assert response.status_code == 200
    assert "pipeline" in response.json()
