import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, DateTime, ForeignKey, SmallInteger, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class NotificationSettings(Base):
    """Per-user notification channel settings."""
    __tablename__ = "notification_settings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    telegram_chat_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    telegram_enabled: Mapped[int] = mapped_column(SmallInteger, default=0)
    slack_webhook_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    slack_enabled: Mapped[int] = mapped_column(SmallInteger, default=0)
    email_enabled: Mapped[int] = mapped_column(SmallInteger, default=1)
    push_enabled: Mapped[int] = mapped_column(SmallInteger, default=1)
    lead_assigned: Mapped[int] = mapped_column(SmallInteger, default=1)
    task_due: Mapped[int] = mapped_column(SmallInteger, default=1)
    payment_overdue: Mapped[int] = mapped_column(SmallInteger, default=1)
    escalation_raised: Mapped[int] = mapped_column(SmallInteger, default=1)
    deal_approved: Mapped[int] = mapped_column(SmallInteger, default=1)
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
