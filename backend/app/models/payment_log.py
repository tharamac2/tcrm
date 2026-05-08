import uuid
from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from sqlalchemy import String, Text, DateTime, ForeignKey, Numeric, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.deal import Deal


class PaymentLog(Base):
    __tablename__ = "payment_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    deal_id: Mapped[str] = mapped_column(String(36), ForeignKey("deals.id"), nullable=False, index=True)
    gateway: Mapped[str] = mapped_column(String(30), nullable=False)  # razorpay, stripe, manual, bank_transfer, upi
    gateway_payment_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    status: Mapped[str] = mapped_column(String(20), default="captured")  # captured, failed, refunded, pending
    payment_method: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)  # card, upi, netbanking, wallet
    metadata_: Mapped[dict] = mapped_column("metadata_", JSON, default=dict)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recorded_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    paid_at: Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    deal: Mapped["Deal"] = relationship("Deal", foreign_keys=[deal_id])
    recorder: Mapped["User"] = relationship("User", foreign_keys=[recorded_by])
