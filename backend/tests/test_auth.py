import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User


@pytest.fixture
async def seeded_user(db_session: AsyncSession):
    role = Role(name="TestRole", hierarchy_level=1, permissions={})
    db_session.add(role)
    await db_session.flush()
    user = User(
        email="test@example.com",
        password_hash=hash_password("Test@1234"),
        full_name="Test User",
        role_id=role.id,
        hierarchy_level=1,
        status="active",
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, seeded_user: User):
    response = await client.post("/api/v1/auth/login", json={"email": "test@example.com", "password": "Test@1234"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, seeded_user: User):
    response = await client.post("/api/v1/auth/login", json={"email": "test@example.com", "password": "Wrong@1234"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me(client: AsyncClient, seeded_user: User):
    login = await client.post("/api/v1/auth/login", json={"email": "test@example.com", "password": "Test@1234"})
    token = login.json()["access_token"]
    response = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient, seeded_user: User):
    login = await client.post("/api/v1/auth/login", json={"email": "test@example.com", "password": "Test@1234"})
    refresh_token = login.json()["refresh_token"]
    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    assert "access_token" in response.json()
