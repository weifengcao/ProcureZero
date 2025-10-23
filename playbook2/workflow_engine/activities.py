from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlmodel import Session

from ..domain.models import AuditLog


def reserve_inventory(session: Session, po_id: int, actor: str) -> None:
    _log(session, "purchase_order", po_id, "reserve_inventory", actor)


def call_vendor_api(session: Session, po_id: int, actor: str) -> None:
    _log(session, "purchase_order", po_id, "call_vendor_api", actor)


def notify_requester(session: Session, po_id: int, actor: str, message: str) -> None:
    _log(session, "purchase_order", po_id, f"notify:{message}", actor)


def _log(session: Session, entity: str, entity_id: int, action: str, actor: str) -> None:
    log = AuditLog(
        entity=entity,
        entity_id=str(entity_id),
        action=action,
        actor=actor,
        payload=f"{{\"timestamp\": \"{datetime.utcnow().isoformat()}\"}}",
    )
    session.add(log)
