import uuid
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, SmallInteger, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.lead import Lead
    from app.models.user import User


class CallLog(Base):
    __tablename__ = "call_logs"
    __table_args__ = (
        Index("ix_call_logs_called_at", "called_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id: Mapped[str] = mapped_column(String(36), ForeignKey("leads.id"), nullable=False, index=True)
    telecaller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    called_at: Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(SmallInteger, default=0)
    direction: Mapped[str] = mapped_column(String(10), default="outbound")
    outcome: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    next_action: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    follow_up_at: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    lead: Mapped["Lead"] = relationship("Lead", back_populates="call_logs")
    telecaller: Mapped["User"] = relationship("User", foreign_keys=[telecaller_id])
