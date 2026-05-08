"""Rule-based AI chatbot that answers questions about CRM data."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from app.core.database import get_db
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.task import Task
from app.models.call_log import CallLog
from app.models.user import User
from app.models.campaign import Campaign
from app.api.deps import get_current_user
from decimal import Decimal
import re

router = APIRouter(prefix="/chatbot", tags=["chatbot"])


class ChatMessage(BaseModel):
    message: str


def _extract_intent(text: str) -> str:
    t = text.lower()
    if any(w in t for w in ["how many lead", "total lead", "lead count", "number of lead"]):
        return "lead_count"
    if any(w in t for w in ["how many deal", "total deal", "deal count", "pipeline"]):
        return "deal_count"
    if any(w in t for w in ["revenue", "how much", "total amount", "money", "income"]):
        return "revenue"
    if any(w in t for w in ["how many call", "call count", "calls made", "total call"]):
        return "call_count"
    if any(w in t for w in ["task", "overdue", "pending task"]):
        return "tasks"
    if any(w in t for w in ["top performer", "best telecaller", "who made most"]):
        return "top_performer"
    if any(w in t for w in ["conversion rate", "convert", "how many converted"]):
        return "conversion"
    if any(w in t for w in ["campaign", "marketing"]):
        return "campaigns"
    if any(w in t for w in ["overdue", "late payment", "missed"]):
        return "overdue"
    if any(w in t for w in ["help", "what can you", "what do you know", "commands"]):
        return "help"
    return "unknown"


@router.post("/ask")
async def ask_chatbot(
    body: ChatMessage,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    intent = _extract_intent(body.message)
    reply = ""

    if intent == "lead_count":
        total = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0))).scalar_one()
        my_leads = (await db.execute(select(func.count(Lead.id)).where(Lead.assigned_to == current_user.id, Lead.is_deleted == 0))).scalar_one()
        new_leads = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.status == "new"))).scalar_one()
        reply = f"There are **{total} total leads** in the CRM. You personally have **{my_leads} leads** assigned. **{new_leads} leads** are still in 'New' status and need attention."

    elif intent == "deal_count":
        total = (await db.execute(select(func.count(Deal.id)).where(Deal.is_deleted == 0))).scalar_one()
        pipeline = (await db.execute(select(func.sum(Deal.value)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
        reply = f"There are **{total} active deals** with a total pipeline value of **₹{float(pipeline):,.0f}**."

    elif intent == "revenue":
        received = (await db.execute(select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
        pipeline = (await db.execute(select(func.sum(Deal.value)).where(Deal.is_deleted == 0))).scalar_one() or Decimal("0")
        outstanding = float(pipeline) - float(received)
        reply = f"Revenue received so far: **₹{float(received):,.0f}**. Total pipeline: **₹{float(pipeline):,.0f}**. Outstanding: **₹{outstanding:,.0f}**."

    elif intent == "call_count":
        from datetime import datetime, timezone, timedelta
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0)
        today_count = (await db.execute(select(func.count(CallLog.id)).where(CallLog.called_at >= today))).scalar_one()
        total = (await db.execute(select(func.count(CallLog.id)))).scalar_one()
        my_today = (await db.execute(select(func.count(CallLog.id)).where(CallLog.telecaller_id == current_user.id, CallLog.called_at >= today))).scalar_one()
        reply = f"**{today_count} calls** were made today company-wide. You personally made **{my_today} calls today**. Total all-time: **{total} calls**."

    elif intent == "tasks":
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        overdue = (await db.execute(select(func.count(Task.id)).where(Task.is_deleted == 0, Task.due_date < now, Task.status.in_(["pending", "in_progress"])))).scalar_one()
        my_pending = (await db.execute(select(func.count(Task.id)).where(Task.assigned_to == current_user.id, Task.is_deleted == 0, Task.status.in_(["pending", "in_progress"])))).scalar_one()
        reply = f"There are **{overdue} overdue tasks** company-wide. You have **{my_pending} pending/in-progress tasks** assigned to you."

    elif intent == "top_performer":
        result = await db.execute(
            select(User.full_name, func.count(CallLog.id).label("calls"))
            .join(CallLog, CallLog.telecaller_id == User.id)
            .group_by(User.id, User.full_name)
            .order_by(func.count(CallLog.id).desc())
            .limit(3)
        )
        rows = result.all()
        if rows:
            names = ", ".join(f"**{r[0]}** ({r[1]} calls)" for r in rows)
            reply = f"Top performers by call volume: {names}."
        else:
            reply = "No call data available yet to determine top performers."

    elif intent == "conversion":
        total = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0))).scalar_one()
        converted = (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.status == "converted"))).scalar_one()
        rate = round(converted / total * 100, 1) if total > 0 else 0
        reply = f"The overall lead conversion rate is **{rate}%** ({converted} converted out of {total} total leads)."

    elif intent == "campaigns":
        active = (await db.execute(select(func.count(Campaign.id)).where(Campaign.status == "active", Campaign.is_deleted == 0))).scalar_one()
        total = (await db.execute(select(func.count(Campaign.id)).where(Campaign.is_deleted == 0))).scalar_one()
        reply = f"There are **{active} active campaigns** out of {total} total campaigns."

    elif intent == "overdue":
        from datetime import date
        today = date.today()
        overdue_deals = (await db.execute(select(func.count(Deal.id)).where(Deal.is_deleted == 0, Deal.payment_status.in_(["pending", "partial"]), Deal.payment_due_date < today))).scalar_one()
        reply = f"There are **{overdue_deals} deals with overdue payments**. Visit the Deals page to take action."

    elif intent == "help":
        reply = (
            "I can answer questions like:\n"
            "• *How many leads do we have?*\n"
            "• *What's our total revenue?*\n"
            "• *How many calls were made today?*\n"
            "• *What's our conversion rate?*\n"
            "• *Who is the top performer?*\n"
            "• *How many overdue deals are there?*\n"
            "• *How many tasks are overdue?*"
        )
    else:
        reply = (
            "I didn't quite understand that. Try asking:\n"
            "• *How many leads do we have?*\n"
            "• *What's our total revenue?*\n"
            "• *Who is the top performer?*\n"
            "Type **help** to see all supported questions."
        )

    return {"reply": reply, "intent": intent}
