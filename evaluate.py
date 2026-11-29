#!/usr/bin/env python3
"""Evaluate the LLM judge against the reference dataset.

Usage:
    1. Copy .env.example to .env and paste your Groq API key
    2. pip install -r requirements.txt
    3. python evaluate.py [path/to/dataset.jsonl]
"""

import os
import statistics
import sys

from dotenv import load_dotenv
from groq import Groq

from backend.client import evaluate_article
from backend.dataset import load_dataset
from backend.models import ArticleInput, DatasetRecord

load_dotenv()  # loads GROQ_API_KEY from .env

DEFAULT_DATASET = "data/sample_headlines.jsonl"


def reference_score(record: DatasetRecord) -> tuple[int, bool] | None:
    """Pick the reference score for a record.

    Human annotations win; LLM annotations are only a fallback.
    Annotations noted "skip" (see docs/annotation_guidelines.md) are ignored.
    Several scores are combined with median_low — a robust middle value
    that is always one of the real scores on the 1–5 scale.

    Returns (score, is_human), or None if nothing usable is left.
    """
    usable = [a for a in record.annotations if a.note != "skip"]
    human = [a.score for a in usable if a.annotator.startswith("human:")]
    scores = human or [a.score for a in usable]
    if not scores:
        return None
    return statistics.median_low(scores), bool(human)


def compute_metrics(pairs: list[tuple[int, int]]) -> dict[str, float]:
    """Metrics for (predicted, reference) pairs on the ordinal 1–5 scale."""
    n = len(pairs)
    errors = [abs(pred - ref) for pred, ref in pairs]
    return {
        "exact": sum(e == 0 for e in errors) / n,     # trafienie co do punktu
        "within_1": sum(e <= 1 for e in errors) / n,  # pomyłka najwyżej o 1
        "mae": sum(errors) / n,                       # średni błąd w punktach
    }


def main() -> None:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("❌ Brak GROQ_API_KEY — skopiuj .env.example do .env i wklej swój klucz")
        print("   Klucz dostaniesz na: https://console.groq.com/keys")
        return

    dataset_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DATASET
    records = load_dataset(dataset_path)
    client = Groq(api_key=api_key)

    pairs: list[tuple[int, int]] = []
    failed: list[str] = []
    skipped: list[str] = []
    llm_reference = 0

    print(f"🔍 Ewaluacja na {dataset_path} ({len(records)} rekordów)\n")
    print(f"{'id':<10} {'ref':>3} {'pred':>4} {'diff':>4}")

    for record in records:
        ref = reference_score(record)
        if ref is None:
            skipped.append(record.id)
            continue
        ref_score, is_human = ref

        try:
            article = ArticleInput(title=record.title, content=record.content)
            pred = evaluate_article(article, client).score
        except Exception as e:  # one bad response shouldn't kill the whole run
            failed.append(record.id)
            print(f"{record.id:<10} {ref_score:>3}    ❌ {type(e).__name__}: {e}")
            continue

        pairs.append((pred, ref_score))
        llm_reference += not is_human
        marker = "" if is_human else "  (ref: LLM)"
        print(f"{record.id:<10} {ref_score:>3} {pred:>4} {pred - ref_score:>+4}{marker}")

    print()
    if skipped:
        print(f"⏭️  Pominięte (brak użytecznej adnotacji): {', '.join(skipped)}")
    if failed:
        print(f"❌ Błędy modelu ({len(failed)}): {', '.join(failed)}")
    if not pairs:
        print("Brak wyników do policzenia metryk.")
        return

    m = compute_metrics(pairs)
    print(f"📊 n={len(pairs)}  exact={m['exact']:.0%}  ±1={m['within_1']:.0%}  MAE={m['mae']:.2f}")
    if llm_reference:
        print(
            f"⚠️  {llm_reference}/{len(pairs)} ocen referencyjnych pochodzi od LLM, nie od człowieka —"
            " to zgodność dwóch modeli, nie trafność."
        )


if __name__ == "__main__":
    main()
