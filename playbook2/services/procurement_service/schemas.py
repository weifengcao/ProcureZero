from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from ...domain.models import SpecificationDataType


class SpecificationTypeCreate(BaseModel):
    name: str
    data_type: SpecificationDataType
    unit: Optional[str] = None


class SpecificationTypeRead(BaseModel):
    id: int
    name: str
    data_type: SpecificationDataType
    unit: Optional[str]

    class Config:
        orm_mode = True


class PartCreate(BaseModel):
    sku: str
    name: str
    description: Optional[str] = None
    customer_id: str


class PartRead(BaseModel):
    id: int
    sku: str
    name: str
    description: Optional[str]
    customer_id: str

    class Config:
        orm_mode = True


class PartSpecificationCreate(BaseModel):
    spec_type_id: int
    value: str = Field(description="Serialized representation consistent with data_type")


class PurchaseOrderCreate(BaseModel):
    part_id: int
    requester_id: str
    manager_id: str
    amount_cents: int


class PurchaseOrderRead(BaseModel):
    id: int
    part_id: int
    requester_id: str
    manager_id: str
    amount_cents: int
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class WorkflowExecutionRead(BaseModel):
    id: int
    name: str
    business_key: str
    state: str
    started_at: datetime
    finished_at: Optional[datetime]

    class Config:
        orm_mode = True
