from __future__ import annotations

from datetime import datetime
from typing import Callable

from sqlmodel import Session, select

from ..domain.database import session_scope
from ..domain.models import (
    PurchaseOrder,
    PurchaseOrderStatus,
    WorkflowExecution,
    WorkflowState,
    WorkflowStep,
    WorkflowStepStatus,
)
from . import activities

StepHandler = Callable[[Session, PurchaseOrder, str], None]


class PurchaseOrderWorkflow:
    def __init__(self, execution: WorkflowExecution, purchase_order: PurchaseOrder):
        self.execution = execution
        self.purchase_order = purchase_order
        self.actor = "workflow_engine"
        self.steps: list[tuple[str, StepHandler]] = [
            ("reserve_inventory", self._reserve_inventory),
            ("call_vendor_api", self._call_vendor_api),
            ("notify_requester", self._notify_requester),
        ]

    def run(self, session: Session) -> None:
        for index, (step_name, handler) in enumerate(self.steps, start=1):
            workflow_step = self._get_or_create_step(session, step_name, index)
            if workflow_step.status == WorkflowStepStatus.completed:
                continue

            workflow_step.status = WorkflowStepStatus.running
            workflow_step.attempt += 1
            workflow_step.updated_at = datetime.utcnow()
            session.add(workflow_step)
            try:
                handler(session, self.purchase_order, self.actor)
                workflow_step.status = WorkflowStepStatus.completed
            except Exception as exc:  # pragma: no cover - defensive guard
                workflow_step.status = WorkflowStepStatus.failed
                workflow_step.last_error = str(exc)
                self.execution.state = WorkflowState.failed
                self.execution.finished_at = datetime.utcnow()
                self.purchase_order.status = PurchaseOrderStatus.failed
                self.purchase_order.updated_at = datetime.utcnow()
                session.add(workflow_step)
                session.add(self.execution)
                session.add(self.purchase_order)
                raise
            workflow_step.updated_at = datetime.utcnow()
            session.add(workflow_step)

        self.execution.state = WorkflowState.completed
        self.execution.finished_at = datetime.utcnow()
        self.purchase_order.status = PurchaseOrderStatus.approved
        self.purchase_order.updated_at = datetime.utcnow()
        session.add(self.execution)
        session.add(self.purchase_order)

    def _get_or_create_step(self, session: Session, name: str, order: int) -> WorkflowStep:
        statement = select(WorkflowStep).where(
            WorkflowStep.workflow_id == self.execution.id,
            WorkflowStep.name == name,
        )
        step = session.exec(statement).one_or_none()
        if step:
            return step
        step = WorkflowStep(workflow_id=self.execution.id, name=name)
        session.add(step)
        session.commit()
        session.refresh(step)
        return step

    def _reserve_inventory(self, session: Session, po: PurchaseOrder, actor: str) -> None:
        activities.reserve_inventory(session, po.id, actor)

    def _call_vendor_api(self, session: Session, po: PurchaseOrder, actor: str) -> None:
        activities.call_vendor_api(session, po.id, actor)

    def _notify_requester(self, session: Session, po: PurchaseOrder, actor: str) -> None:
        message = "Purchase order approved"
        activities.notify_requester(session, po.id, actor, message)


class WorkflowEngine:
    def start_purchase_order(self, po_id: int) -> WorkflowExecution:
        with session_scope() as session:
            purchase_order = session.get(PurchaseOrder, po_id)
            if not purchase_order:
                raise ValueError("Purchase order not found")
            if purchase_order.workflow_id:
                execution = session.get(WorkflowExecution, purchase_order.workflow_id)
                if execution:
                    return execution

            execution = WorkflowExecution(name="PurchaseOrderWorkflow", business_key=str(po_id))
            session.add(execution)
            session.commit()
            session.refresh(execution)

            purchase_order.workflow_id = execution.id
            session.add(purchase_order)
            session.commit()

        self._run_workflow(execution.id)
        with session_scope() as session:
            execution = session.get(WorkflowExecution, execution.id)
            if not execution:
                raise ValueError("Workflow execution missing after run")
            session.refresh(execution)
            return execution

    def _run_workflow(self, execution_id: int) -> None:
        with session_scope() as session:
            execution = session.get(WorkflowExecution, execution_id)
            if not execution:
                raise ValueError("Workflow execution not found")
            statement = select(PurchaseOrder).where(PurchaseOrder.workflow_id == execution_id)
            purchase_order = session.exec(statement).one()

            workflow = PurchaseOrderWorkflow(execution, purchase_order)
            workflow.run(session)
