from typing import Annotated
from fastapi import APIRouter, Path, Query, Response
from app.routers.auth import CurrentUser
from app.schemas.equipment import (
    CreateEquipmentRequest, EquipmentResponse, EquipmentList,
    AttachEquipmentRequest, ResourceEquipmentResponse,
)
from app.schemas.resources import ResourceList
from app.services import equipment

router = APIRouter(tags=["equipment"])
PositiveId = Annotated[int, Path(ge=1)]


def paginated(rows, total, limit, offset):
    return {"data": rows, "pagination": {
        "total": total, "limit": limit, "offset": offset, "has_more": offset + len(rows) < total,
    }}


@router.post("/equipment", status_code=201, operation_id="createEquipment", response_model=EquipmentResponse)
async def create_equipment(data: CreateEquipmentRequest, user: CurrentUser, response: Response):
    row = await equipment.create(user, data.name)
    response.headers["Location"] = f"/api/v1/equipment/{row.id}"
    return row


@router.get("/equipment", operation_id="listEquipment", response_model=EquipmentList)
async def list_equipment(user: CurrentUser, limit: Annotated[int, Query(ge=1)] = 20,
                         offset: Annotated[int, Query(ge=0)] = 0):
    limit = min(limit, 100)
    rows, total = await equipment.page(limit, offset)
    return paginated(rows, total, limit, offset)


@router.get("/equipment/{equipment_id}", operation_id="getEquipment", response_model=EquipmentResponse)
async def get_equipment(equipment_id: PositiveId, user: CurrentUser):
    return await equipment.get(equipment_id)


@router.post("/resources/{resource_id}/equipment", status_code=201,
             operation_id="attachEquipment", response_model=ResourceEquipmentResponse)
async def attach_equipment(resource_id: PositiveId, data: AttachEquipmentRequest, user: CurrentUser):
    return await equipment.attach(user, resource_id, data.equipment_id)


@router.get("/equipment/{equipment_id}/resources", operation_id="listEquipmentResources", response_model=ResourceList)
async def equipment_resources(equipment_id: PositiveId, user: CurrentUser,
                              is_active: bool | None = None,
                              limit: Annotated[int, Query(ge=1)] = 20,
                              offset: Annotated[int, Query(ge=0)] = 0):
    limit = min(limit, 100)
    rows, total = await equipment.rooms(equipment_id, is_active, limit, offset)
    return paginated(rows, total, limit, offset)
