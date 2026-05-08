"""Writes all v4 backend API route files for Tharamac CRM."""
import os

BASE = "C:/Users/ADMIN/Desktop/TCRM/backend/app/api/v1"

def w(filename, content):
    path = os.path.join(BASE, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"  wrote {filename}")


# ── AI CHATBOT ─────────────────────────────────────────────────────────────────
w("chatbot.py", """
\"\"\"Rule-based AI chatbot that answers questions about CRM data.\"\"\"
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
            "I can answer questions like:\\n"
            "• *How many leads do we have?*\\n"
            "• *What's our total revenue?*\\n"
            "• *How many calls were made today?*\\n"
            "• *What's our conversion rate?*\\n"
            "• *Who is the top performer?*\\n"
            "• *How many overdue deals are there?*\\n"
            "• *How many tasks are overdue?*"
        )
    else:
        reply = (
            "I didn't quite understand that. Try asking:\\n"
            "• *How many leads do we have?*\\n"
            "• *What's our total revenue?*\\n"
            "• *Who is the top performer?*\\n"
            "Type **help** to see all supported questions."
        )

    return {"reply": reply, "intent": intent}
""")


# ── SMART LEAD ASSIGNMENT ──────────────────────────────────────────────────────
w("smart_assign.py", """
\"\"\"Smart lead assignment based on telecaller workload and performance score.\"\"\"
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from app.core.database import get_db
from app.models.lead import Lead
from app.models.call_log import CallLog
from app.models.user import User
from app.models.role import Role
from app.api.deps import require_level

router = APIRouter(prefix="/smart-assign", tags=["smart-assign"])


async def _score_telecaller(db: AsyncSession, user: User) -> float:
    assigned = (await db.execute(select(func.count(Lead.id)).where(Lead.assigned_to == user.id, Lead.is_deleted == 0))).scalar_one()
    converted = (await db.execute(select(func.count(Lead.id)).where(Lead.assigned_to == user.id, Lead.is_deleted == 0, Lead.status == "converted"))).scalar_one()
    calls_week = (await db.execute(select(func.count(CallLog.id)).where(CallLog.telecaller_id == user.id))).scalar_one()
    workload_score = max(0, 100 - assigned * 2)
    conv_score = (converted / assigned * 100) if assigned > 0 else 0
    activity_score = min(calls_week, 50)
    return workload_score * 0.4 + conv_score * 0.4 + activity_score * 0.2


@router.get("/recommendation")
async def get_assignment_recommendation(
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tele_role = (await db.execute(select(Role).where(Role.name == "Telecaller"))).scalar_one_or_none()
    if not tele_role:
        return {"recommendations": []}
    telecallers_result = await db.execute(select(User).where(User.role_id == tele_role.id, User.status == "active", User.is_deleted == 0))
    telecallers = telecallers_result.scalars().all()
    scored = []
    for tc in telecallers:
        score = await _score_telecaller(db, tc)
        assigned_count = (await db.execute(select(func.count(Lead.id)).where(Lead.assigned_to == tc.id, Lead.is_deleted == 0))).scalar_one()
        scored.append({"user_id": tc.id, "name": tc.full_name, "score": round(score, 1), "current_load": assigned_count})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return {"recommendations": scored[:5], "best_choice": scored[0] if scored else None}


class SmartAssignBulk(BaseModel):
    lead_ids: list[str]


@router.post("/bulk")
async def smart_assign_leads(
    body: SmartAssignBulk,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    rec = await get_assignment_recommendation(current_user, db)
    best = rec.get("best_choice")
    if not best:
        return {"assigned": 0, "message": "No telecallers available"}
    leads_result = await db.execute(select(Lead).where(Lead.id.in_(body.lead_ids), Lead.is_deleted == 0))
    leads = leads_result.scalars().all()
    for lead in leads:
        lead.assigned_to = best["user_id"]
    await db.commit()
    return {"assigned": len(leads), "assigned_to": best["name"], "user_id": best["user_id"]}
""")


# ── SENTIMENT ANALYSIS ─────────────────────────────────────────────────────────
w("sentiment.py", """
\"\"\"Rule-based sentiment analysis on call notes and messages.\"\"\"
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.core.database import get_db
from app.models.call_log import CallLog
from app.models.lead import Lead
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/sentiment", tags=["sentiment"])

POSITIVE = ["interested", "great", "excellent", "positive", "happy", "love", "perfect", "amazing", "good", "nice", "yes", "confirmed", "agreed", "wonderful", "fantastic", "sure", "definitely", "absolutely"]
NEGATIVE = ["not interested", "no", "cancel", "angry", "bad", "terrible", "awful", "worst", "reject", "refuse", "stop", "don't call", "do not call", "remove", "unsubscribe", "complaint", "problem", "issue", "disappointed"]
NEUTRAL  = ["maybe", "think", "consider", "later", "callback", "follow up", "discuss", "check", "review", "pending"]


def _analyze(text: str) -> dict:
    if not text:
        return {"sentiment": "neutral", "score": 0, "confidence": 0.0}
    t = text.lower()
    pos = sum(1 for w in POSITIVE if w in t)
    neg = sum(1 for w in NEGATIVE if w in t)
    neu = sum(1 for w in NEUTRAL if w in t)
    total = pos + neg + neu or 1
    if pos > neg:
        return {"sentiment": "positive", "score": pos - neg, "confidence": round(pos / total, 2)}
    elif neg > pos:
        return {"sentiment": "negative", "score": neg - pos, "confidence": round(neg / total, 2)}
    return {"sentiment": "neutral", "score": 0, "confidence": round(neu / total, 2)}


class TextInput(BaseModel):
    text: str


@router.post("/analyze")
async def analyze_text(body: TextInput, current_user: User = Depends(get_current_user)) -> dict:
    return _analyze(body.text)


@router.get("/lead/{lead_id}")
async def lead_sentiment(lead_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(CallLog).where(CallLog.lead_id == lead_id).order_by(CallLog.called_at.desc()).limit(10))
    logs = result.scalars().all()
    if not logs:
        return {"sentiment": "neutral", "score": 0, "note": "No call logs found"}
    all_text = " ".join(l.notes or "" for l in logs)
    analysis = _analyze(all_text)
    analysis["call_count"] = len(logs)
    analysis["latest_outcome"] = logs[0].outcome if logs else None
    return analysis
""")


