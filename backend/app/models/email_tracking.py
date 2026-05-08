import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, DateTime, ForeignKey, SmallInteger, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.lead import Lead


class TrackedEmail(Base):
    __tablename__ = "tracked_emails"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("leads.id"), nullable=True, index=True)
    sent_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    to_email: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    tracking_pixel_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    open_count: Mapped[int] = mapped_column(Integer, default=0)
    first_opened_at: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    last_opened_at: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    sent_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    lead: Mapped[Optional["Lead"]] = relationship("Lead", foreign_keys=[lead_id])
    sender: Mapped["User"] = relationship("User", foreign_keys=[sent_by])
