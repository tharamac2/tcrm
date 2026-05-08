import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, Date, Time, ForeignKey, SmallInteger, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class BookingSlot(Base):
    """Defines available slots a user publishes for leads to book."""
    __tablename__ = "booking_slots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_minutes: Mapped[int] = mapped_column(SmallInteger, default=30)
    available_days: Mapped[str] = mapped_column(String(50), default="1,2,3,4,5")  # day of week csv
    start_time: Mapped[str] = mapped_column(String(5), default="09:00")
    end_time: Mapped[str] = mapped_column(String(5), default="17:00")
    is_active: Mapped[int] = mapped_column(SmallInteger, default=1)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    bookings: Mapped[list["Booking"]] = relationship("Booking", back_populates="slot")


class Booking(Base):
    """A lead-facing booking of a slot."""
    __tablename__ = "bookings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    slot_id: Mapped[str] = mapped_column(String(36), ForeignKey("booking_slots.id"), nullable=False)
    guest_name: Mapped[str] = mapped_column(String(150), nullable=False)
    guest_email: Mapped[str] = mapped_column(String(255), nullable=False)
    guest_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    booked_date: Mapped[Date] = mapped_column(Date, nullable=False)
    booked_time: Mapped[str] = mapped_column(String(5), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="confirmed")  # confirmed, cancelled, completed
    meeting_link: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    slot: Mapped["BookingSlot"] = relationship("BookingSlot", back_populates="bookings")