# ── DEAL PREDICTION ────────────────────────────────────────────────────────────
w("deal_prediction.py", """
\"\"\"Simple deal win/loss prediction based on historical patterns.\"\"\"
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
""")


# ── PRODUCT CATALOG ────────────────────────────────────────────────────────────
w("products.py", """
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from decimal import Decimal
from typing import Optional
from app.core.database import get_db
from app.models.product import Product
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/products", tags=["products"])


class ProductCreate(BaseModel):
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    unit: str = "unit"
    price: Decimal
    currency: str = "INR"
    tax_percent: Decimal = Decimal("0")
    discount_percent: Decimal = Decimal("0")
    tags: list = []


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    price: Optional[Decimal] = None
    tax_percent: Optional[Decimal] = None
    discount_percent: Optional[Decimal] = None
    is_active: Optional[int] = None
    tags: Optional[list] = None


@router.get("")
async def list_products(
    category: str = Query(None),
    search: str = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(Product).where(Product.is_deleted == 0, Product.is_active == 1)
    if category:
        q = q.where(Product.category == category)
    if search:
        q = q.where(Product.name.ilike(f"%{search}%"))
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    result = await db.execute(q.order_by(Product.category, Product.name).offset((page-1)*limit).limit(limit))
    products = result.scalars().all()
    return {"items": [{c.name: getattr(p, c.name) for c in p.__table__.columns} for p in products], "total_count": total}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_product(body: ProductCreate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    p = Product(**body.model_dump(), created_by=current_user.id)
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return {c.name: getattr(p, c.name) for c in p.__table__.columns}


@router.get("/categories")
async def list_categories(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(Product.category).where(Product.is_deleted == 0, Product.category.isnot(None)).distinct())
    cats = [r[0] for r in result.all() if r[0]]
    return {"categories": sorted(cats)}


@router.get("/{product_id}")
async def get_product(product_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    p = await db.get(Product, product_id)
    if not p or p.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Product not found"})
    return {c.name: getattr(p, c.name) for c in p.__table__.columns}


@router.put("/{product_id}")
async def update_product(product_id: str, body: ProductUpdate, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    p = await db.get(Product, product_id)
    if not p or p.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Product not found"})
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    await db.commit()
    await db.refresh(p)
    return {c.name: getattr(p, c.name) for c in p.__table__.columns}


@router.delete("/{product_id}")
async def delete_product(product_id: str, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    p = await db.get(Product, product_id)
    if not p or p.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Product not found"})
    p.is_deleted = 1
    await db.commit()
    return {"message": "Deleted"}
""")


# ── DOCUMENTS ─────────────────────────────────────────────────────────────────
w("documents.py", """
import os, uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.document import Document
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "uploads", "documents")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".png", ".jpg", ".jpeg", ".txt", ".csv", ".zip"}
MAX_SIZE_MB = 25


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_document(
    entity_type: str, entity_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail={"code": "INVALID_FILE_TYPE", "message": f"Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"})
    content = await file.read()
    if len(content) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail={"code": "FILE_TOO_LARGE", "message": f"Max {MAX_SIZE_MB}MB"})
    file_id = str(uuid.uuid4())
    filename = f"{file_id}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(content)
    doc = Document(
        name=file.filename or filename, file_path=f"/uploads/documents/{filename}",
        file_size=len(content), mime_type=file.content_type or "application/octet-stream",
        entity_type=entity_type, entity_id=entity_id, uploaded_by=current_user.id,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    return {c.name: getattr(doc, c.name) for c in doc.__table__.columns}


@router.get("")
async def list_documents(
    entity_type: str = Query(...), entity_id: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Document).where(Document.entity_type == entity_type, Document.entity_id == entity_id, Document.is_deleted == 0).order_by(Document.created_at.desc()))
    docs = result.scalars().all()
    return {"items": [{c.name: getattr(d, c.name) for c in d.__table__.columns} for d in docs], "total_count": len(docs)}


@router.delete("/{doc_id}")
async def delete_document(doc_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    doc = await db.get(Document, doc_id)
    if not doc or doc.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Document not found"})
    doc.is_deleted = 1
    await db.commit()
    return {"message": "Deleted"}
""")


