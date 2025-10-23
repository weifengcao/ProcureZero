from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import JSON, Column, Field, SQLModel


class Part(SQLModel, table=True):
    __tablename__ = "parts"

    id: Optional[int] = Field(default=None, primary_key=True)
    sku: str = Field(index=True)
    name: str
    description: Optional[str] = None
    specs: dict = Field(sa_column=Column(JSON), default_factory=dict)
    customer_id: str = Field(index=True)


class PurchaseOrder(SQLModel, table=True):
    __tablename__ = "purchase_orders"

    id: Optional[int] = Field(default=None, primary_key=True)
    part_id: int = Field(foreign_key="parts.id")
    requester_id: str
    manager_id: Optional[str] = Field(default=None, index=True)
    amount_cents: int
    status: str = Field(default="PENDING", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class OutboxEvent(SQLModel, table=True):
    __tablename__ = "po_outbox"

    id: Optional[int] = Field(default=None, primary_key=True)
    po_id: int
    event_type: str
    payload: dict = Field(sa_column=Column(JSON))
    processed: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
