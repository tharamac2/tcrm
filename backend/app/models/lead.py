import uuid
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, SmallInteger, DateTime, ForeignKey, Index, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.campaign import Campaign
    from app.models.deal import Deal
    from app.models.call_log import CallLog


class Lead(Base):
    __tablename__ = "leads"
    __table_args__ = (
        Index("ix_leads_assigned_status", "assigned_to", "status"),
        Index("ix_leads_assigned_followup", "assigned_to", "next_follow_up"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    contact_name: Mapped[str] = mapped_column(String(150), nullable=False)
    company_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    whatsapp: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    campaign_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("campaigns.id"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="new", index=True)
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    assigned_to: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    created_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    next_follow_up: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True, index=True)
    last_contacted: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata_", JSON, default=dict)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    assignee: Mapped[Optional["User"]] = relationship("User", back_populates="leads", foreign_keys=[assigned_to])
    creator: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by])
    campaign: Mapped[Optional["Campaign"]] = relationship("Campaign", back_populates="leads")
    deals: Mapped[list["Deal"]] = relationship("Deal", back_populates="lead")
    call_logs: Mapped[list["CallLog"]] = relationship("CallLog", back_populates="lead")
