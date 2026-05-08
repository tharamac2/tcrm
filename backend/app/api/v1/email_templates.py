from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.email_template import EmailTemplate
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/email-templates", tags=["email-templates"])

CATEGORIES = ["general", "follow_up", "quotation", "payment", "welcome", "reminder", "onboarding"]


class TemplateCreate(BaseModel):
    name: str
    subject: str
    body: str
    category: str = "general"
    is_html: int = 0


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    category: Optional[str] = None
    is_html: Optional[int] = None


@router.get("")
async def list_templates(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(EmailTemplate).where(EmailTemplate.is_deleted == 0).order_by(EmailTemplate.category, EmailTemplate.name))
    templates = result.scalars().all()
    return {"items": [{c.name: getattr(t, c.name) for c in t.__table__.columns} for t in templates], "total_count": len(templates)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_template(body: TemplateCreate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    t = EmailTemplate(**body.model_dump(), created_by=current_user.id)
    db.add(t)
    await db.commit()
    await db.refresh(t)
    return {c.name: getattr(t, c.name) for c in t.__table__.columns}


@router.get("/{template_id}")
async def get_template(template_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    t = await db.get(EmailTemplate, template_id)
    if not t or t.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Template not found"})
    return {c.name: getattr(t, c.name) for c in t.__table__.columns}


@router.put("/{template_id}")
async def update_template(template_id: str, body: TemplateUpdate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    t = await db.get(EmailTemplate, template_id)
    if not t or t.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Template not found"})
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(t, k, v)
    await db.commit()
    await db.refresh(t)
    return {c.name: getattr(t, c.name) for c in t.__table__.columns}


@router.delete("/{template_id}")
async def delete_template(template_id: str, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    t = await db.get(EmailTemplate, template_id)
    if not t or t.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Template not found"})
    t.is_deleted = 1
    await db.commit()
    return {"message": "Deleted"}


@router.get("/categories/list")
async def list_categories(current_user: User = Depends(get_current_user)) -> dict:
    return {"categories": CATEGORIES}
