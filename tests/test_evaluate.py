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


def test_unannotated_record_gives_no_reference():
    assert reference_score(record()) is None


def test_compute_metrics():
    m = compute_metrics([(5, 5), (2, 1), (1, 4)])  # errors: 0, 1, 3
    assert m["exact"] == pytest.approx(1 / 3)
    assert m["within_1"] == pytest.approx(2 / 3)
    assert m["mae"] == pytest.approx(4 / 3)


def test_file_sha256_changes_with_content(tmp_path):
    from evaluate import file_sha256

    p = tmp_path / "prompt.txt"
    p.write_text("v1", encoding="utf-8")
    h1 = file_sha256(p)
    p.write_text("v2", encoding="utf-8")
    assert len(h1) == 12 and file_sha256(p) != h1


def test_save_run_writes_json_named_by_time_and_model(tmp_path):
    import json

    from evaluate import save_run

    run = {"timestamp": "2026-11-29T15:30:00+00:00", "model": "openai/gpt-oss-120b",
           "metrics": {"mae": 0.5}}
    path = save_run(run, tmp_path / "results")
    assert path.name == "20261129T153000_openai_gpt-oss-120b.json"
    assert json.loads(path.read_text(encoding="utf-8")) == run
