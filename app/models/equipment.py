from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base


class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    __table_args__ = (
        CheckConstraint("char_length(name) >= 1", name="check_equipment_name"),
    )


class ResourceEquipment(Base):
    __tablename__ = "resource_equipment"

    resource_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("resources.id"), primary_key=True)
    equipment_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("equipment.id"), primary_key=True, index=True)
