from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from sqlmodel import Session, select

from ...domain.database import init_db, session_scope
from ...domain.models import (
    Part,
    PartSpecificationValue,
    PurchaseOrder,
    PurchaseOrderStatus,
    SpecificationType,
)
from ...workflow_engine.engine import WorkflowEngine
from .schemas import (
    PartCreate,
    PartRead,
    PartSpecificationCreate,
    PurchaseOrderCreate,
    PurchaseOrderRead,
    SpecificationTypeCreate,
    SpecificationTypeRead,
    WorkflowExecutionRead,
)

app = FastAPI(title="ProcureZero Playbook 2 - Procurement Service")
engine = WorkflowEngine()


def get_session() -> Session:
    with session_scope() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


@app.on_event("startup")
async def on_startup() -> None:
    init_db()


@app.post("/specification-types", response_model=SpecificationTypeRead, status_code=status.HTTP_201_CREATED)
def create_spec_type(payload: SpecificationTypeCreate, session: SessionDep) -> SpecificationType:
    statement = select(SpecificationType).where(SpecificationType.name == payload.name)
    existing = session.exec(statement).one_or_none()
    if existing:
        return existing
    spec_type = SpecificationType(**payload.dict())
    session.add(spec_type)
    session.commit()
    session.refresh(spec_type)
    return spec_type


@app.post("/parts", response_model=PartRead, status_code=status.HTTP_201_CREATED)
def create_part(payload: PartCreate, session: SessionDep) -> Part:
    statement = select(Part).where(Part.sku == payload.sku)
    if session.exec(statement).one_or_none():
        raise HTTPException(status_code=400, detail="SKU already exists")
    part = Part(**payload.dict())
    session.add(part)
    session.commit()
    session.refresh(part)
    return part


@app.post("/parts/{part_id}/specs", status_code=status.HTTP_201_CREATED)
def attach_specification(part_id: int, spec: PartSpecificationCreate, session: SessionDep) -> None:
    part = session.get(Part, part_id)
    if not part:
        raise HTTPException(status_code=404, detail="Part not found")
    spec_type = session.get(SpecificationType, spec.spec_type_id)
    if not spec_type:
        raise HTTPException(status_code=404, detail="Specification type not found")
    existing = session.exec(
        select(PartSpecificationValue).where(
            PartSpecificationValue.part_id == part_id,
            PartSpecificationValue.spec_type_id == spec.spec_type_id,
        )
    ).one_or_none()
    if existing:
        existing.value = spec.value
        session.add(existing)
    else:
        part_spec = PartSpecificationValue(part_id=part_id, spec_type_id=spec.spec_type_id, value=spec.value)
        session.add(part_spec)


@app.post("/purchase-orders", response_model=PurchaseOrderRead, status_code=status.HTTP_201_CREATED)
def create_purchase_order(payload: PurchaseOrderCreate, session: SessionDep) -> PurchaseOrder:
    part = session.get(Part, payload.part_id)
    if not part:
        raise HTTPException(status_code=404, detail="Part not found")
    purchase_order = PurchaseOrder(**payload.dict())
    session.add(purchase_order)
    session.commit()
    session.refresh(purchase_order)
    return purchase_order


@app.post("/purchase-orders/{po_id}/approve", response_model=WorkflowExecutionRead)
def approve_purchase_order(po_id: int, session: SessionDep) -> WorkflowExecutionRead:
    purchase_order = session.get(PurchaseOrder, po_id)
    if not purchase_order:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    if purchase_order.status != PurchaseOrderStatus.pending:
        raise HTTPException(status_code=400, detail="Purchase order already processed")

    purchase_order.updated_at = datetime.utcnow()
    session.add(purchase_order)

    execution = engine.start_purchase_order(po_id)
    return WorkflowExecutionRead.from_orm(execution)


@app.get("/purchase-orders/{po_id}", response_model=PurchaseOrderRead)
def get_purchase_order(po_id: int, session: SessionDep) -> PurchaseOrder:
    purchase_order = session.get(PurchaseOrder, po_id)
    if not purchase_order:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    return purchase_order
