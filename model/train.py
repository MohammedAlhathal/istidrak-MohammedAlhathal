from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = ["delay_hours", "failed_delivery_attempts", "alternative_available"]


def train_model(
    data_path: Path,
    artifact_dir: Path,
    model_version: str = "synthetic-lr-v1",
    test_size: float = 0.25,
    random_state: int = 42,
) -> dict[str, object]:
    df = pd.read_csv(data_path)

    x = df[FEATURE_COLUMNS].copy()
    x["alternative_available"] = x["alternative_available"].astype(int)
    y = (df["priority_label"] == "high").astype(int)

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )

    pipeline = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1000, random_state=random_state)),
        ]
    )
    pipeline.fit(x_train, y_train)

    y_pred = pipeline.predict(x_test)
    cm = confusion_matrix(y_test, y_pred).tolist()
    acc = float(accuracy_score(y_test, y_pred))

    artifact_dir.mkdir(parents=True, exist_ok=True)
    model_file = artifact_dir / "model.joblib"
    metrics_file = artifact_dir / "metrics.json"

    joblib.dump(
        {
            "pipeline": pipeline,
            "model_version": model_version,
            "features": FEATURE_COLUMNS,
        },
        model_file,
    )

    metrics = {
        "model_version": model_version,
        "train_rows": int(len(x_train)),
        "eval_rows": int(len(x_test)),
        "accuracy": round(acc, 4),
        "confusion_matrix": cm,
        "labels_order": ["normal (0)", "high (1)"],
    }
    metrics_file.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Logistic Regression triage model.")
    parser.add_argument("--data", type=Path, default=Path("data/delivery_triage.csv"))
    parser.add_argument("--out-dir", type=Path, default=Path("model/artifacts"))
    parser.add_argument("--version", type=str, default="synthetic-lr-v1")
    args = parser.parse_args()

    metrics = train_model(
        data_path=args.data, artifact_dir=args.out_dir, model_version=args.version
    )
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
