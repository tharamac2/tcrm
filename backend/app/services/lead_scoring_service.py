"""
Lead scoring: 0–100 based on source, status, call activity, follow-up recency.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.lead import Lead
from app.models.call_log import CallLog


SOURCE_SCORES = {
    "referral": 25, "website": 20, "campaign": 18, "social_media": 15,
    "walk_in": 15, "cold_call": 10, "other": 5,
}

STATUS_SCORES = {
    "converted": 50, "interested": 35, "contacted": 20,
    "new": 10, "not_interested": 2, "lost": 0,
}


async def calculate_lead_score(db: AsyncSession, lead: Lead) -> int:
    score = 0
    score += SOURCE_SCORES.get(lead.source, 5)
    score += STATUS_SCORES.get(lead.status, 0)

    call_count = (await db.execute(
        select(func.count(CallLog.id)).where(CallLog.lead_id == lead.id)
    )).scalar_one()
    score += min(call_count * 3, 15)

    if lead.email:
        score += 5
    if lead.phone:
        score += 3
    if lead.company_name:
        score += 2

    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone.utc)
    if lead.next_follow_up:
        fu = lead.next_follow_up
        if hasattr(fu, 'replace'):
            fu = fu.replace(tzinfo=timezone.utc) if fu.tzinfo is None else fu
        if fu > now:
            score += 5

    if lead.last_contacted:
        lc = lead.last_contacted
        if hasattr(lc, 'replace'):
            lc = lc.replace(tzinfo=timezone.utc) if lc.tzinfo is None else lc
        days_since = (now - lc).days
        if days_since <= 3:
            score += 10
        elif days_since <= 7:
            score += 5

    return min(score, 100)
