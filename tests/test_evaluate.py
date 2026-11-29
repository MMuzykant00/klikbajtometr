"""Tests for the pure helpers in evaluate.py (no API calls)."""

import pytest

from backend.models import DatasetRecord
from evaluate import compute_metrics, reference_score


def record(*annotations: dict) -> DatasetRecord:
    return DatasetRecord(
        id="x", title="t", content="c", source="s", annotations=list(annotations)
    )


def test_llm_only_reference_is_marked_non_human():
    assert reference_score(record({"annotator": "llm:x", "score": 5})) == (5, False)


def test_human_annotations_take_precedence_over_llm():
    r = record(
        {"annotator": "llm:x", "score": 5},
        {"annotator": "human:A", "score": 2},
        {"annotator": "human:B", "score": 3},
    )
    # median_low of [2, 3] -> 2; the LLM's 5 is ignored
    assert reference_score(r) == (2, True)


def test_skip_notes_are_ignored():
    r = record(
        {"annotator": "human:A", "score": 1, "note": "skip"},
        {"annotator": "llm:x", "score": 4},
    )
    assert reference_score(r) == (4, False)


def test_only_skipped_annotations_give_no_reference():
    assert reference_score(record({"annotator": "human:A", "score": 1, "note": "skip"})) is None


def test_compute_metrics():
    m = compute_metrics([(5, 5), (2, 1), (1, 4)])  # errors: 0, 1, 3
    assert m["exact"] == pytest.approx(1 / 3)
    assert m["within_1"] == pytest.approx(2 / 3)
    assert m["mae"] == pytest.approx(4 / 3)
