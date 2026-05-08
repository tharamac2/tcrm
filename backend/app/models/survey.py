import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, ForeignKey, SmallInteger, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.deal import Deal


class Survey(Base):
    __tablename__ = "surveys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    questions: Mapped[list] = mapped_column(JSON, default=list)  # [{id, type, text, options}]
    token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)  # public access token
    deal_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("deals.id"), nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    is_active: Mapped[int] = mapped_column(SmallInteger, default=1)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    creator: Mapped["User"] = relationship("User", foreign_keys=[created_by])
    deal: Mapped[Optional["Deal"]] = relationship("Deal", foreign_keys=[deal_id])
    responses: Mapped[list["SurveyResponse"]] = relationship("SurveyResponse", back_populates="survey")


class SurveyResponse(Base):
    __tablename__ = "survey_responses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    survey_id: Mapped[str] = mapped_column(String(36), ForeignKey("surveys.id"), nullable=False, index=True)
    respondent_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    respondent_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    answers: Mapped[dict] = mapped_column(JSON, default=dict)  # {question_id: answer}
    nps_score: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    submitted_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    survey: Mapped["Survey"] = relationship("Survey", back_populates="responses")
