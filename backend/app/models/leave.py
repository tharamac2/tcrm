import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Text, Date, DateTime, ForeignKey, SmallInteger, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    leave_type: Mapped[str] = mapped_column(String(30), nullable=False)  # casual, sick, earned, unpaid, maternity
    from_date: Mapped[Date] = mapped_column(Date, nullable=False)
    to_date: Mapped[Date] = mapped_column(Date, nullable=False)
    days: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, approved, rejected, cancelled
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    reviewer_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    reviewer: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by])


class LeaveBalance(Base):
    __tablename__ = "leave_balances"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    year: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    casual_total: Mapped[int] = mapped_column(SmallInteger, default=12)
    casual_used: Mapped[int] = mapped_column(SmallInteger, default=0)
    sick_total: Mapped[int] = mapped_column(SmallInteger, default=7)
    sick_used: Mapped[int] = mapped_column(SmallInteger, default=0)
    earned_total: Mapped[int] = mapped_column(SmallInteger, default=15)
    earned_used: Mapped[int] = mapped_column(SmallInteger, default=0)

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
