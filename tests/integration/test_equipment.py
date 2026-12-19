import asyncio
from uuid import uuid4
import pytest
from tests.acceptance.conftest import assert_error_shape

pytestmark = pytest.mark.asyncio


async def new_equipment(admin):
    response = await admin.post("/equipment", json={"name": "Проектор-" + uuid4().hex})
    assert response.status_code == 201, response.text
    return response


async def test_create_and_read_equipment(admin, alice):
    response = await new_equipment(admin)
    row = response.json()
    assert response.headers["Location"] == f"/api/v1/equipment/{row['id']}"
    read = await alice.get(f"/equipment/{row['id']}")
    assert read.json() == row


async def test_employee_cannot_create_or_attach_equipment(alice, resource):
    response = await alice.post("/equipment", json={"name": "Доска"})
    assert response.status_code == 403
    response = await alice.post(f"/resources/{resource['id']}/equipment", json={"equipment_id": 1})
    assert response.status_code == 403


async def test_equipment_requires_login(anon):
    assert (await anon.get("/equipment")).status_code == 401


async def test_duplicate_equipment_name(admin):
    first = await new_equipment(admin)
    second = await admin.post("/equipment", json={"name": first.json()["name"]})
    assert second.status_code == 409
    assert_error_shape(second.json(), "EQUIPMENT_EXISTS")


async def test_attach_and_filter_rooms(admin, alice, resource):
    equipment = (await new_equipment(admin)).json()
    response = await admin.post(f"/resources/{resource['id']}/equipment",
                                json={"equipment_id": equipment["id"]})
    assert response.status_code == 201
    listing = await alice.get(f"/equipment/{equipment['id']}/resources?is_active=true")
    assert listing.status_code == 200
    assert [row["id"] for row in listing.json()["data"]] == [resource["id"]]
    assert listing.json()["pagination"]["total"] == 1
    empty = await alice.get(f"/equipment/{equipment['id']}/resources?is_active=false")
    assert empty.json()["data"] == []


async def test_concurrent_attachment_is_conflict(admin, resource):
    equipment = (await new_equipment(admin)).json()
    results = await asyncio.gather(*[
        admin.post(f"/resources/{resource['id']}/equipment", json={"equipment_id": equipment["id"]})
        for _ in range(2)
    ])
    assert sorted(result.status_code for result in results) == [201, 409]
    conflict = next(result for result in results if result.status_code == 409)
    assert_error_shape(conflict.json(), "EQUIPMENT_ALREADY_ATTACHED")


async def test_inactive_room_conflict(admin, inactive_resource):
    equipment = (await new_equipment(admin)).json()
    response = await admin.post(f"/resources/{inactive_resource['id']}/equipment",
                                json={"equipment_id": equipment["id"]})
    assert response.status_code == 409
    assert_error_shape(response.json(), "RESOURCE_INACTIVE")


async def test_missing_equipment(admin, resource):
    response = await admin.post(f"/resources/{resource['id']}/equipment",
                                json={"equipment_id": 9223372036854775807})
    assert response.status_code == 404


async def test_equipment_validation_and_pagination(admin, alice):
    response = await admin.post("/equipment", json={"name": "   "})
    assert response.status_code == 422
    response = await alice.get("/equipment?limit=999")
    assert response.status_code == 200
    assert response.json()["pagination"]["limit"] == 100
