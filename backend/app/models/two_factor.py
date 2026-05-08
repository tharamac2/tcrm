import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, DateTime, ForeignKey, SmallInteger, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class TwoFactorAuth(Base):
    __tablename__ = "two_factor_auth"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    secret: Mapped[str] = mapped_column(String(64), nullable=False)
    method: Mapped[str] = mapped_column(String(10), default="totp")  # totp, email
    is_enabled: Mapped[int] = mapped_column(SmallInteger, default=0)
    backup_codes: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)  # comma-sep hashed codes
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])


class OTPCode(Base):
    """Short-lived OTP codes for email 2FA / password reset."""
    __tablename__ = "otp_codes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(10), nullable=False)
    purpose: Mapped[str] = mapped_column(String(20), nullable=False)  # 2fa, password_reset
    expires_at: Mapped[DateTime] = mapped_column(DateTime, nullable=False)
    is_used: Mapped[int] = mapped_column(SmallInteger, default=0)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
