from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel


class SpecificationDataType(str, Enum):
    string = "STRING"
    integer = "INTEGER"
    float = "FLOAT"


class SpecificationType(SQLModel, table=True):
    __tablename__ = "specification_types"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    data_type: SpecificationDataType
    unit: Optional[str] = None


class Part(SQLModel, table=True):
    __tablename__ = "parts"

    id: Optional[int] = Field(default=None, primary_key=True)
    sku: str = Field(index=True, unique=True)
    name: str
    description: Optional[str] = None
    customer_id: str = Field(index=True)
    specs: list["PartSpecificationValue"] = Relationship(back_populates="part")


class PartSpecificationValue(SQLModel, table=True):
    __tablename__ = "part_specification_values"

    id: Optional[int] = Field(default=None, primary_key=True)
    part_id: int = Field(foreign_key="parts.id")
    spec_type_id: int = Field(foreign_key="specification_types.id")
    value: str

    part: Part = Relationship(back_populates="specs")
    spec_type: SpecificationType = Relationship()


class PurchaseOrderStatus(str, Enum):
    pending = "PENDING_APPROVAL"
    approved = "APPROVED"
    rejected = "REJECTED"
    failed = "FAILED"


class PurchaseOrder(SQLModel, table=True):
    __tablename__ = "purchase_orders"

    id: Optional[int] = Field(default=None, primary_key=True)
    workflow_id: Optional[int] = Field(default=None, foreign_key="workflow_executions.id")
    part_id: int = Field(foreign_key="parts.id")
    requester_id: str
    manager_id: str
    amount_cents: int
    status: PurchaseOrderStatus = Field(default=PurchaseOrderStatus.pending)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class WorkflowState(str, Enum):
    running = "RUNNING"
    completed = "COMPLETED"
    failed = "FAILED"


class WorkflowExecution(SQLModel, table=True):
    __tablename__ = "workflow_executions"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    business_key: str = Field(index=True)
    state: WorkflowState = Field(default=WorkflowState.running)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    finished_at: Optional[datetime] = None


class WorkflowStepStatus(str, Enum):
    pending = "PENDING"
    running = "RUNNING"
    completed = "COMPLETED"
    failed = "FAILED"


class WorkflowStep(SQLModel, table=True):
    __tablename__ = "workflow_steps"

    id: Optional[int] = Field(default=None, primary_key=True)
    workflow_id: int = Field(foreign_key="workflow_executions.id")
    name: str
    status: WorkflowStepStatus = Field(default=WorkflowStepStatus.pending)
    attempt: int = Field(default=0)
    last_error: Optional[str] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    entity: str
    entity_id: str
    action: str
    actor: str
    payload: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
