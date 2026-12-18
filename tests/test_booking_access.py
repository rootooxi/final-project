from unittest.mock import AsyncMock
import httpx
import pytest
from app.main import app
from app.models import User, Booking
from app.repositories import users, bookings
from app.security import create_access_token
from app.services.bookings import require_owner
from app.errors import Forbidden, NotFound


def test_owner_check():
    with pytest.raises(NotFound):
        require_owner(None, 1)
    with pytest.raises(Forbidden):
        require_owner(Booking(user_id=2), 1)
    row = Booking(user_id=1)
    assert require_owner(row, 1) is row


@pytest.mark.asyncio
async def test_booking_list_and_invalid_sort(monkeypatch):
    monkeypatch.setattr(users, "by_id", AsyncMock(return_value=User(id=1, role="employee")))
    reader = AsyncMock(return_value=([], 0))
    monkeypatch.setattr(bookings, "page", reader)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/api/v1/bookings")).status_code == 401
        client.headers["Authorization"] = "Bearer " + create_access_token(1)
        result = await client.get("/api/v1/bookings?limit=99999&offset=0")
        assert result.status_code == 200
        assert result.json() == {"data": [], "pagination": {"total": 0, "offset": 0, "limit": 100, "has_more": False}}
        assert reader.call_args.args[1] == 1
        assert (await client.get("/api/v1/bookings?sort=bad")).status_code == 400
        assert (await client.get("/api/v1/bookings?offset=-1")).status_code == 422
