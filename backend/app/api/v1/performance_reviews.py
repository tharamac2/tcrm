from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.performance_review import PerformanceReview
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/performance-reviews", tags=["performance-reviews"])

RATING_CATEGORIES = ["communication", "teamwork", "productivity", "quality", "initiative", "attendance", "leadership"]


class ReviewCreate(BaseModel):
    employee_id: str
    period: str
    ratings: dict
    overall_rating: Optional[float] = None
    strengths: Optional[str] = None
    improvements: Optional[str] = None
    goals_next_period: Optional[str] = None


class ReviewUpdate(BaseModel):
    ratings: Optional[dict] = None
    overall_rating: Optional[float] = None
    strengths: Optional[str] = None
    improvements: Optional[str] = None
    goals_next_period: Optional[str] = None
    status: Optional[str] = None
    employee_comment: Optional[str] = None


@router.get("")
async def list_reviews(
    employee_id: str = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(PerformanceReview)
    if current_user.hierarchy_level == 1:
        q = q.where(PerformanceReview.employee_id == current_user.id)
    elif employee_id:
        q = q.where(PerformanceReview.employee_id == employee_id)
    result = await db.execute(q.order_by(PerformanceReview.created_at.desc()))
    reviews = result.scalars().all()
    items = []
    for r in reviews:
        d = {c.name: getattr(r, c.name) for c in r.__table__.columns}
        emp = await db.get(User, r.employee_id)
        rev = await db.get(User, r.reviewer_id)
        d["employee_name"] = emp.full_name if emp else "Unknown"
        d["reviewer_name"] = rev.full_name if rev else "Unknown"
        items.append(d)
    return {"items": items, "total_count": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_review(body: ReviewCreate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    if not body.overall_rating and body.ratings:
        vals = [v for v in body.ratings.values() if isinstance(v, (int, float))]
        body.overall_rating = round(sum(vals) / len(vals), 1) if vals else None
    review = PerformanceReview(**body.model_dump(), reviewer_id=current_user.id)
    db.add(review)
    await db.commit()
    await db.refresh(review)
    return {c.name: getattr(review, c.name) for c in review.__table__.columns}


@router.get("/{review_id}")
async def get_review(review_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    r = await db.get(PerformanceReview, review_id)
    if not r:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Review not found"})
    if current_user.hierarchy_level == 1 and r.employee_id != current_user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    return {c.name: getattr(r, c.name) for c in r.__table__.columns}


@router.put("/{review_id}")
async def update_review(review_id: str, body: ReviewUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    r = await db.get(PerformanceReview, review_id)
    if not r:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Review not found"})
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(r, k, v)
    if body.status == "submitted":
        r.submitted_at = datetime.now(timezone.utc)
    elif body.status == "acknowledged":
        r.acknowledged_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(r)
    return {c.name: getattr(r, c.name) for c in r.__table__.columns}


@router.get("/meta/categories")
async def get_categories(current_user: User = Depends(get_current_user)) -> dict:
    return {"categories": RATING_CATEGORIES}
