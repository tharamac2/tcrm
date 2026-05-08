import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, ForeignKey, SmallInteger, JSON, func, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class WorkflowRule(Base):
    __tablename__ = "workflow_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    trigger_entity: Mapped[str] = mapped_column(String(30), nullable=False)  # lead, deal, task, call_log
    trigger_event: Mapped[str] = mapped_column(String(50), nullable=False)  # created, status_changed, overdue, assigned
    conditions: Mapped[list] = mapped_column(JSON, default=list)  # [{field, operator, value}]
    actions: Mapped[list] = mapped_column(JSON, default=list)   # [{type, params}]
    is_active: Mapped[int] = mapped_column(SmallInteger, default=1)
    run_count: Mapped[int] = mapped_column(Integer, default=0)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    creator: Mapped["User"] = relationship("User", foreign_keys=[created_by])
    logs: Mapped[list["WorkflowLog"]] = relationship("WorkflowLog", back_populates="rule")


class WorkflowLog(Base):
    __tablename__ = "workflow_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    rule_id: Mapped[str] = mapped_column(String(36), ForeignKey("workflow_rules.id"), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(30), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False)
    actions_taken: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(20), default="success")  # success, failed
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    executed_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    rule: Mapped["WorkflowRule"] = relationship("WorkflowRule", back_populates="logs")
