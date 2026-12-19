from datetime import date
from unittest.mock import AsyncMock
import httpx
import pytest
from app.calendar import Calendar

pytestmark = pytest.mark.asyncio


async def make_calendar(handler):
    calendar = Calendar("http://calendar")
    await calendar.client.aclose()
    calendar.client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url="http://calendar/")
    return calendar


async def test_success_is_cached():
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, text="0")
    calendar = await make_calendar(handler)
    try:
        assert await calendar.working_day(date(2030, 1, 7)) == (True, False)
        assert await calendar.working_day(date(2030, 1, 7)) == (True, False)
        assert len(calls) == 1
    finally:
        await calendar.close()


async def test_retry_5xx_then_success(monkeypatch):
    responses = iter([503, 502, 200])
    pause = AsyncMock()
    monkeypatch.setattr("app.calendar.asyncio.sleep", pause)
    calendar = await make_calendar(lambda request: httpx.Response(next(responses), text="0"))
    try:
        assert await calendar.working_day(date(2030, 1, 7)) == (True, False)
        assert pause.await_count == 2
        assert pause.call_args_list[1].args[0] > pause.call_args_list[0].args[0]
    finally:
        await calendar.close()


async def test_no_retry_for_4xx():
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(400)
    calendar = await make_calendar(handler)
    try:
        assert await calendar.working_day(date(2030, 1, 7)) == (True, True)
        assert len(calls) == 1
    finally:
        await calendar.close()


async def test_timeout_fallback_rejects_weekend(monkeypatch):
    pause = AsyncMock()
    monkeypatch.setattr("app.calendar.asyncio.sleep", pause)
    def handler(request):
        raise httpx.ReadTimeout("test timeout")
    calendar = await make_calendar(handler)
    try:
        assert await calendar.working_day(date(2030, 1, 5)) == (False, True)
        assert pause.await_count == 2
    finally:
        await calendar.close()