# ── TASK COMMENTS ──────────────────────────────────────────────────────────────
w("task_comments.py", """
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.task_comment import TaskComment
from app.models.task import Task
from app.models.user import User
from app.models.notification import Notification
from app.api.deps import get_current_user

router = APIRouter(prefix="/task-comments", tags=["task-comments"])


class CommentCreate(BaseModel):
    content: str
    mentions: Optional[list[str]] = None  # list of user_ids


@router.get("/{task_id}")
async def list_comments(task_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(TaskComment).where(TaskComment.task_id == task_id, TaskComment.is_deleted == 0).order_by(TaskComment.created_at.asc()))
    comments = result.scalars().all()
    items = []
    for c in comments:
        u = await db.get(User, c.user_id)
        d = {col.name: getattr(c, col.name) for col in c.__table__.columns}
        d["author_name"] = u.full_name if u else "Unknown"
        d["author_avatar"] = u.avatar_url if u else None
        items.append(d)
    return {"items": items, "total_count": len(items)}


@router.post("/{task_id}", status_code=status.HTTP_201_CREATED)
async def create_comment(task_id: str, body: CommentCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    task = await db.get(Task, task_id)
    if not task or task.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Task not found"})
    mentions_str = ",".join(body.mentions) if body.mentions else None
    comment = TaskComment(task_id=task_id, user_id=current_user.id, content=body.content, mentions=mentions_str)
    db.add(comment)
    if body.mentions:
        for uid in body.mentions:
            notif = Notification(user_id=uid, title="You were mentioned", body=f"{current_user.full_name} mentioned you in a comment on task: {task.title}", type="message", link_entity_type="task", link_entity_id=task_id)
            db.add(notif)
    await db.commit()
    await db.refresh(comment)
    d = {col.name: getattr(comment, col.name) for col in comment.__table__.columns}
    d["author_name"] = current_user.full_name
    return d


@router.delete("/{comment_id}")
async def delete_comment(comment_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    c = await db.get(TaskComment, comment_id)
    if not c or c.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Comment not found"})
    if c.user_id != current_user.id and current_user.hierarchy_level < 3:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Access denied"})
    c.is_deleted = 1
    await db.commit()
    return {"message": "Deleted"}
""")


# ── SHARED NOTES ───────────────────────────────────────────────────────────────
w("shared_notes.py", """
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.shared_note import SharedNote
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/notes", tags=["notes"])


class NoteUpsert(BaseModel):
    entity_type: str
    entity_id: str
    content: str


@router.get("")
async def get_notes(entity_type: str, entity_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(SharedNote).where(SharedNote.entity_type == entity_type, SharedNote.entity_id == entity_id).order_by(SharedNote.created_at.asc()))
    notes = result.scalars().all()
    items = []
    for n in notes:
        creator = await db.get(User, n.created_by)
        d = {c.name: getattr(n, c.name) for c in n.__table__.columns}
        d["author_name"] = creator.full_name if creator else "Unknown"
        items.append(d)
    return {"items": items}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_note(body: NoteUpsert, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    note = SharedNote(entity_type=body.entity_type, entity_id=body.entity_id, content=body.content, created_by=current_user.id)
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return {c.name: getattr(note, c.name) for c in note.__table__.columns}


@router.put("/{note_id}")
async def update_note(note_id: str, body: NoteUpsert, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    note = await db.get(SharedNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Note not found"})
    note.content = body.content
    note.updated_by = current_user.id
    await db.commit()
    await db.refresh(note)
    return {c.name: getattr(note, c.name) for c in note.__table__.columns}


@router.delete("/{note_id}")
async def delete_note(note_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    note = await db.get(SharedNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Note not found"})
    await db.delete(note)
    await db.commit()
    return {"message": "Deleted"}
""")


# ── DEAL APPROVAL ──────────────────────────────────────────────────────────────
w("deal_approvals.py", """
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from decimal import Decimal
from typing import Optional
from app.core.database import get_db
from app.models.deal_approval import DealApproval
from app.models.deal import Deal
from app.models.notification import Notification
from app.models.user import User
from app.api.deps import get_current_user, require_level

router = APIRouter(prefix="/deal-approvals", tags=["deal-approvals"])

APPROVAL_THRESHOLD = Decimal("100000")


class ApprovalRequest(BaseModel):
    deal_id: str
    reason: Optional[str] = None


class ApprovalDecision(BaseModel):
    status: str  # approved / rejected
    note: Optional[str] = None


@router.get("")
async def list_approvals(current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(DealApproval)
    if current_user.hierarchy_level == 2:
        q = q.where(DealApproval.approver_id == current_user.id)
    result = await db.execute(q.order_by(DealApproval.created_at.desc()).limit(100))
    approvals = result.scalars().all()
    items = []
    for a in approvals:
        d = {c.name: getattr(a, c.name) for c in a.__table__.columns}
        deal = await db.get(Deal, a.deal_id)
        d["deal_title"] = deal.title if deal else "Unknown"
        d["deal_value"] = float(deal.value) if deal else 0
        items.append(d)
    return {"items": items, "total_count": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def request_approval(body: ApprovalRequest, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    deal = await db.get(Deal, body.deal_id)
    if not deal or deal.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Deal not found"})
    approver_id = current_user.manager_id
    approval = DealApproval(deal_id=body.deal_id, requested_by=current_user.id, approver_id=approver_id, threshold_value=deal.value, reason=body.reason)
    db.add(approval)
    if approver_id:
        notif = Notification(user_id=approver_id, title="Deal Approval Required", body=f"Deal '{deal.title}' worth ₹{float(deal.value):,.0f} requires your approval.", type="system", link_entity_type="deal", link_entity_id=deal.id)
        db.add(notif)
    await db.commit()
    await db.refresh(approval)
    return {c.name: getattr(approval, c.name) for c in approval.__table__.columns}


@router.post("/{approval_id}/decide")
async def decide_approval(approval_id: str, body: ApprovalDecision, current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    approval = await db.get(DealApproval, approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Approval not found"})
    approval.status = body.status
    approval.approver_id = current_user.id
    approval.approver_note = body.note
    approval.decided_at = datetime.now(timezone.utc)
    notif = Notification(user_id=approval.requested_by, title=f"Deal Approval {body.status.capitalize()}", body=f"Your deal approval request has been {body.status}. {body.note or ''}", type="system", link_entity_type="deal", link_entity_id=approval.deal_id)
    db.add(notif)
    await db.commit()
    return {"message": f"Deal approval {body.status}"}
""")


