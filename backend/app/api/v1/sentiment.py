"""Rule-based sentiment analysis on call notes and messages."""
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
