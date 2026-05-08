import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, ForeignKey, SmallInteger, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.lead import Lead


class VideoCallSchedule(Base):
    __tablename__ = "video_call_schedules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    platform: Mapped[str] = mapped_column(String(30), default="google_meet")  # google_meet, zoom, teams, other
    meeting_link: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    meeting_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    password: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    scheduled_at: Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(SmallInteger, default=30)
    lead_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("leads.id"), nullable=True)
    host_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    attendees: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array of emails
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="scheduled")  # scheduled, completed, cancelled
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    host: Mapped["User"] = relationship("User", foreign_keys=[host_id])
    lead: Mapped[Optional["Lead"]] = relationship("Lead", foreign_keys=[lead_id])
