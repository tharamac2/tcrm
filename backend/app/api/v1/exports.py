"""Unified export endpoints — PDF and Excel for all major reports."""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.models.lead import Lead
from app.models.deal import Deal
from app.models.call_log import CallLog
from app.models.user import User
from app.api.deps import require_level
from app.services.pdf_service import generate_report_pdf
from app.services.excel_service import generate_excel
from app.core.config import settings

router = APIRouter(prefix="/exports", tags=["exports"])


async def _get_leads_data(db: AsyncSession, start: str | None, end: str | None) -> tuple[list, list]:
    q = select(Lead).where(Lead.is_deleted == 0)
    if start:
        q = q.where(Lead.created_at >= start)
    if end:
        q = q.where(Lead.created_at <= end)
    result = await db.execute(q.order_by(Lead.created_at.desc()).limit(1000))
    leads = result.scalars().all()
    headers = ["Contact Name", "Company", "Email", "Phone", "Source", "Status", "Priority", "Assigned To", "Created At"]
    rows = []
    for lead in leads:
        user = await db.get(User, lead.assigned_to) if lead.assigned_to else None
        rows.append([
            lead.contact_name, lead.company_name or "", lead.email or "", lead.phone or "",
            lead.source, lead.status, lead.priority,
            user.full_name if user else "", str(lead.created_at)[:10],
        ])
    return headers, rows


async def _get_deals_data(db: AsyncSession) -> tuple[list, list]:
    result = await db.execute(select(Deal).where(Deal.is_deleted == 0).order_by(Deal.created_at.desc()).limit(1000))
    deals = result.scalars().all()
    headers = ["Title", "Stage", "Value (INR)", "Amount Received", "Payment Status", "Invoice No", "Due Date", "Owner"]
    rows = []
    for deal in deals:
        user = await db.get(User, deal.owner_id) if deal.owner_id else None
        rows.append([
            deal.title, deal.stage, float(deal.value), float(deal.amount_received),
            deal.payment_status, deal.invoice_number or "", str(deal.payment_due_date or ""), user.full_name if user else "",
        ])
    return headers, rows


async def _get_calls_data(db: AsyncSession, start: str | None, end: str | None) -> tuple[list, list]:
    q = select(CallLog)
    if start:
        q = q.where(CallLog.called_at >= start)
    if end:
        q = q.where(CallLog.called_at <= end)
    result = await db.execute(q.order_by(CallLog.called_at.desc()).limit(1000))
    logs = result.scalars().all()
    headers = ["Lead", "Telecaller", "Called At", "Duration (min)", "Direction", "Outcome", "Notes"]
    rows = []
    for log in logs:
        lead = await db.get(Lead, log.lead_id)
        user = await db.get(User, log.telecaller_id)
        rows.append([
            lead.contact_name if lead else log.lead_id,
            user.full_name if user else log.telecaller_id,
            str(log.called_at)[:16], log.duration_minutes, log.direction, log.outcome, log.notes or "",
        ])
    return headers, rows


# ---- PDF exports ----
@router.get("/leads/pdf")
async def export_leads_pdf(
    start_date: str = Query(None), end_date: str = Query(None),
    current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db),
) -> Response:
    headers, rows = await _get_leads_data(db, start_date, end_date)
    pdf = generate_report_pdf("Leads Report", headers, rows, settings.COMPANY_NAME)
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=leads_report.pdf"})


@router.get("/deals/pdf")
async def export_deals_pdf(
    current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db),
) -> Response:
    headers, rows = await _get_deals_data(db)
    pdf = generate_report_pdf("Deals Report", headers, rows, settings.COMPANY_NAME)
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=deals_report.pdf"})


@router.get("/calls/pdf")
async def export_calls_pdf(
    start_date: str = Query(None), end_date: str = Query(None),
    current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db),
) -> Response:
    headers, rows = await _get_calls_data(db, start_date, end_date)
    pdf = generate_report_pdf("Call Logs Report", headers, rows, settings.COMPANY_NAME)
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=calls_report.pdf"})


# ---- Excel exports ----
@router.get("/leads/excel")
async def export_leads_excel(
    start_date: str = Query(None), end_date: str = Query(None),
    current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db),
) -> Response:
    headers, rows = await _get_leads_data(db, start_date, end_date)
    xlsx = generate_excel("Leads Report", headers, rows)
    return Response(xlsx, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=leads_report.xlsx"})


@router.get("/deals/excel")
async def export_deals_excel(
    current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db),
) -> Response:
    headers, rows = await _get_deals_data(db)
    xlsx = generate_excel("Deals Report", headers, rows)
    return Response(xlsx, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=deals_report.xlsx"})


@router.get("/calls/excel")
async def export_calls_excel(
    start_date: str = Query(None), end_date: str = Query(None),
    current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db),
) -> Response:
    headers, rows = await _get_calls_data(db, start_date, end_date)
    xlsx = generate_excel("Call Logs Report", headers, rows)
    return Response(xlsx, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=calls_report.xlsx"})


# ---- Deal invoice PDF ----
@router.get("/deals/{deal_id}/invoice")
async def download_deal_invoice(
    deal_id: str,
    current_user: User = Depends(require_level(2)), db: AsyncSession = Depends(get_db),
) -> Response:
    deal = await db.get(Deal, deal_id)
    if not deal or deal.is_deleted:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Deal not found"})
    data = {c.name: getattr(deal, c.name) for c in deal.__table__.columns}
    data["created_at"] = str(deal.created_at)
    from app.services.pdf_service import generate_invoice_pdf
    pdf = generate_invoice_pdf(data, settings.COMPANY_NAME)
    filename = f"invoice-{deal.invoice_number or deal_id[:8]}.pdf"
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}"})
