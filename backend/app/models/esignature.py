import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, ForeignKey, SmallInteger, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class ESignature(Base):
    __tablename__ = "esignatures"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    entity_type: Mapped[str] = mapped_column(String(30), nullable=False)  # quotation, proposal
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    signer_name: Mapped[str] = mapped_column(String(150), nullable=False)
    signer_email: Mapped[str] = mapped_column(String(255), nullable=False)
    signature_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Base64 SVG/PNG
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    signed_at: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, signed, rejected
    requested_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    requester: Mapped["User"] = relationship("User", foreign_keys=[requested_by])
