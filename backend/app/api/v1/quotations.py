from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional
from datetime import date
from app.core.database import get_db
from app.models.quotation import Quotation
from app.models.user import User
from app.api.deps import get_current_user, require_level
from app.services.pdf_service import generate_quotation_pdf
from app.services.notification_service import write_activity
from app.core.config import settings

router = APIRouter(prefix="/quotations", tags=["quotations"])


class QuotationItem(BaseModel):
    description: str
    qty: int = 1
    unit_price: float


class QuotationCreate(BaseModel):
    title: str
    client_name: str
    client_email: Optional[str] = None
    client_phone: Optional[str] = None
    client_address: Optional[str] = None
    lead_id: Optional[str] = None
    deal_id: Optional[str] = None
    items: list[QuotationItem] = []
    tax_percent: float = 0
    discount: float = 0
    currency: str = "INR"
    valid_until: Optional[date] = None
    notes: Optional[str] = None
    terms: Optional[str] = None


class QuotationUpdate(BaseModel):
    title: Optional[str] = None
    client_name: Optional[str] = None
    client_email: Optional[str] = None
    items: Optional[list[QuotationItem]] = None
    tax_percent: Optional[float] = None
    discount: Optional[float] = None
    valid_until: Optional[date] = None
    notes: Optional[str] = None
    terms: Optional[str] = None
    status: Optional[str] = None


def _compute_totals(items: list[QuotationItem], tax_percent: float, discount: float) -> tuple[Decimal, Decimal, Decimal]:
    subtotal = Decimal(str(sum(i.qty * i.unit_price for i in items)))
    tax_amount = (subtotal * Decimal(str(tax_percent)) / 100).quantize(Decimal("0.01"))
    total = (subtotal + tax_amount - Decimal(str(discount))).quantize(Decimal("0.01"))
    return subtotal, tax_amount, total


async def _next_quote_number(db: AsyncSession) -> str:
    count = (await db.execute(select(func.count(Quotation.id)))).scalar_one()
    return f"QUO-{(count + 1):04d}"


@router.get("")
async def list_quotations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    q = select(Quotation).where(Quotation.is_deleted == 0)
    if current_user.hierarchy_level == 1:
        q = q.where(Quotation.created_by == current_user.id)
    result = await db.execute(q.order_by(Quotation.created_at.desc()).limit(100))
    quotes = result.scalars().all()
    items = [{c.name: getattr(q, c.name) for c in q.__table__.columns} for q in quotes]
    return {"items": items, "total_count": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_quotation(
    body: QuotationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    subtotal, tax_amount, total = _compute_totals(body.items, body.tax_percent, body.discount)
    quote = Quotation(
        quote_number=await _next_quote_number(db),
        title=body.title,
        client_name=body.client_name,
        client_email=body.client_email,
        client_phone=body.client_phone,
        client_address=body.client_address,
        lead_id=body.lead_id,
        deal_id=body.deal_id,
        items=[i.model_dump() for i in body.items],
        tax_percent=Decimal(str(body.tax_percent)),
        tax_amount=tax_amount,
        discount=Decimal(str(body.discount)),
        subtotal=subtotal,
        total=total,
        currency=body.currency,
        valid_until=body.valid_until,
        notes=body.notes,
        terms=body.terms,
        created_by=current_user.id,
    )
    db.add(quote)
    await db.flush()
    await write_activity(db, current_user.id, "quotation.create", "quotation", quote.id, {"quote_number": quote.quote_number})
    await db.commit()
    await db.refresh(quote)
    return {c.name: getattr(quote, c.name) for c in quote.__table__.columns}


@router.get("/{quote_id}")
async def get_quotation(
    quote_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    quote = await db.get(Quotation, quote_id)
    if not quote or quote.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Quotation not found"})
    return {c.name: getattr(quote, c.name) for c in quote.__table__.columns}


@router.put("/{quote_id}")
async def update_quotation(
    quote_id: str,
    body: QuotationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    quote = await db.get(Quotation, quote_id)
    if not quote or quote.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Quotation not found"})

    data = body.model_dump(exclude_unset=True)
    if "items" in data:
        items = [QuotationItem(**i) for i in data["items"]]
        tax = float(data.get("tax_percent", float(quote.tax_percent)))
        disc = float(data.get("discount", float(quote.discount)))
        sub, tax_amt, total = _compute_totals(items, tax, disc)
        data["items"] = [i.model_dump() for i in items]
        data["subtotal"] = sub
        data["tax_amount"] = tax_amt
        data["total"] = total

    for k, v in data.items():
        setattr(quote, k, v)
    await db.commit()
    await db.refresh(quote)
    return {c.name: getattr(quote, c.name) for c in quote.__table__.columns}


@router.delete("/{quote_id}")
async def delete_quotation(
    quote_id: str,
    current_user: User = Depends(require_level(2)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    quote = await db.get(Quotation, quote_id)
    if not quote or quote.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Quotation not found"})
    quote.is_deleted = 1
    await db.commit()
    return {"message": "Deleted"}


@router.get("/{quote_id}/pdf")
async def download_quotation_pdf(
    quote_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    quote = await db.get(Quotation, quote_id)
    if not quote or quote.is_deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Quotation not found"})
    data = {c.name: getattr(quote, c.name) for c in quote.__table__.columns}
    data["created_at"] = str(quote.created_at)
    pdf_bytes = generate_quotation_pdf(data, company=settings.COMPANY_NAME)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{quote.quote_number}.pdf"'},
    )
