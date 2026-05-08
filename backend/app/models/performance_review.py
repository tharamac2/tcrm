import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, ForeignKey, SmallInteger, Numeric, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class PerformanceReview(Base):
    __tablename__ = "performance_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    employee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    reviewer_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    period: Mapped[str] = mapped_column(String(20), nullable=False)  # Q1-2026, H1-2026, Annual-2026
    ratings: Mapped[dict] = mapped_column(JSON, default=dict)  # {communication:4, teamwork:5, ...}
    overall_rating: Mapped[Optional[float]] = mapped_column(Numeric(3, 1), nullable=True)
    strengths: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    improvements: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    goals_next_period: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    employee_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft, submitted, acknowledged
    submitted_at: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    acknowledged_at: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    employee: Mapped["User"] = relationship("User", foreign_keys=[employee_id])
    reviewer: Mapped["User"] = relationship("User", foreign_keys=[reviewer_id])
