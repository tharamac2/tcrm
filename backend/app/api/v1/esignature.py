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
