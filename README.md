# ProcureZero

Two contrasting implementations of the hypothetical ProcureZero platform described in the playbook narrative:

- `playbook1/` — the rapid, experiment-first monolith optimized for velocity and learning.
- `playbook2/` — the rigor-first service and workflow stack optimized for reliability and scale.

Both implementations use Python 3.11+ and `sqlmodel` for persistence to keep the examples runnable without cloud dependencies.

## Getting Started

Create a virtual environment, install dependencies, and run either service stack.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> A `requirements.txt` file is not provided intentionally. Install `fastapi`, `uvicorn`, and `sqlmodel` (plus `pydantic`, `grpcio-tools` if you want to compile the proto) to explore the code locally.

---

## Playbook 1 — Pragmatic Monolith

**Folder:** `playbook1/`

Key traits:
- Minimal FastAPI app with a shared Postgres-style schema (implemented here with SQLite for convenience).
- Flexible data model using a `JSONB`-like column (`specs`) so product teams can add fields without migrations.
- Approval endpoint writes to an outbox table while background workers (simulated with asyncio) emulate the lightweight SNS/Lambda choreography.

Run locally:
```bash
uvicorn playbook1.app:app --reload
```

Try the flow:
1. `POST /parts` to register a part with ad-hoc `specs`.
2. `POST /purchase-orders` to create an order.
3. `PUT /purchase-orders/{id}/approve` to flip the status and emit side-effect events.

The console will show the “workers” consuming the outbox and printing what would be vendor email, inventory reservation, and notification calls.

---

## Playbook 2 — Durable Services

**Folder:** `playbook2/`

Key traits:
- Strongly typed catalog data via `SpecificationType` and `PartSpecificationValue` tables.
- Purchase orders initiate an orchestrated workflow (see `workflow_engine/engine.py`) that tracks durable state per step.
- Procurement API bounded by a proto contract (`proto/procurezero.proto`) and designed to evolve into gRPC.
- Observability utilities (`observability/metrics.py`) illustrate how an SLI/SLO budget could be computed from the audit log.

Run locally:
```bash
uvicorn playbook2.services.procurement_service.app:app --reload
```

Suggested sequence:
1. Define allowed specs with `POST /specification-types`.
2. Create parts and attach strongly typed specs.
3. Submit a purchase order via `POST /purchase-orders`.
4. Approve it with `POST /purchase-orders/{id}/approve`; the workflow engine executes reserve → vendor API → notify steps and writes audit logs.
5. Inspect workflow state through the response or call `GET /purchase-orders/{id}`.

To experiment with SLI calculations:
```python
from playbook2.observability.metrics import VendorEmailCorrectnessCalculator
print(VendorEmailCorrectnessCalculator().evaluate())
```

---

## Learning the Duality

Use these two folders as reference implementations when discussing architecture trade-offs with your team:

- Show how Playbook 1 optimizes the “time-to-learning” by racing from request to working code.
- Contrast with Playbook 2’s investment in contracts, workflows, audits, and metrics that keep large organizations reliable.

The goal is not to choose one forever, but to understand *when* each is the correct tool—and how to transition between them with intent.
