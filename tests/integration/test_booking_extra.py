import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import asyncpg
import pytest
import pytest_asyncio
from app.config import settings
from tests.acceptance.conftest import idem, slot

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def db():
    connection = await asyncpg.connect(
        host=settings.POSTGRES_HOST, port=settings.POSTGRES_PORT,
        user=settings.POSTGRES_USER, password=settings.POSTGRES_PASSWORD,
        database=settings.POSTGRES_DB,
    )
    try:
        yield connection
    finally:
        await connection.close()


async def test_two_users_cannot_take_same_slot(alice, bob, booking_payload):
    results = await asyncio.gather(
        alice.post("/bookings", json=booking_payload, headers=idem()),
        bob.post("/bookings", json=booking_payload, headers=idem()),
    )
    try:
        assert sorted(result.status_code for result in results) == [201, 409]
        conflict = next(result for result in results if result.status_code == 409)
        assert conflict.json()["error"]["code"] == "SLOT_TAKEN"
    finally:
        if results[1].status_code == 201:
            await bob.post(f"/bookings/{results[1].json()['id']}/cancel")


async def test_concurrent_same_key_returns_same_response(alice, booking_payload):
    headers = {"Idempotency-Key": str(uuid4())}
    results = await asyncio.gather(*[
        alice.post("/bookings", json=booking_payload, headers=headers) for _ in range(3)
    ])
    assert all(result.status_code == 201 for result in results)
    assert results[0].json() == results[1].json() == results[2].json()
    assert len({result.headers["Location"] for result in results}) == 1


async def test_database_itself_rejects_overlap(db, resource):
    user_id = await db.fetchval("SELECT id FROM users WHERE username = $1", "alice")
    data = slot(resource["id"])
    starts = datetime.fromisoformat(data["starts_at"])
    ends = datetime.fromisoformat(data["ends_at"])
    booking_id = await db.fetchval(
        "INSERT INTO bookings(user_id, resource_id, starts_at, ends_at) VALUES($1,$2,$3,$4) RETURNING id",
        user_id, resource["id"], starts, ends,
    )
    try:
        with pytest.raises(asyncpg.ExclusionViolationError):
            await db.execute(
                "INSERT INTO bookings(user_id, resource_id, starts_at, ends_at) VALUES($1,$2,$3,$4)",
                user_id, resource["id"], starts, ends,
            )
    finally:
        await db.execute("DELETE FROM bookings WHERE id = $1", booking_id)


async def test_background_task_expires_only_pending(db, alice, resource):
    user_id = await db.fetchval("SELECT id FROM users WHERE username = $1", "alice")
    data = slot(resource["id"])
    starts = datetime.fromisoformat(data["starts_at"])
    old = datetime.now(timezone.utc) - timedelta(minutes=16)
    ids = []
    try:
        for i, status in enumerate(["pending", "confirmed"]):
            ids.append(await db.fetchval(
                """INSERT INTO bookings(user_id, resource_id, starts_at, ends_at, created_at, status)
                   VALUES($1,$2,$3,$4,$5,$6) RETURNING id""",
                user_id, resource["id"], starts + timedelta(hours=i),
                starts + timedelta(hours=i+1), old, status,
            ))
        for _ in range(60):
            response = await alice.get(f"/bookings/{ids[0]}")
            if response.json()["status"] == "cancelled":
                break
            await asyncio.sleep(.2)
        else:
            pytest.fail("Фоновая задача не отменила просроченную бронь")
        response = await alice.get(f"/bookings/{ids[1]}")
        assert response.json()["status"] == "confirmed"
    finally:
        await db.execute("DELETE FROM bookings WHERE id = ANY($1::bigint[])", ids)
