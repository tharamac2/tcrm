import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.lead import Lead


class SMSLog(Base):
    __tablename__ = "sms_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("leads.id"), nullable=True, index=True)
    sent_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    to_number: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    gateway: Mapped[str] = mapped_column(String(20), default="twilio")
    gateway_sid: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="sent")  # sent, delivered, failed
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    lead: Mapped[Optional["Lead"]] = relationship("Lead", foreign_keys=[lead_id])
    sender: Mapped["User"] = relationship("User", foreign_keys=[sent_by])
