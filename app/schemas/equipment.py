from pydantic import BaseModel, ConfigDict, Field
from app.schemas.common import Pagination


class CreateEquipmentRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120, pattern=r"\S")


class EquipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class EquipmentList(BaseModel):
    data: list[EquipmentResponse]
    pagination: Pagination


class AttachEquipmentRequest(BaseModel):
    equipment_id: int = Field(ge=1)


class ResourceEquipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    resource_id: int
    equipment_id: int
