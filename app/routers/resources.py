from typing import Annotated

from fastapi import APIRouter, Path, Query, Response

from app.routers.auth import CurrentUser
from app.schemas.resources import CreateResourceRequest, ResourceList, ResourceResponse
from app.services import resources

router = APIRouter(prefix="/resources", tags=["resources"])


@router.post("", status_code=201, operation_id="createResource", response_model=ResourceResponse)
async def create_resource(data: CreateResourceRequest, user: CurrentUser, response: Response):
    resource = await resources.create(user, data.name, data.capacity, data.is_active)
    response.headers["Location"] = f"/api/v1/resources/{resource.id}"
    return resource


@router.get("", operation_id="listResources", response_model=ResourceList)
async def list_resources(
    user: CurrentUser,
    is_active: bool | None = None,
    limit: Annotated[int, Query(ge=1)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    limit = min(limit, 100)
    items, total = await resources.page(is_active, limit, offset)
    return {
        "data": items,
        "pagination": {
            "limit": limit,
            "offset": offset,
            "total": total,
            "has_more": offset + len(items) < total,
        },
    }


@router.get("/{resource_id}", operation_id="getResource", response_model=ResourceResponse)
async def get_resource(resource_id: Annotated[int, Path(ge=1)], user: CurrentUser):
    return await resources.get(resource_id)
