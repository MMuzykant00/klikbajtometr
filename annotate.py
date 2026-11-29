#!/usr/bin/env python3
"""Annotate articles in a dataset, one at a time, in the terminal.

Follows docs/annotation_guidelines.md: you see the title first (to form
an expectation), then the content. Other people's scores are never shown,
so annotations stay independent. The file is saved after every answer.

Usage:
    python annotate.py data/articles.jsonl --annotator human:M
"""

import argparse
import re
from collections.abc import Callable
from pathlib import Path

from backend.dataset import load_dataset, save_dataset
from backend.models import Annotation, DatasetRecord

SKIP_NOTE = "skip"  # see "Przypadki szczególne" in the guidelines
# Annotation.score is required (1–5), so a skipped article gets a placeholder.
# Safe: evaluate.py and agreement.py ignore annotations noted "skip".
SKIP_PLACEHOLDER_SCORE = 1

SCALE = """\
  1 Rzetelny     2 Nieścisłości   3 Naciągany   4 Clickbait   5 Manipulacja
  s = pomiń (treść ucięta / paywall)   q = zakończ"""


def pending(records: list[DatasetRecord], annotator: str) -> list[DatasetRecord]:
    """Records this annotator has not scored (or skipped) yet."""
    return [r for r in records if all(a.annotator != annotator for a in r.annotations)]


def ask_score(input_fn: Callable[[str], str]) -> int | str:
    """Ask until we get 1–5, 's' or 'q'."""
    while True:
        answer = input_fn("Ocena [1-5 / s / q]: ").strip().lower()
        if answer in {"s", "q"}:
            return answer
        if answer in {"1", "2", "3", "4", "5"}:
            return int(answer)
        print("  Podaj cyfrę 1–5, 's' albo 'q'.")


def annotate(
    records: list[DatasetRecord],
    annotator: str,
    save: Callable[[], None],
    input_fn: Callable[[str], str] = input,
) -> int:
    """Interactive loop. Mutates `records`, calls `save()` after each answer.

    Returns the number of articles annotated (skips included).
    """
    todo = pending(records, annotator)
    print(f"Do oceny: {len(todo)} z {len(records)} artykułów.\n{SCALE}")
    done = 0
    for i, record in enumerate(todo, start=1):
        print(f"\n─── [{i}/{len(todo)}] {record.id} ───")
        print(f"TYTUŁ: {record.title}")
        promise = input_fn("Czego się spodziewasz po tytule? (Enter = bez notatki, q = zakończ): ").strip()
        if promise.lower() == "q":
            break
        print(f"\nTREŚĆ:\n{record.content}\n")

        answer = ask_score(input_fn)
        if answer == "q":
            break
        if answer == "s":
            annotation = Annotation(annotator=annotator, score=SKIP_PLACEHOLDER_SCORE,
                                    note=SKIP_NOTE)
        else:
            comment = input_fn("Notatka / wątpliwości (Enter = brak): ").strip()
            parts = [f"obietnica: {promise}" if promise else "", comment]
            note = "; ".join(p for p in parts if p) or None
            annotation = Annotation(annotator=annotator, score=answer, note=note)

        record.annotations.append(annotation)
        save()
        done += 1
    print(f"\nZapisano ocen w tej sesji: {done}.")
    return done


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dataset", type=Path, help="plik JSONL z artykułami")
    parser.add_argument("--annotator", required=True,
                        help='Twój stały identyfikator, np. "human:M"')
    args = parser.parse_args()

    if not re.fullmatch(r"human:\S+", args.annotator):
        parser.error('--annotator musi mieć postać "human:<id>", np. "human:M"')

    records = load_dataset(args.dataset)
    try:
        annotate(records, args.annotator, save=lambda: save_dataset(args.dataset, records))
    except (KeyboardInterrupt, EOFError):
        print("\nPrzerwano — wszystkie wcześniejsze oceny są już zapisane.")


if __name__ == "__main__":
    main()
