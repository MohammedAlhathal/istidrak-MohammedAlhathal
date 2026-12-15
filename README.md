# Istidrak | Triage for Delayed and Failed Delivery Reports

An independent enrichment challenge project (100 points) for the **Software Engineering Practices for AI Systems** course at [SDAIAAcademy](https://github.com/SDAIAAcademy). The service exposes a containerized FastAPI endpoint (`POST /v1/predict`) with readiness checks (`GET /health`, `GET /ready`) to recommend `normal` (routine review) or `high` (early review) triage tracks for delayed or failed delivery reports.

---

## Problem, Users, and Triage Trade-offs

A delivery operations team currently processes delivery-exception reports in arrival order, causing long-delayed shipments with repeated delivery failures to wait behind lower-urgency reports that already have an alternative delivery option, while escalation thresholds can vary across shifts.

### Users and Benefits
- **Operations Agent:** Reviews the recommended track (`normal` or `high`) and priority score to decide on escalation or follow-up; final operational judgment stays with the agent.
- **Shift Supervisor:** Adjusts `PRIORITY_THRESHOLD` (default `0.70`, e.g., `0.50` for an early-intervention shift) and verifies the active threshold returned in responses (`threshold_used`).
- **Integration Team / Technical Reviewer:** Calls the API, handles `422` validation and `503` unready responses cleanly, and reproduces builds, tests, and releases.

### Operational Trade-offs
- **Work Ordering:** Prioritizing high-risk cases (`high`) surfaces overdue or repeatedly failed shipments earlier while keeping routine items moving.
- **False Negatives (Urgent Classified as `normal`):** High-urgency cases may sit longer without intervention, increasing customer impact and SLA misses.
- **Over-routing to `high`:** Sending too many reports to the early-review track dilutes focus, creates alert fatigue, and slows down genuinely critical escalations.

---

## Architecture and Runtime Configuration

```text
Client / Triage Caller
        │
        ▼
┌───────────────────────────────┐
│ FastAPI (`app/main.py`)       │
│  ├── GET  /health (200)       │
│  ├── GET  /ready  (200 / 503) │
│  └── POST /v1/predict         │
└───────┬───────────────┬───────┘
        │               │
  Reads env at startup  │ Validates payload
  (`app/config.py`)     │ (`app/schemas.py`)
        │               ▼
        │       ┌───────────────────────────────┐
        │       │ Loaded Model (`app/model_loader.py`)
        │       │ model/artifacts/model.joblib  │
        │       │ -> score in [0.0, 1.0]        │
        │       └───────────────┬───────────────┘
        ▼                       ▼
┌────────────────────────────────────────────────┐
│ Priority Decision (`app/triage.py`)            │
│ priority = "high" if score >= PRIORITY_THRESHOLD
│            else "normal"                     │
└────────────────────────────────────────────────┘



## Quality Checks & Testing

Run linting, formatting, type checking, and tests locally:

```bash
ruff check .
ruff format --check .
mypy app
PYTHONPATH=. pytest -v
