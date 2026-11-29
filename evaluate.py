#!/usr/bin/env python3
"""Evaluate the LLM judge against the reference dataset.

Every run is saved to results/ (model, prompt hash, dataset hash,
metrics, per-article predictions), so runs can be compared later.

Usage:
    1. Copy .env.example to .env and paste your Groq API key
    2. pip install -r requirements.txt
    3. python evaluate.py [dataset.jsonl] [--model MODEL] [--out-dir DIR]
"""

import argparse
import hashlib
import json
import os
import statistics
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

from backend.client import DEFAULT_MODEL, PROMPT_PATH, evaluate_article
from backend.dataset import load_dataset
from backend.models import ArticleInput, DatasetRecord

load_dotenv()  # loads GROQ_API_KEY from .env

DEFAULT_DATASET = "data/sample_headlines.jsonl"
DEFAULT_OUT_DIR = "results"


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


def file_sha256(path: str | Path) -> str:
    """Short content hash — tells whether two runs used the same prompt/data."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def save_run(run: dict, out_dir: str | Path) -> Path:
    """Write one run to <out_dir>/<timestamp>_<model>.json and return the path."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = run["timestamp"].replace(":", "").replace("-", "")[:15]  # 20261129T153000
    safe_model = run["model"].replace("/", "_")
    path = out_dir / f"{stamp}_{safe_model}.json"
    path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dataset", nargs="?", default=DEFAULT_DATASET)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--out-dir", default=DEFAULT_OUT_DIR)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("❌ Brak GROQ_API_KEY — skopiuj .env.example do .env i wklej swój klucz")
        print("   Klucz dostaniesz na: https://console.groq.com/keys")
        return

    records = load_dataset(args.dataset)
    client = Groq(api_key=api_key)

    pairs: list[tuple[int, int]] = []
    predictions: list[dict] = []
    failed: list[str] = []
    skipped: list[str] = []
    llm_reference = 0

    print(f"🔍 Ewaluacja {args.model} na {args.dataset} ({len(records)} rekordów)\n")
    print(f"{'id':<10} {'ref':>3} {'pred':>4} {'diff':>4}")

    for record in records:
        ref = reference_score(record)
        if ref is None:
            skipped.append(record.id)
            continue
        ref_score, is_human = ref
        entry = {"id": record.id, "reference": ref_score, "reference_is_human": is_human}

        try:
            article = ArticleInput(title=record.title, content=record.content)
            result = evaluate_article(article, client, model=args.model)
        except Exception as e:  # one bad response shouldn't kill the whole run
            failed.append(record.id)
            predictions.append({**entry, "error": f"{type(e).__name__}: {e}"})
            print(f"{record.id:<10} {ref_score:>3}    ❌ {type(e).__name__}: {e}")
            continue

        pred = result.score
        pairs.append((pred, ref_score))
        predictions.append({**entry, "prediction": result.model_dump()})
        llm_reference += not is_human
        marker = "" if is_human else "  (ref: LLM)"
        print(f"{record.id:<10} {ref_score:>3} {pred:>4} {pred - ref_score:>+4}{marker}")

    print()
    if skipped:
        print(f"⏭️  Pominięte (brak użytecznej adnotacji): {', '.join(skipped)}")
    if failed:
        print(f"❌ Błędy modelu ({len(failed)}): {', '.join(failed)}")

    metrics = compute_metrics(pairs) if pairs else None
    if metrics:
        print(
            f"📊 n={len(pairs)}  exact={metrics['exact']:.0%}  "
            f"±1={metrics['within_1']:.0%}  MAE={metrics['mae']:.2f}"
        )
        if llm_reference:
            print(
                f"⚠️  {llm_reference}/{len(pairs)} ocen referencyjnych pochodzi od LLM, nie od człowieka —"
                " to zgodność dwóch modeli, nie trafność."
            )
    else:
        print("Brak wyników do policzenia metryk.")

    run = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": args.model,
        "prompt_sha256": file_sha256(PROMPT_PATH),
        "dataset": args.dataset,
        "dataset_sha256": file_sha256(args.dataset),
        "n_evaluated": len(pairs),
        "n_reference_llm": llm_reference,
        "skipped": skipped,
        "failed": failed,
        "metrics": metrics,
        "predictions": predictions,
    }
    print(f"💾 Zapisano: {save_run(run, args.out_dir)}")


if __name__ == "__main__":
    main()
