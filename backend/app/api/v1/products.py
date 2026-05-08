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
