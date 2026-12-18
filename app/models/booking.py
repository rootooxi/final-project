from datetime import datetime
from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Index, String, func, false
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base
class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"))
    resource_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("resources.id"))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(16), server_default="pending")
    comment: Mapped[str|None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    calendar_data_stale: Mapped[bool] = mapped_column(Boolean, server_default=false())
    __table_args__ = (
        CheckConstraint("status IN ('pending','confirmed','cancelled')", name="check_booking_status"),
        CheckConstraint("ends_at - starts_at BETWEEN INTERVAL '15 minutes' AND INTERVAL '8 hours'", name="check_booking_duration"),
        Index("ix_bookings_user_start", "user_id", "starts_at"),
        Index("ix_bookings_user_created", "user_id", "created_at"),
        Index("ix_bookings_resource_start", "resource_id", "starts_at"),
    )