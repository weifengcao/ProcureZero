from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Annotated, Callable, Dict

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from sqlmodel import Session, select

from .database import init_db, session_scope
from .models import OutboxEvent, Part, PurchaseOrder
from .schemas import (
    PartCreate,
    PartRead,
    PurchaseOrderApprove,
    PurchaseOrderCreate,
    PurchaseOrderRead,
)

app = FastAPI(title="ProcureZero Playbook 1")


async def process_event(event: OutboxEvent, session: Session) -> None:
    handlers: Dict[str, Callable[[dict], None]] = {
        "notify_vendor": notify_vendor,
        "reserve_inventory": reserve_inventory,
        "notify_requester": notify_requester,
    }
    handler = handlers.get(event.event_type)
    if not handler:
        return
    handler(event.payload)
    event.processed = True
    event.updated_at = datetime.utcnow()
    session.add(event)


def notify_vendor(payload: dict) -> None:
    # Simulate a vendor email service call
    print(f"[VendorEmailWorker] Sending vendor email: {payload}")


def reserve_inventory(payload: dict) -> None:
    print(f"[InventoryWorker] Reserving inventory: {payload}")


def notify_requester(payload: dict) -> None:
    print(f"[NotifyWorker] Notifying requester: {payload}")


async def dispatch_outbox_events() -> None:
    while True:
        await asyncio.sleep(0.5)
        with session_scope() as session:
            statement = select(OutboxEvent).where(OutboxEvent.processed == False)  # noqa: E712
            events = session.exec(statement).all()
            for event in events:
                await process_event(event, session)


@app.on_event("startup")
async def on_startup() -> None:
    init_db()
    asyncio.create_task(dispatch_outbox_events())


def get_session() -> Session:
    with session_scope() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


@app.post("/parts", response_model=PartRead, status_code=201)
def create_part(part: PartCreate, session: SessionDep) -> Part:
    db_part = Part(**part.dict())
    session.add(db_part)
    session.commit()
    session.refresh(db_part)
    return db_part


@app.get("/parts", response_model=list[PartRead])
def list_parts(customer_id: str, session: SessionDep) -> list[Part]:
    statement = select(Part).where(Part.customer_id == customer_id)
    return session.exec(statement).all()


@app.post("/purchase-orders", response_model=PurchaseOrderRead, status_code=201)
def create_purchase_order(
    purchase_order: PurchaseOrderCreate,
    session: SessionDep,
) -> PurchaseOrder:
    part = session.get(Part, purchase_order.part_id)
    if not part:
        raise HTTPException(status_code=404, detail="Part not found")
    po = PurchaseOrder(**purchase_order.dict())
    session.add(po)
    session.commit()
    session.refresh(po)
    return po


@app.put("/purchase-orders/{po_id}/approve", response_model=PurchaseOrderRead)
def approve_purchase_order(
    po_id: int,
    payload: PurchaseOrderApprove,
    background_tasks: BackgroundTasks,
    session: SessionDep,
) -> PurchaseOrder:
    po = session.get(PurchaseOrder, po_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    if po.status != "PENDING":
        raise HTTPException(status_code=400, detail="Purchase order already processed")
    if po.manager_id and po.manager_id != payload.manager_id:
        raise HTTPException(status_code=403, detail="Manager mismatch")

    po.manager_id = payload.manager_id
    po.status = "APPROVED"
    po.updated_at = datetime.utcnow()
    session.add(po)

    outbox_payload = {
        "po_id": po.id,
        "manager_id": payload.manager_id,
        "amount_cents": po.amount_cents,
    }
    for event_type in ("reserve_inventory", "notify_vendor", "notify_requester"):
        event = OutboxEvent(po_id=po.id, event_type=event_type, payload=outbox_payload)
        session.add(event)

    session.commit()
    session.refresh(po)

    background_tasks.add_task(lambda: None)
    return po
