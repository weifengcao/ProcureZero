from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlmodel import select

from ..domain.database import session_scope
from ..domain.models import AuditLog


@dataclass
class SLIResult:
    value: float
    total_samples: int
    window_start: datetime
    window_end: datetime


class VendorEmailCorrectnessCalculator:
    def __init__(self, window: timedelta | None = None) -> None:
        self.window = window or timedelta(days=30)

    def evaluate(self) -> SLIResult:
        window_end = datetime.utcnow()
        window_start = window_end - self.window
        success_prefix = "call_vendor_api"
        failure_prefix = "call_vendor_api_failed"

        with session_scope() as session:
            statement = select(AuditLog).where(
                AuditLog.created_at >= window_start,
                AuditLog.created_at <= window_end,
                AuditLog.action.in_({success_prefix, failure_prefix}),
            )
            entries = session.exec(statement).all()

        total = len(entries)
        if total == 0:
            return SLIResult(value=1.0, total_samples=0, window_start=window_start, window_end=window_end)

        successes = sum(1 for entry in entries if entry.action == success_prefix)
        return SLIResult(
            value=successes / total,
            total_samples=total,
            window_start=window_start,
            window_end=window_end,
        )
