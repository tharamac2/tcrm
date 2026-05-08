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
