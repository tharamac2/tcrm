from datetime import date, datetime
from typing import Optional
from decimal import Decimal
from pydantic import BaseModel


class DealBase(BaseModel):
    title: str
    lead_id: Optional[str] = None
    stage: str = "enquiry"
    value: Decimal = Decimal("0")
    currency: str = "INR"
    invoice_number: Optional[str] = None
    payment_status: str = "pending"
    payment_due_date: Optional[date] = None
    amount_received: Decimal = Decimal("0")
    expected_close: Optional[date] = None
    owner_id: Optional[str] = None
    probability: Optional[int] = None
    description: Optional[str] = None


class DealCreate(DealBase):
    pass


class DealUpdate(BaseModel):
    title: Optional[str] = None
    lead_id: Optional[str] = None
    stage: Optional[str] = None
    value: Optional[Decimal] = None
    currency: Optional[str] = None
    invoice_number: Optional[str] = None
    payment_status: Optional[str] = None
    payment_due_date: Optional[date] = None
    amount_received: Optional[Decimal] = None
    expected_close: Optional[date] = None
    owner_id: Optional[str] = None
    probability: Optional[int] = None
    description: Optional[str] = None


class DealStageUpdate(BaseModel):
    stage: str


class DealPaymentUpdate(BaseModel):
    payment_status: str
    amount_received: Optional[Decimal] = None
    invoice_number: Optional[str] = None
    payment_due_date: Optional[date] = None


class DealOut(DealBase):
    id: str
    is_deleted: int
    created_at: datetime
    updated_at: datetime
    owner_name: Optional[str] = None

    model_config = {"from_attributes": True}


class DealListResponse(BaseModel):
    items: list[DealOut]
    total_count: int
    has_next: bool


class PipelineSummary(BaseModel):
    stage: str
    count: int
    total_value: Decimal


class RevenueMetrics(BaseModel):
    total_pipeline: Decimal
    revenue_received: Decimal
    outstanding: Decimal
    overdue_count: int
