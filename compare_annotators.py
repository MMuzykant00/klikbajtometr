#!/usr/bin/env python3
"""Compare two annotators on the dataset — how consistently do they score?

Usage:
    python compare_annotators.py human:A human:B [path/to/dataset.jsonl]
"""

import sys

from backend.agreement import paired_scores, quadratic_weighted_kappa
from backend.dataset import load_dataset

DEFAULT_DATASET = "data/sample_headlines.jsonl"
DISAGREEMENT_THRESHOLD = 2  # differences this big are worth discussing together


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    annotator_a, annotator_b = sys.argv[1], sys.argv[2]
    dataset_path = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_DATASET

    records = load_dataset(dataset_path)
    ids, a, b = paired_scores(records, annotator_a, annotator_b)

    print(f"{annotator_a} vs {annotator_b} — {dataset_path}")
    print(f"Wspólnie ocenione artykuły: {len(ids)} z {len(records)}")
    if not ids:
        print("Brak wspólnych ocen — nie ma czego porównać.")
        return

    exact = sum(x == y for x, y in zip(a, b)) / len(ids)
    kappa = quadratic_weighted_kappa(a, b)
    print(f"Identyczna ocena: {exact:.0%}")
    if kappa is None:
        print("Kappa: niezdefiniowana (oboje daliście wszystkim tę samą ocenę)")
    else:
        print(f"Kappa (ważona kwadratowo): {kappa:.2f}")
    if len(ids) < 30:
        print(f"Uwaga: mała próba (liczba par: {len(ids)}) — kappa jest niestabilna.")

    big = [(i, x, y) for i, x, y in zip(ids, a, b) if abs(x - y) >= DISAGREEMENT_THRESHOLD]
    if big:
        print(f"\nDo omówienia (różnica ≥ {DISAGREEMENT_THRESHOLD} pkt):")
        for rid, x, y in big:
            print(f"  {rid}: {annotator_a}={x}  {annotator_b}={y}")


if __name__ == "__main__":
    main()
