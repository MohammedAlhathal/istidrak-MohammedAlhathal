from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def generate_synthetic_data(rows: int = 400, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    delay_hours = np.round(rng.uniform(0.0, 168.0, size=rows), 2)
    failed_delivery_attempts = rng.integers(0, 11, size=rows)
    alternative_available = rng.integers(0, 2, size=rows).astype(bool)

    # Triage-time urgency signal (no post-decision information)
    urgency_score = (
        0.032 * delay_hours
        + 0.45 * failed_delivery_attempts
        - 1.10 * alternative_available.astype(float)
        - 2.20
    )
    probability = 1.0 / (1.0 + np.exp(-urgency_score))
    high_mask = probability >= 0.50

    priority_label = np.where(high_mask, "high", "normal")

    df = pd.DataFrame(
        {
            "delay_hours": delay_hours,
            "failed_delivery_attempts": failed_delivery_attempts,
            "alternative_available": alternative_available,
            "priority_label": priority_label,
        }
    )
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic triage dataset.")
    parser.add_argument("--rows", type=int, default=400)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("data/delivery_triage.csv"))
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    df = generate_synthetic_data(rows=args.rows, seed=args.seed)
    df.to_csv(args.output, index=False)

    counts = df["priority_label"].value_counts().to_dict()
    print(f"Saved {len(df)} rows to {args.output} | counts={counts}")


if __name__ == "__main__":
    main()