# ── QR CODE ────────────────────────────────────────────────────────────────────
w("qr_codes.py", """
\"\"\"QR code generator for contact cards, booking links, and payment links.\"\"\"
import io, base64
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/qr", tags=["qr"])


def _make_qr_b64(data: str) -> str:
    import qrcode
    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


@router.get("/contact")
async def contact_qr(current_user: User = Depends(get_current_user)) -> dict:
    vcard = f"BEGIN:VCARD\\nVERSION:3.0\\nFN:{current_user.full_name}\\nEMAIL:{current_user.email}\\nORG:Tharamac\\nEND:VCARD"
    return {"qr_base64": _make_qr_b64(vcard), "data": vcard, "type": "vcard"}


@router.get("/url")
async def url_qr(url: str = Query(...), current_user: User = Depends(get_current_user)) -> dict:
    return {"qr_base64": _make_qr_b64(url), "data": url, "type": "url"}


@router.get("/contact.png")
async def contact_qr_image(current_user: User = Depends(get_current_user)) -> Response:
    import qrcode
    vcard = f"BEGIN:VCARD\\nVERSION:3.0\\nFN:{current_user.full_name}\\nEMAIL:{current_user.email}\\nORG:Tharamac\\nEND:VCARD"
    img = qrcode.make(vcard)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png", headers={"Content-Disposition": f"attachment; filename=contact-{current_user.id[:8]}.png"})
""")


# ── 2FA ────────────────────────────────────────────────────────────────────────
w("two_factor.py", """
\"\"\"Two-Factor Authentication: TOTP + Email OTP.\"\"\"
import secrets, string
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.core.database import get_db
from app.models.two_factor import TwoFactorAuth, OTPCode
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/2fa", tags=["2fa"])


def _generate_otp(length: int = 6) -> str:
    return "".join(secrets.choice(string.digits) for _ in range(length))


@router.get("/status")
async def get_2fa_status(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    tfa = (await db.execute(select(TwoFactorAuth).where(TwoFactorAuth.user_id == current_user.id))).scalar_one_or_none()
    return {"enabled": bool(tfa and tfa.is_enabled), "method": tfa.method if tfa else None}


@router.post("/setup/totp")
async def setup_totp(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    import pyotp
    secret = pyotp.random_base32()
    tfa = (await db.execute(select(TwoFactorAuth).where(TwoFactorAuth.user_id == current_user.id))).scalar_one_or_none()
    if tfa:
        tfa.secret = secret
        tfa.method = "totp"
        tfa.is_enabled = 0
    else:
        tfa = TwoFactorAuth(user_id=current_user.id, secret=secret, method="totp")
        db.add(tfa)
    await db.commit()
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(name=current_user.email, issuer_name="Tharamac CRM")
    return {"secret": secret, "otpauth_uri": uri, "qr_hint": "Use Google Authenticator or Authy to scan the QR code"}


class TOTPVerify(BaseModel):
    code: str


@router.post("/setup/totp/verify")
async def verify_totp_setup(body: TOTPVerify, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    import pyotp
    tfa = (await db.execute(select(TwoFactorAuth).where(TwoFactorAuth.user_id == current_user.id))).scalar_one_or_none()
    if not tfa:
        raise HTTPException(status_code=400, detail={"code": "NOT_SETUP", "message": "2FA not set up"})
    totp = pyotp.TOTP(tfa.secret)
    if not totp.verify(body.code, valid_window=1):
        raise HTTPException(status_code=400, detail={"code": "INVALID_CODE", "message": "Invalid TOTP code"})
    tfa.is_enabled = 1
    await db.commit()
    return {"message": "2FA enabled successfully"}


@router.post("/disable")
async def disable_2fa(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    tfa = (await db.execute(select(TwoFactorAuth).where(TwoFactorAuth.user_id == current_user.id))).scalar_one_or_none()
    if tfa:
        tfa.is_enabled = 0
        await db.commit()
    return {"message": "2FA disabled"}


@router.post("/send-otp")
async def send_email_otp(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    code = _generate_otp()
    expires = datetime.now(timezone.utc) + timedelta(minutes=10)
    otp = OTPCode(user_id=current_user.id, code=code, purpose="2fa", expires_at=expires)
    db.add(otp)
    await db.commit()
    from app.tasks.email_sender import send_email
    send_email(current_user.email, "Your Tharamac CRM OTP", f"<p>Your OTP is: <strong>{code}</strong>. Valid for 10 minutes.</p>")
    return {"message": f"OTP sent to {current_user.email}"}


class OTPVerify(BaseModel):
    code: str


@router.post("/verify-otp")
async def verify_otp(body: OTPVerify, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    now = datetime.now(timezone.utc)
    otp = (await db.execute(
        select(OTPCode).where(OTPCode.user_id == current_user.id, OTPCode.code == body.code, OTPCode.purpose == "2fa", OTPCode.is_used == 0, OTPCode.expires_at > now).order_by(OTPCode.created_at.desc())
    )).scalar_one_or_none()
    if not otp:
        raise HTTPException(status_code=400, detail={"code": "INVALID_OTP", "message": "Invalid or expired OTP"})
    otp.is_used = 1
    await db.commit()
    return {"message": "OTP verified", "valid": True}
""")


