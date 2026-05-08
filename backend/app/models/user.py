import uuid
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, SmallInteger, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.role import Role
    from app.models.lead import Lead
    from app.models.deal import Deal
    from app.models.task import Task
    from app.models.notification import Notification


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_role_id", "role_id"),
        Index("ix_users_manager_id", "manager_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    employee_id: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    role_id: Mapped[str] = mapped_column(String(36), ForeignKey("roles.id"), nullable=False)
    hierarchy_level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    manager_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active")
    last_login_at: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    role: Mapped["Role"] = relationship("Role", back_populates="users")
    manager: Mapped[Optional["User"]] = relationship("User", remote_side="User.id", back_populates="subordinates", foreign_keys=[manager_id])
    subordinates: Mapped[list["User"]] = relationship("User", back_populates="manager", foreign_keys=[manager_id])
    leads: Mapped[list["Lead"]] = relationship("Lead", back_populates="assignee", foreign_keys="Lead.assigned_to")
    owned_deals: Mapped[list["Deal"]] = relationship("Deal", back_populates="owner", foreign_keys="Deal.owner_id")
    assigned_tasks: Mapped[list["Task"]] = relationship("Task", back_populates="assignee", foreign_keys="Task.assigned_to")
    notifications: Mapped[list["Notification"]] = relationship("Notification", back_populates="user")
