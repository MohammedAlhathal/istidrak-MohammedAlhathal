# Istidrak (`istidrak`) — Delivery-Exception Triage Service

Istidrak is a triage service for delayed and failed delivery reports that recommends a `normal` or `high` review track using a configurable runtime threshold (`PRIORITY_THRESHOLD`).

## Problem, Users & Model Scope

- **Ordering work:** Prioritizes cases by urgency (`delay_hours`, `failed_delivery_attempts`, `alternative_available`) instead of arrival order alone.
- **Risk if urgent case is marked `normal`:** High-urgency shipments wait longer, risking escalation delays and customer impact.
- **Risk if too many cases become `high`:** Early-review queues get overloaded and dilute operational focus.
- **Users:** Operations agent (final escalation/follow-up decision), shift supervisor (sets/reviews `PRIORITY_THRESHOLD`), and integration/review team (calls API and reruns verification).
- **Model limitations:** Trained on synthetic triage-time data (`delay_hours`, `failed_delivery_attempts`, `alternative_available`); synthetic results do not prove real-world delivery performance, and human staff retain final decisions.

## Request Flow & Settings

```text
[Client] -> [FastAPI Router] -> [Model Loader + Decision Engine] -> {priority, score, model_version, threshold_used}
                ^
        reads settings (.env.example, PRIORITY_THRESHOLD)
```

## API Endpoints & Examples

- `GET /health`: returns `200` when the API responds (even if the model is not loaded).
- `GET /ready`: returns `200` when ready, or `503` when the model is unavailable.
- `POST /v1/predict`: returns `200` with `priority`, `score`, `model_version`, and `threshold_used` when ready; `422` on invalid input; `503` when the model is not ready.

```json
{"delay_hours": 36.0, "failed_delivery_attempts": 3, "alternative_available": false}
```

```json
{"priority": "high", "score": 0.84, "model_version": "v1", "threshold_used": 0.70}
```

## Data, Training & Final Challenge (`PRIORITY_THRESHOLD`)

- **Fields (triage-time only):** `delay_hours` (`0..168`), `failed_delivery_attempts` (`0..10` int), `alternative_available` (`bool`), and training target `priority_label` (`normal`/`high`).
- **Reproducibility & evaluation:** Generate data with `data/generate_data.py`, train/evaluate separately with `model/train.py`, and record exact class counts and confusion matrix metrics here.
- **Threshold rule:** `PRIORITY_THRESHOLD` defaults to `0.70` and rejects non-numeric or out-of-range (`< 0` or `> 1`) values with a clear configuration error.
- **Acceptance cases:** `(score=0.60, threshold=0.70) -> normal`, `(score=0.60, threshold=0.50) -> high`, `(score=0.70, threshold=0.70) -> high`, `(threshold=1.20) -> config error`.

| Threshold setting | `score` | `threshold_used` | `priority` | Image ID |
| --- | --- | --- | --- | --- |
| `0.70` | _Fill from Compose run_ | `0.70` | _Fill from Compose run_ | _Same Image ID_ |
| `0.50` | _Fill from Compose run_ | `0.50` | _Fill from Compose run_ | _Same Image ID_ |

Check `threshold_used` vs `score` to tell whether a setting never reached the app (`threshold_used` unchanged) or reached it while the case's `score` stayed below the threshold.

## Evidence & Sources

- **Repository & Commit:** `MohammedAlhathal/istidrak-MohammedAlhathal` (`main`), commit `470ae70`.
- **PR & Actions:** Add your PR link, review note, and successful `ci.yml` / `release-verify.yml` run links; guide path: `Istidrak_Challenge_Guide_AR_EN.pdf`.
- **AI Assistance:** Assisted by AI tools for linting/type checks (`ruff`, `mypy`), `PYTHONPATH=.` test setup, Compose workflow fixes, and documentation.
