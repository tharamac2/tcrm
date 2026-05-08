import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.survey import Survey, SurveyResponse
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/surveys", tags=["surveys"])


class SurveyCreate(BaseModel):
    title: str
    description: Optional[str] = None
    questions: list
    deal_id: Optional[str] = None


class SurveyResponseCreate(BaseModel):
    respondent_name: Optional[str] = None
    respondent_email: Optional[str] = None
    answers: dict
    nps_score: Optional[int] = None


@router.get("")
async def list_surveys(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(Survey)
    if current_user.hierarchy_level == 1:
        q = q.where(Survey.created_by == current_user.id)
    result = await db.execute(q.order_by(Survey.created_at.desc()))
    surveys = result.scalars().all()
    items = []
    for s in surveys:
        d = {c.name: getattr(s, c.name) for c in s.__table__.columns}
        d["response_count"] = (await db.execute(select(func.count(SurveyResponse.id)).where(SurveyResponse.survey_id == s.id))).scalar_one()
        d["survey_url"] = f"/survey/{s.token}"
        items.append(d)
    return {"items": items}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_survey(body: SurveyCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    token = secrets.token_urlsafe(24)
    survey = Survey(**body.model_dump(), token=token, created_by=current_user.id)
    db.add(survey)
    await db.commit()
    await db.refresh(survey)
    d = {c.name: getattr(survey, c.name) for c in survey.__table__.columns}
    d["survey_url"] = f"/survey/{token}"
    return d


@router.get("/public/{token}")
async def get_public_survey(token: str, db: AsyncSession = Depends(get_db)) -> dict:
    s = (await db.execute(select(Survey).where(Survey.token == token, Survey.is_active == 1))).scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Survey not found"})
    return {"id": s.id, "title": s.title, "description": s.description, "questions": s.questions}


@router.post("/public/{token}/respond", status_code=status.HTTP_201_CREATED)
async def submit_response(token: str, body: SurveyResponseCreate, db: AsyncSession = Depends(get_db)) -> dict:
    s = (await db.execute(select(Survey).where(Survey.token == token, Survey.is_active == 1))).scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Survey not found"})
    resp = SurveyResponse(survey_id=s.id, **body.model_dump())
    db.add(resp)
    await db.commit()
    return {"message": "Thank you for your feedback!"}


@router.get("/{survey_id}/responses")
async def get_responses(survey_id: str, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(SurveyResponse).where(SurveyResponse.survey_id == survey_id).order_by(SurveyResponse.submitted_at.desc()))
    responses = result.scalars().all()
    avg_nps = None
    nps_scores = [r.nps_score for r in responses if r.nps_score is not None]
    if nps_scores:
        avg_nps = round(sum(nps_scores) / len(nps_scores), 1)
    return {"items": [{c.name: getattr(r, c.name) for c in r.__table__.columns} for r in responses], "total": len(responses), "avg_nps": avg_nps}
