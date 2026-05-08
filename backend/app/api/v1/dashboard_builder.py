from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.dashboard_widget import DashboardWidget
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/dashboard-builder", tags=["dashboard-builder"])

WIDGET_TYPES = ["stat_card", "bar_chart", "pie_chart", "line_chart", "table", "funnel"]
METRICS = ["lead_count", "deal_value", "revenue", "call_count", "task_count", "conversion_rate", "overdue_deals", "active_campaigns"]


class WidgetCreate(BaseModel):
    widget_type: str
    title: str
    config: dict = {}
    position_x: int = 0
    position_y: int = 0
    width: int = 4
    height: int = 4


class WidgetUpdate(BaseModel):
    title: Optional[str] = None
    config: Optional[dict] = None
    position_x: Optional[int] = None
    position_y: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None


@router.get("")
async def list_widgets(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(DashboardWidget).where(DashboardWidget.user_id == current_user.id).order_by(DashboardWidget.position_y, DashboardWidget.position_x))
    widgets = result.scalars().all()
    return {"items": [{c.name: getattr(w, c.name) for c in w.__table__.columns} for w in widgets]}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_widget(body: WidgetCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    w = DashboardWidget(**body.model_dump(), user_id=current_user.id)
    db.add(w)
    await db.commit()
    await db.refresh(w)
    return {c.name: getattr(w, c.name) for c in w.__table__.columns}


@router.put("/{widget_id}")
async def update_widget(widget_id: str, body: WidgetUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    w = await db.get(DashboardWidget, widget_id)
    if not w or w.user_id != current_user.id:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Widget not found"})
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(w, k, v)
    await db.commit()
    await db.refresh(w)
    return {c.name: getattr(w, c.name) for c in w.__table__.columns}


@router.delete("/{widget_id}")
async def delete_widget(widget_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    w = await db.get(DashboardWidget, widget_id)
    if not w or w.user_id != current_user.id:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Widget not found"})
    await db.delete(w)
    await db.commit()
    return {"message": "Deleted"}


@router.get("/meta")
async def get_widget_meta(current_user: User = Depends(get_current_user)) -> dict:
    return {"widget_types": WIDGET_TYPES, "metrics": METRICS}


@router.get("/data/{widget_id}")
async def get_widget_data(widget_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    from app.models.lead import Lead
    from app.models.deal import Deal
    from app.models.call_log import CallLog
    from decimal import Decimal
    w = await db.get(DashboardWidget, widget_id)
    if not w or w.user_id != current_user.id:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Widget not found"})
    metric = w.config.get("metric", "lead_count")
    if metric == "lead_count":
        value = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0))).scalar_one()
        return {"value": value, "label": "Total Leads"}
    elif metric == "revenue":
        value = (await db.execute(select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
        return {"value": float(value), "label": "Revenue Received"}
    elif metric == "call_count":
        value = (await db.execute(select(func.count(CallLog.id)))).scalar_one()
        return {"value": value, "label": "Total Calls"}
    elif metric == "deal_value":
        value = (await db.execute(select(func.sum(Deal.value)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
        return {"value": float(value), "label": "Pipeline Value"}
    return {"value": 0, "label": metric}
