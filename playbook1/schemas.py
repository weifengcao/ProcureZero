from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class PartCreate(BaseModel):
    sku: str
    name: str
    description: Optional[str] = None
    specs: dict = Field(default_factory=dict)
    customer_id: str


class PartRead(BaseModel):
    id: int
    sku: str
    name: str
    description: Optional[str]
    specs: dict
    customer_id: str

    class Config:
        orm_mode = True


class PurchaseOrderCreate(BaseModel):
    part_id: int
    requester_id: str
    manager_id: Optional[str] = None
    amount_cents: int


class PurchaseOrderRead(BaseModel):
    id: int
    part_id: int
    requester_id: str
    manager_id: Optional[str]
    amount_cents: int
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class PurchaseOrderApprove(BaseModel):
    manager_id: str