# ── NOTIFICATION SETTINGS ──────────────────────────────────────────────────────
w("notification_settings.py", """
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.notification_settings import NotificationSettings
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/notification-settings", tags=["notification-settings"])


class SettingsUpdate(BaseModel):
    telegram_chat_id: Optional[str] = None
    telegram_enabled: Optional[int] = None
    slack_webhook_url: Optional[str] = None
    slack_enabled: Optional[int] = None
    email_enabled: Optional[int] = None
    lead_assigned: Optional[int] = None
    task_due: Optional[int] = None
    payment_overdue: Optional[int] = None
    escalation_raised: Optional[int] = None


@router.get("")
async def get_notification_settings(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    settings = (await db.execute(select(NotificationSettings).where(NotificationSettings.user_id == current_user.id))).scalar_one_or_none()
    if not settings:
        settings = NotificationSettings(user_id=current_user.id)
        db.add(settings)
        await db.commit()
        await db.refresh(settings)
    return {c.name: getattr(settings, c.name) for c in settings.__table__.columns}


@router.put("")
async def update_notification_settings(body: SettingsUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    settings = (await db.execute(select(NotificationSettings).where(NotificationSettings.user_id == current_user.id))).scalar_one_or_none()
    if not settings:
        settings = NotificationSettings(user_id=current_user.id)
        db.add(settings)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(settings, k, v)
    await db.commit()
    await db.refresh(settings)
    return {c.name: getattr(settings, c.name) for c in settings.__table__.columns}


@router.post("/test-telegram")
async def test_telegram(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    settings = (await db.execute(select(NotificationSettings).where(NotificationSettings.user_id == current_user.id))).scalar_one_or_none()
    if not settings or not settings.telegram_chat_id:
        return {"success": False, "message": "No Telegram chat ID configured"}
    from app.services.notification_dispatch import send_telegram_notification
    ok = await send_telegram_notification(settings.telegram_chat_id, f"Hello {current_user.full_name}! Your Tharamac CRM Telegram notifications are working.")
    return {"success": ok}


@router.post("/test-slack")
async def test_slack(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    settings = (await db.execute(select(NotificationSettings).where(NotificationSettings.user_id == current_user.id))).scalar_one_or_none()
    if not settings or not settings.slack_webhook_url:
        return {"success": False, "message": "No Slack webhook URL configured"}
    from app.services.notification_dispatch import send_slack_notification
    ok = await send_slack_notification(settings.slack_webhook_url, f"Hello {current_user.full_name}! Your Tharamac CRM Slack notifications are working.")
    return {"success": ok}
""")


# ── BOOKING PAGE ───────────────────────────────────────────────────────────────
w("booking.py", """
\"\"\"Public booking page — leads can book meeting slots with telecallers.\"\"\"
from datetime import datetime, timezone, date as date_type, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from typing import Optional
from app.core.database import get_db
from app.models.booking import BookingSlot, Booking
from app.models.user import User
from app.api.deps import get_current_user
from python_slugify import slugify

router = APIRouter(prefix="/booking", tags=["booking"])


class SlotCreate(BaseModel):
    title: str
    description: Optional[str] = None
    duration_minutes: int = 30
    available_days: str = "1,2,3,4,5"
    start_time: str = "09:00"
    end_time: str = "17:00"


class BookingCreate(BaseModel):
    guest_name: str
    guest_email: EmailStr
    guest_phone: Optional[str] = None
    booked_date: date_type
    booked_time: str
    notes: Optional[str] = None


@router.post("/slots", status_code=status.HTTP_201_CREATED)
async def create_slot(body: SlotCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    base_slug = slugify(f"{current_user.full_name}-{body.title}")
    slug = base_slug
    i = 1
    while (await db.execute(select(BookingSlot).where(BookingSlot.slug == slug))).scalar_one_or_none():
        slug = f"{base_slug}-{i}"; i += 1
    slot = BookingSlot(**body.model_dump(), user_id=current_user.id, slug=slug)
    db.add(slot)
    await db.commit()
    await db.refresh(slot)
    d = {c.name: getattr(slot, c.name) for c in slot.__table__.columns}
    d["booking_url"] = f"/book/{slot.slug}"
    return d


@router.get("/slots")
async def list_my_slots(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(select(BookingSlot).where(BookingSlot.user_id == current_user.id, BookingSlot.is_active == 1))
    slots = result.scalars().all()
    items = []
    for s in slots:
        d = {c.name: getattr(s, c.name) for c in s.__table__.columns}
        d["booking_url"] = f"/book/{s.slug}"
        booking_count = (await db.execute(select(BookingSlot))).scalar_one_or_none()
        d["total_bookings"] = 0
        items.append(d)
    return {"items": items}


@router.get("/public/{slug}")
async def get_public_slot(slug: str, db: AsyncSession = Depends(get_db)) -> dict:
    slot = (await db.execute(select(BookingSlot).where(BookingSlot.slug == slug, BookingSlot.is_active == 1))).scalar_one_or_none()
    if not slot:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Booking page not found"})
    host = await db.get(User, slot.user_id)
    return {
        "slug": slot.slug, "title": slot.title, "description": slot.description,
        "duration_minutes": slot.duration_minutes, "available_days": slot.available_days,
        "start_time": slot.start_time, "end_time": slot.end_time,
        "host_name": host.full_name if host else "Unknown",
    }


@router.post("/public/{slug}/book", status_code=status.HTTP_201_CREATED)
async def create_booking(slug: str, body: BookingCreate, db: AsyncSession = Depends(get_db)) -> dict:
    slot = (await db.execute(select(BookingSlot).where(BookingSlot.slug == slug, BookingSlot.is_active == 1))).scalar_one_or_none()
    if not slot:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Booking page not found"})
    booking = Booking(**body.model_dump(), slot_id=slot.id)
    db.add(booking)
    await db.commit()
    await db.refresh(booking)
    return {c.name: getattr(booking, c.name) for c in booking.__table__.columns}


@router.get("/my-bookings")
async def my_bookings(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    slots_result = await db.execute(select(BookingSlot).where(BookingSlot.user_id == current_user.id))
    slot_ids = [s.id for s in slots_result.scalars().all()]
    if not slot_ids:
        return {"items": []}
    result = await db.execute(select(Booking).where(Booking.slot_id.in_(slot_ids)).order_by(Booking.booked_date.desc(), Booking.booked_time.desc()))
    bookings = result.scalars().all()
    return {"items": [{c.name: getattr(b, c.name) for c in b.__table__.columns} for b in bookings]}
""")


