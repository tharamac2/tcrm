"""Simple deal win/loss prediction based on historical patterns."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.deal import Deal
from app.models.call_log import CallLog
from app.models.lead import Lead
from app.api.deps import get_current_user, require_level
from app.models.user import User

router = APIRouter(prefix="/predictions", tags=["predictions"])

STAGE_WIN_RATES = {
    "enquiry": 0.10, "quotation": 0.25, "negotiation": 0.50,
    "order_confirmed": 0.80, "invoiced": 0.90, "payment_received": 1.0, "closed_lost": 0.0,
}


@router.get("/deal/{deal_id}")
async def predict_deal(deal_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    deal = await db.get(Deal, deal_id)
    if not deal or deal.is_deleted:
        return {"error": "Deal not found"}
    base_prob = STAGE_WIN_RATES.get(deal.stage, 0.1)
    if deal.lead_id:
        call_count = (await db.execute(select(func.count(CallLog.id)).where(CallLog.lead_id == deal.lead_id))).scalar_one()
        base_prob = min(base_prob + call_count * 0.02, 1.0)
    if deal.probability:
        final_prob = (base_prob * 0.6) + (deal.probability / 100 * 0.4)
    else:
        final_prob = base_prob
    days_open = 0
    if deal.created_at:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        ca = deal.created_at
        if hasattr(ca, "replace"):
            ca = ca.replace(tzinfo=timezone.utc) if ca.tzinfo is None else ca
        days_open = (now - ca).days
    if days_open > 90:
        final_prob *= 0.8
    elif days_open > 60:
        final_prob *= 0.9
    final_prob = round(min(final_prob, 1.0), 3)
    label = "Very Likely" if final_prob >= 0.8 else "Likely" if final_prob >= 0.6 else "Possible" if final_prob >= 0.4 else "Unlikely" if final_prob >= 0.2 else "Very Unlikely"
    return {
        "deal_id": deal_id, "title": deal.title, "stage": deal.stage,
        "win_probability": final_prob, "win_probability_pct": round(final_prob * 100, 1),
        "label": label, "days_open": days_open,
        "factors": {
            "stage_base": STAGE_WIN_RATES.get(deal.stage, 0.1),
            "manual_probability": deal.probability,
            "days_penalty": days_open > 60,
        },
    }


@router.get("/pipeline")
async def pipeline_prediction(current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(Deal).where(Deal.is_deleted == 0, Deal.stage != "closed_lost"))
    deals = result.scalars().all()
    weighted_revenue = 0.0
    for d in deals:
        prob = STAGE_WIN_RATES.get(d.stage, 0.1)
        weighted_revenue += float(d.value) * prob
    return {
        "total_deals": len(deals),
        "weighted_forecast": round(weighted_revenue, 2),
        "by_stage": {
            s: {"count": sum(1 for d in deals if d.stage == s), "probability": STAGE_WIN_RATES.get(s, 0)}
            for s in ["enquiry", "quotation", "negotiation", "order_confirmed", "invoiced"]
        },
    }
