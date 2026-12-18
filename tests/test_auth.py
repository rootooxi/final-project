"""Проверки авторизации без внешней сети и без записи в базу."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import httpx
import jwt
import pytest
import pytest_asyncio

from app.config import settings
from app.main import app
from app.models import User
from app.repositories import users
from app.security import create_access_token, decode_access_token, hash_password

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def client():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1"
    ) as http:
        yield http


async def test_login_returns_bearer_for_database_user(client, monkeypatch):
    user = User(id=17, username="anna", password_hash=hash_password("test-only"))
    monkeypatch.setattr(users, "by_username", AsyncMock(return_value=user))
    result = await client.post("/auth/token", json={
        "username": "anna", "password": "test-only", "user_id": 42, "role": "admin"
    })
    assert result.status_code == 200
    data = result.json()
    assert set(data) == {"token_type", "access_token"}
    assert data["token_type"] == "bearer"
    assert decode_access_token(data["access_token"]) == 17


async def test_wrong_password_and_unknown_user_give_same_error(client, monkeypatch):
    user = User(id=17, username="anna", password_hash=hash_password("test-only"))
    monkeypatch.setattr(users, "by_username", AsyncMock(side_effect=[user, None]))
    messages = []
    for login in ("anna", "missing"):
        response = await client.post("/auth/token", json={"username": login, "password": "bad"})
        assert response.status_code == 401
        error = response.json()["error"]
        assert error["code"] == "UNAUTHORIZED"
        assert error["request_id"]
        messages.append(error["message"])
    assert messages[0] == messages[1]


async def test_invalid_password_is_not_in_validation_error(client):
    value = "x" * 129
    result = await client.post("/auth/token", json={"username": "anna", "password": value})
    assert result.status_code == 422
    assert value not in result.text
    assert result.json()["error"]["details"][0]["field"] == "password"


async def test_protected_route_rejects_missing_and_invalid_tokens(client):
    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {"sub": "17", "iat": now - timedelta(hours=2), "exp": now - timedelta(hours=1)},
        settings.JWT_SECRET.get_secret_value(),
        algorithm="HS256",
    )
    for header in (None, "Basic abc", "Bearer invalid", f"Bearer {expired}"):
        headers = {"Authorization": header} if header else {}
        result = await client.get("/resources", headers=headers)
        assert result.status_code == 401
        assert result.headers["www-authenticate"] == "Bearer"


async def test_deleted_user_cannot_reuse_token(client, monkeypatch):
    monkeypatch.setattr(users, "by_id", AsyncMock(return_value=None))
    headers = {"Authorization": f"Bearer {create_access_token(17)}"}
    result = await client.get("/resources", headers=headers)
    assert result.status_code == 401


async def test_employee_cannot_create_resource(client, monkeypatch):
    employee = User(id=17, username="anna", role="employee")
    monkeypatch.setattr(users, "by_id", AsyncMock(return_value=employee))
    result = await client.post(
        "/resources", json={"name": "Room", "capacity": 4, "role": "admin"},
        headers={"Authorization": f"Bearer {create_access_token(17)}"},
    )
    assert result.status_code == 403
    assert result.json()["error"]["code"] == "FORBIDDEN"
