# Istidrak (`istidrak`) — Delivery-Exception Triage Service

Istidrak is a triage service for delayed and failed delivery reports that recommends a `normal` or `high` review track using a configurable runtime threshold (`PRIORITY_THRESHOLD`).

## Problem, Triage Impact & Users

- **Ordering work:** Prioritizes cases with higher urgency indicators (`delay_hours`, `failed_delivery_attempts`, `alternative_available`) instead of arrival order alone.
- **Urgent case classified as `normal`:** A delayed or repeatedly failing delivery may wait behind lower-urgency reports, risking missed recovery windows and escalation delays.
- **Too many cases sent to `high`:** Over-assigning cases to the early-review track dilutes operational focus and creates queue bottlenecks during busy shifts.
- **Users:** Operations agent (makes final escalation/follow-up decision), shift supervisor (sets and reviews `PRIORITY_THRESHOLD` for shifts), and integration/review team (calls API, inspects errors, and reruns verification).
- **Model limitations:** Trained on synthetic triage-time data (`delay_hours`, `failed_delivery_attempts`, `alternative_available`); synthetic accuracy does not prove real-world performance, and human staff retain final operational authority.

## Request Flow & Configuration

```text
[Client / Triage System] -> [FastAPI Router] -> [Model Loader + Decision Engine] -> {priority, score, model_version, threshold_used}
                                 ^
                         reads env (.env.example, PRIORITY_THRESHOLD, MODEL_PATH, MODEL_VERSION)
```

## API Contract & Examples

- `GET /health`: returns `200` when the API responds (even if the model is not loaded).
- `GET /ready`: returns `200` when the model is ready, or `503` when the model is unavailable.
- `POST /v1/predict`: returns `200` with `priority`, `score`, `model_version`, and `threshold_used` when ready; `422` on invalid input; `503` when the model is not ready.

```json
{"delay_hours": 36.0, "failed_delivery_attempts": 3, "alternative_available": false}
```

```json
{"priority": "high", "score": 0.99, "model_version": "synthetic-lr-v1", "threshold_used": 0.70}
```

## Data, Training & Evaluation

- **Source & generation:** Synthetically generated via `data/generate_data.py` into `data/delivery_triage.csv` (`400` rows total: `high`: `335`, `normal`: `65`) using triage-time fields only (`delay_hours` in `0..168`, `failed_delivery_attempts` integer in `0..10`, `alternative_available` boolean, and `priority_label`).
- **Train / evaluation split & model:** Trained with `model/train.py` (`model_version`: `synthetic-lr-v1`) using `300` training rows and `100` evaluation rows, achieving `0.99` evaluation accuracy.
- **Confusion matrix (`labels_order`: `normal (0)`, `high (1)`):** `[[15, 1], [0, 84]]` (`15` true `normal`, `1` `normal` predicted as `high`, `0` `high` predicted as `normal`, `84` true `high`).
- **Misclassification explanation:** The single error (`1` false positive on `normal`) occurred where a `normal` case's feature combination pushed its predicted probability slightly across the decision boundary into `high`, routing one routine case to early review rather than missing an urgent `high` case.

## Final Challenge: `PRIORITY_THRESHOLD` Verification

- **Runtime behavior:** `PRIORITY_THRESHOLD` defaults to `0.70` and rejects non-numeric values or values outside `[0.0, 1.0]` with an explicit configuration error rather than silently falling back.
- **Acceptance cases:** `(score=0.60, threshold=0.70) -> normal`, `(score=0.60, threshold=0.50) -> high`, `(score=0.70, threshold=0.70) -> high`, `(threshold=1.20) -> explicit configuration error`.

| Threshold setting | `score` | `threshold_used` | `priority` | Image ID |
| --- | --- | --- | --- | --- |
| `0.70` | `_Paste_from_release_verify_log_` | `0.70` | `_Paste_from_release_verify_log_` | `_Paste_same_IMAGE_ID_` |
| `0.50` | `_Paste_from_release_verify_log_` | `0.50` | `_Paste_from_release_verify_log_` | `_Paste_same_IMAGE_ID_` |

- **Diagnostic rule:** Compare `threshold_used` and `score` in the `POST /v1/predict` response: if `threshold_used` still shows the old value (e.g., `0.70`), the environment setting did not reach the running container; if `threshold_used` matches the updated value (e.g., `0.50`) while `priority` stays `normal`, the setting reached the service and the case's `score` did not cross that threshold.

## Reviewable Evidence & Sources

- **Repository & Commit:** `MohammedAlhathal/istidrak-MohammedAlhathal` (`main`), commit `35ee10a` (followed by commit update).
- **Pull Request & Review:** https://github.com/MohammedAlhathal/istidrak-MohammedAlhathal/pulls — Self-review completed: verified ruff/mypy/pytest with PYTHONPATH=., fixed Compose path and threshold checks in release-verify.yml, and documented dataset metrics and diagnostic rules.
- **GitHub Actions Runs:** `ci.yml` (https://github.com/MohammedAlhathal/istidrak-MohammedAlhathal/actions) and `release-verify.yml` (https://github.com/MohammedAlhathal/istidrak-MohammedAlhathal/actions); challenge guide: `Istidrak_Challenge_Guide_AR_EN.pdf`.
- **AI Assistance:** Assisted by AI tools for linting/type checks (`ruff`, `mypy`), `PYTHONPATH=.` test configuration, Compose workflow verification, and documentation.
