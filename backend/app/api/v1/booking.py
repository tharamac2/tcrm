"""Public booking page — leads can book meeting slots with telecallers."""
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
from slugify import slugify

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