# ── E-SIGNATURE ────────────────────────────────────────────────────────────────
w("esignature.py", """
import secrets
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from typing import Optional
from app.core.database import get_db
from app.models.esignature import ESignature
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/esignatures", tags=["esignatures"])


class SignatureRequest(BaseModel):
    entity_type: str  # quotation / proposal
    entity_id: str
    signer_name: str
    signer_email: EmailStr


class SignatureSubmit(BaseModel):
    signature_data: str  # base64 PNG or SVG string


@router.post("", status_code=status.HTTP_201_CREATED)
async def request_signature(body: SignatureRequest, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    token = secrets.token_urlsafe(32)
    sig = ESignature(entity_type=body.entity_type, entity_id=body.entity_id, token=token, signer_name=body.signer_name, signer_email=body.signer_email, requested_by=current_user.id)
    db.add(sig)
    await db.commit()
    await db.refresh(sig)
    d = {c.name: getattr(sig, c.name) for c in sig.__table__.columns}
    d["sign_url"] = f"/sign/{token}"
    return d


@router.get("/public/{token}")
async def get_signature_request(token: str, db: AsyncSession = Depends(get_db)) -> dict:
    sig = (await db.execute(select(ESignature).where(ESignature.token == token))).scalar_one_or_none()
    if not sig:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Signature request not found"})
    return {"entity_type": sig.entity_type, "entity_id": sig.entity_id, "signer_name": sig.signer_name, "status": sig.status, "token": token}


@router.post("/public/{token}/sign")
async def submit_signature(token: str, body: SignatureSubmit, request: Request, db: AsyncSession = Depends(get_db)) -> dict:
    sig = (await db.execute(select(ESignature).where(ESignature.token == token))).scalar_one_or_none()
    if not sig:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Signature request not found"})
    if sig.status == "signed":
        raise HTTPException(status_code=400, detail={"code": "ALREADY_SIGNED", "message": "This document has already been signed"})
    sig.signature_data = body.signature_data
    sig.ip_address = request.client.host if request.client else None
    sig.signed_at = datetime.now(timezone.utc)
    sig.status = "signed"
    await db.commit()
    return {"message": "Document signed successfully", "signed_at": sig.signed_at}


@router.get("")
async def list_signatures(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(ESignature)
    if current_user.hierarchy_level == 1:
        q = q.where(ESignature.requested_by == current_user.id)
    result = await db.execute(q.order_by(ESignature.created_at.desc()).limit(100))
    sigs = result.scalars().all()
    items = [{c.name: getattr(s, c.name) for c in s.__table__.columns} for s in sigs]
    for item in items:
        item.pop("signature_data", None)
    return {"items": items}
""")


# ── SURVEYS ────────────────────────────────────────────────────────────────────
w("surveys.py", """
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
""")


# ── DASHBOARD BUILDER ──────────────────────────────────────────────────────────
w("dashboard_builder.py", """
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
""")


