"""CSV / Excel lead import with duplicate detection and scoring."""
import csv, io
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from app.core.database import get_db
from app.models.lead import Lead
from app.models.user import User
from app.api.deps import get_current_user
from app.services.notification_service import write_activity

router = APIRouter(prefix="/imports", tags=["imports"])

ALLOWED_SOURCES = {"cold_call", "website", "referral", "social_media", "campaign", "walk_in", "other"}
ALLOWED_STATUSES = {"new", "contacted", "interested", "not_interested", "converted", "lost"}


def _normalise_row(row: dict) -> dict:
    source = row.get("source", "other").lower().strip()
    if source not in ALLOWED_SOURCES:
        source = "other"
    status = row.get("status", "new").lower().strip()
    if status not in ALLOWED_STATUSES:
        status = "new"
    return {
        "contact_name": row.get("contact_name", "").strip() or row.get("name", "Unknown").strip(),
        "company_name": row.get("company_name", "").strip() or None,
        "email": row.get("email", "").strip() or None,
        "phone": row.get("phone", "").strip() or None,
        "source": source,
        "status": status,
        "priority": row.get("priority", "medium").lower().strip(),
        "notes": row.get("notes", "").strip() or None,
    }


async def _is_duplicate(db: AsyncSession, email: str | None, phone: str | None) -> bool:
    if not email and not phone:
        return False
    conditions = []
    if email:
        conditions.append(Lead.email == email)
    if phone:
        conditions.append(Lead.phone == phone)
    result = await db.execute(select(Lead.id).where(or_(*conditions), Lead.is_deleted == 0).limit(1))
    return result.scalar_one_or_none() is not None


@router.post("/leads/csv")
async def import_leads_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail={"code": "INVALID_FILE", "message": "Only .csv files are accepted"})

    content = await file.read()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))
    imported, skipped_duplicates, skipped_invalid = 0, 0, 0

    for row in reader:
        if not row.get("contact_name") and not row.get("name"):
            skipped_invalid += 1
            continue

        data = _normalise_row(row)

        if await _is_duplicate(db, data.get("email"), data.get("phone")):
            skipped_duplicates += 1
            continue

        lead = Lead(**data, assigned_to=current_user.id, created_by=current_user.id)
        db.add(lead)
        imported += 1

    if imported:
        await write_activity(db, current_user.id, "lead.bulk_import", "lead", "bulk", {"count": imported})
    await db.commit()

    return {"imported": imported, "skipped_duplicates": skipped_duplicates, "skipped_invalid": skipped_invalid, "total_rows": imported + skipped_duplicates + skipped_invalid}


@router.post("/leads/excel")
async def import_leads_excel(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if not file.filename or not (file.filename.endswith(".xlsx") or file.filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail={"code": "INVALID_FILE", "message": "Only .xlsx files are accepted"})

    from openpyxl import load_workbook
    content = await file.read()
    wb = load_workbook(io.BytesIO(content), read_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return {"imported": 0, "skipped_duplicates": 0, "skipped_invalid": 0, "total_rows": 0}

    headers = [str(h).lower().strip().replace(" ", "_") if h else "" for h in rows[0]]
    imported, skipped_duplicates, skipped_invalid = 0, 0, 0

    for row_vals in rows[1:]:
        row = dict(zip(headers, [str(v).strip() if v is not None else "" for v in row_vals]))
        if not row.get("contact_name") and not row.get("name"):
            skipped_invalid += 1
            continue

        data = _normalise_row(row)

        if await _is_duplicate(db, data.get("email"), data.get("phone")):
            skipped_duplicates += 1
            continue

        lead = Lead(**data, assigned_to=current_user.id, created_by=current_user.id)
        db.add(lead)
        imported += 1

    if imported:
        await write_activity(db, current_user.id, "lead.bulk_import", "lead", "bulk", {"count": imported})
    await db.commit()

    return {"imported": imported, "skipped_duplicates": skipped_duplicates, "skipped_invalid": skipped_invalid, "total_rows": imported + skipped_duplicates + skipped_invalid}


@router.get("/leads/template")
async def download_csv_template(current_user: User = Depends(get_current_user)) -> dict:
    """Returns the expected CSV column names."""
    return {
        "columns": ["contact_name", "company_name", "email", "phone", "source", "status", "priority", "notes"],
        "sources": list(ALLOWED_SOURCES),
        "statuses": list(ALLOWED_STATUSES),
    }