# ── COMPARISON REPORTS ─────────────────────────────────────────────────────────
w("comparison_reports.py", """
\"\"\"Compare current period vs previous period metrics.\"\"\"
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from decimal import Decimal
from app.core.database import get_db
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.call_log import CallLog
from app.api.deps import require_level
from app.models.user import User

router = APIRouter(prefix="/comparison", tags=["comparison"])


def _change_pct(current: float, previous: float) -> float:
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    return round((current - previous) / previous * 100, 1)


@router.get("")
async def compare_periods(
    period: str = Query("monthly", pattern="^(weekly|monthly|quarterly)$"),
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    if period == "weekly":
        cur_start = now - timedelta(days=now.weekday())
        cur_start = cur_start.replace(hour=0, minute=0, second=0, microsecond=0)
        prev_start = cur_start - timedelta(weeks=1)
        prev_end = cur_start
    elif period == "quarterly":
        month = now.month
        q_start_month = ((month - 1) // 3) * 3 + 1
        cur_start = now.replace(month=q_start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
        prev_start = cur_start.replace(month=q_start_month - 3 if q_start_month > 3 else 12 - (3 - q_start_month), year=now.year if q_start_month > 3 else now.year - 1)
        prev_end = cur_start
    else:
        cur_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if cur_start.month == 1:
            prev_start = cur_start.replace(year=cur_start.year - 1, month=12)
        else:
            prev_start = cur_start.replace(month=cur_start.month - 1)
        prev_end = cur_start

    async def _leads(start, end):
        return (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.created_at >= start, Lead.created_at < end))).scalar_one()

    async def _revenue(start, end):
        v = (await db.execute(select(func.sum(Deal.amount_received)).where(Deal.is_deleted == 0, Deal.created_at >= start, Deal.created_at < end))).scalar_one()
        return float(v or Decimal("0"))

    async def _calls(start, end):
        return (await db.execute(select(func.count(CallLog.id)).where(CallLog.called_at >= start, CallLog.called_at < end))).scalar_one()

    async def _conversions(start, end):
        return (await db.execute(select(func.count(Lead.id)).where(Lead.is_deleted == 0, Lead.status == "converted", Lead.updated_at >= start, Lead.updated_at < end))).scalar_one()

    cur_leads   = await _leads(cur_start, now)
    prev_leads  = await _leads(prev_start, prev_end)
    cur_rev     = await _revenue(cur_start, now)
    prev_rev    = await _revenue(prev_start, prev_end)
    cur_calls   = await _calls(cur_start, now)
    prev_calls  = await _calls(prev_start, prev_end)
    cur_conv    = await _conversions(cur_start, now)
    prev_conv   = await _conversions(prev_start, prev_end)

    return {
        "period": period,
        "current_label": cur_start.strftime("%b %Y" if period == "monthly" else "W%W %Y"),
        "previous_label": prev_start.strftime("%b %Y" if period == "monthly" else "W%W %Y"),
        "metrics": {
            "leads":       {"current": cur_leads,  "previous": prev_leads,  "change_pct": _change_pct(cur_leads, prev_leads)},
            "revenue":     {"current": cur_rev,    "previous": prev_rev,    "change_pct": _change_pct(cur_rev, prev_rev)},
            "calls":       {"current": cur_calls,  "previous": prev_calls,  "change_pct": _change_pct(cur_calls, prev_calls)},
            "conversions": {"current": cur_conv,   "previous": prev_conv,   "change_pct": _change_pct(cur_conv, prev_conv)},
        },
    }
""")


# ── EMAIL TRACKING ─────────────────────────────────────────────────────────────
w("email_tracking.py", """
\"\"\"Email open tracking via 1x1 pixel image.\"\"\"
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.email_tracking import TrackedEmail
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/email-tracking", tags=["email-tracking"])

PIXEL_PNG = bytes([
    0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a,0x00,0x00,0x00,0x0d,0x49,0x48,0x44,0x52,
    0x00,0x00,0x00,0x01,0x00,0x00,0x00,0x01,0x08,0x02,0x00,0x00,0x00,0x90,0x77,0x53,
    0xde,0x00,0x00,0x00,0x0c,0x49,0x44,0x41,0x54,0x08,0xd7,0x63,0xf8,0xcf,0xc0,0x00,
    0x00,0x00,0x02,0x00,0x01,0xe2,0x21,0xbc,0x33,0x00,0x00,0x00,0x00,0x49,0x45,0x4e,
    0x44,0xae,0x42,0x60,0x82,
])


class TrackEmailCreate(BaseModel):
    lead_id: Optional[str] = None
    to_email: str
    subject: str


@router.post("/track")
async def create_tracked_email(body: TrackEmailCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    pixel_id = str(uuid.uuid4())
    tracked = TrackedEmail(lead_id=body.lead_id, sent_by=current_user.id, to_email=body.to_email, subject=body.subject, tracking_pixel_id=pixel_id)
    db.add(tracked)
    await db.commit()
    return {"tracking_pixel_id": pixel_id, "pixel_url": f"/api/v1/email-tracking/pixel/{pixel_id}"}


@router.get("/pixel/{pixel_id}")
async def track_open(pixel_id: str, request: Request, db: AsyncSession = Depends(get_db)) -> Response:
    tracked = (await db.execute(select(TrackedEmail).where(TrackedEmail.tracking_pixel_id == pixel_id))).scalar_one_or_none()
    if tracked:
        now = datetime.now(timezone.utc)
        tracked.open_count += 1
        if not tracked.first_opened_at:
            tracked.first_opened_at = now
        tracked.last_opened_at = now
        await db.commit()
    return Response(content=PIXEL_PNG, media_type="image/png", headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"})


@router.get("")
async def list_tracked_emails(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    q = select(TrackedEmail)
    if current_user.hierarchy_level == 1:
        q = q.where(TrackedEmail.sent_by == current_user.id)
    result = await db.execute(q.order_by(TrackedEmail.sent_at.desc()).limit(100))
    emails = result.scalars().all()
    return {"items": [{c.name: getattr(e, c.name) for c in e.__table__.columns} for e in emails]}


@router.get("/stats")
async def email_tracking_stats(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    from sqlalchemy import func
    q = select(func.count(TrackedEmail.id), func.sum(TrackedEmail.open_count))
    if current_user.hierarchy_level == 1:
        q = q.where(TrackedEmail.sent_by == current_user.id)
    total, total_opens = (await db.execute(q)).one()
    opened = (await db.execute(
        select(func.count(TrackedEmail.id)).where(TrackedEmail.open_count > 0, *([] if current_user.hierarchy_level > 1 else [TrackedEmail.sent_by == current_user.id]))
    )).scalar_one()
    return {"total_sent": total or 0, "total_opens": total_opens or 0, "unique_opens": opened, "open_rate": round(opened / (total or 1) * 100, 1)}
""")


# ── GOOGLE CALENDAR SYNC ──────────────────────────────────────────────────────
w("google_calendar.py", """
\"\"\"Google Calendar sync — generates .ics files for follow-ups and meetings.\"\"\"
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.lead import Lead
from app.models.task import Task
from app.models.video_call import VideoCallSchedule
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/calendar-sync", tags=["calendar-sync"])


def _ics_header() -> str:
    return "BEGIN:VCALENDAR\\r\\nVERSION:2.0\\r\\nPRODID:-//Tharamac CRM//EN\\r\\nCALSCALE:GREGORIAN\\r\\nMETHOD:PUBLISH\\r\\n"


def _ics_event(uid: str, summary: str, description: str, dtstart: datetime, duration_minutes: int = 30) -> str:
    fmt = "%Y%m%dT%H%M%SZ"
    dtend = dtstart + timedelta(minutes=duration_minutes)
    return (
        f"BEGIN:VEVENT\\r\\n"
        f"UID:{uid}@tharamac.crm\\r\\n"
        f"SUMMARY:{summary}\\r\\n"
        f"DESCRIPTION:{description}\\r\\n"
        f"DTSTART:{dtstart.strftime(fmt)}\\r\\n"
        f"DTEND:{dtend.strftime(fmt)}\\r\\n"
        f"END:VEVENT\\r\\n"
    )


@router.get("/export.ics")
async def export_calendar_ics(
    include_followups: bool = Query(True),
    include_tasks: bool = Query(True),
    include_meetings: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    ics = _ics_header()
    now = datetime.now(timezone.utc)

    if include_followups:
        result = await db.execute(select(Lead).where(Lead.is_deleted == 0, Lead.assigned_to == current_user.id, Lead.next_follow_up >= now))
        for lead in result.scalars().all():
            fu = lead.next_follow_up
            if fu.tzinfo is None:
                fu = fu.replace(tzinfo=timezone.utc)
            ics += _ics_event(f"followup-{lead.id}", f"Follow-up: {lead.contact_name}", f"Company: {lead.company_name or 'N/A'}\\nStatus: {lead.status}", fu)

    if include_tasks:
        result = await db.execute(select(Task).where(Task.is_deleted == 0, Task.assigned_to == current_user.id, Task.due_date >= now, Task.status != "completed"))
        for task in result.scalars().all():
            due = task.due_date
            if due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            ics += _ics_event(f"task-{task.id}", f"Task: {task.title}", f"Priority: {task.priority}\\nCategory: {task.category}", due)

    if include_meetings:
        result = await db.execute(select(VideoCallSchedule).where(VideoCallSchedule.host_id == current_user.id, VideoCallSchedule.status == "scheduled", VideoCallSchedule.scheduled_at >= now))
        for meeting in result.scalars().all():
            sa = meeting.scheduled_at
            if sa.tzinfo is None:
                sa = sa.replace(tzinfo=timezone.utc)
            link_desc = f"Join: {meeting.meeting_link}" if meeting.meeting_link else ""
            ics += _ics_event(f"meeting-{meeting.id}", meeting.title, f"Platform: {meeting.platform}\\n{link_desc}", sa, meeting.duration_minutes)

    ics += "END:VCALENDAR\\r\\n"
    return Response(content=ics, media_type="text/calendar", headers={"Content-Disposition": "attachment; filename=tharamac_crm.ics"})


@router.get("/gcal-link")
async def get_google_calendar_link(
    title: str = Query(...),
    start: str = Query(...),
    duration_minutes: int = Query(30),
    description: str = Query(""),
    current_user: User = Depends(get_current_user),
) -> dict:
    from urllib.parse import urlencode, quote
    from datetime import datetime
    try:
        start_dt = datetime.fromisoformat(start)
        end_dt = start_dt + timedelta(minutes=duration_minutes)
        fmt = "%Y%m%dT%H%M%SZ"
        params = {"action": "TEMPLATE", "text": title, "dates": f"{start_dt.strftime(fmt)}/{end_dt.strftime(fmt)}", "details": description}
        url = "https://calendar.google.com/calendar/render?" + urlencode(params)
        return {"url": url}
    except Exception:
        return {"url": "", "error": "Invalid date format"}
""")


# ── TEAM AVAILABILITY ──────────────────────────────────────────────────────────
w("team_availability.py", """
\"\"\"Team availability — who is present, on leave, or WFH today.\"\"\"
from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.user import User
from app.models.attendance import Attendance
from app.models.leave import LeaveRequest
from app.api.deps import require_level

router = APIRouter(prefix="/team-availability", tags=["team-availability"])


@router.get("")
async def get_team_availability(current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db)) -> dict:
    today = date.today()
    users_result = await db.execute(select(User).where(User.is_deleted == 0, User.status == "active"))
    users = users_result.scalars().all()

    availability = []
    for u in users:
        on_leave = (await db.execute(
            select(LeaveRequest).where(LeaveRequest.user_id == u.id, LeaveRequest.status == "approved", LeaveRequest.from_date <= today, LeaveRequest.to_date >= today)
        )).scalar_one_or_none()

        att = (await db.execute(select(Attendance).where(Attendance.user_id == u.id, Attendance.date == today))).scalar_one_or_none()

        if on_leave:
            status = f"on_leave ({on_leave.leave_type})"
        elif att:
            status = att.status
        else:
            status = "unknown"

        availability.append({
            "user_id": u.id, "name": u.full_name, "department": u.department,
            "role": None, "status": status,
            "checked_in": att.check_in is not None if att else False,
            "checked_out": att.check_out is not None if att else False,
            "hours_worked": att.hours_worked if att else None,
        })

    summary = {s: sum(1 for a in availability if s in a["status"]) for s in ["present", "on_leave", "unknown", "work_from_home"]}
    return {"date": str(today), "team": availability, "summary": summary}
""")


print("\nAll v4 backend API routes written!")
