"""Tests for annotate.py — the interactive loop driven by scripted input."""

from annotate import annotate, pending
from backend.dataset import load_dataset, save_dataset
from backend.models import DatasetRecord


def record(rid: str, *annotations: dict) -> DatasetRecord:
    return DatasetRecord(id=rid, title="t", content="c", source="s",
                         annotations=list(annotations))


def scripted(*answers: str):
    """Fake input(): returns the given answers in order."""
    it = iter(answers)
    return lambda prompt="": next(it)


def test_pending_hides_only_own_annotations():
    records = [record("a", {"annotator": "human:M", "score": 2}),
               record("b", {"annotator": "human:P", "score": 4}),
               record("c")]
    assert [r.id for r in pending(records, "human:M")] == ["b", "c"]


def test_score_with_promise_and_comment():
    records = [record("a")]
    # promise, invalid answer (re-asked), score, comment
    annotate(records, "human:M", save=lambda: None,
             input_fn=scripted("sekret zdrowia", "7", "4", "ukryty podmiot"))
    a = records[0].annotations[0]
    assert (a.annotator, a.score) == ("human:M", 4)
    assert a.note == "obietnica: sekret zdrowia; ukryty podmiot"


def test_empty_notes_give_none():
    records = [record("a")]
    annotate(records, "human:M", save=lambda: None, input_fn=scripted("", "1", ""))
    assert records[0].annotations[0].note is None


def test_skip_and_quit():
    records = [record("a"), record("b")]
    saves = []
    done = annotate(records, "human:M", save=lambda: saves.append(1),
                    input_fn=scripted("", "s", "", "q"))
    assert done == 1 and len(saves) == 1
    assert records[0].annotations[0].note == "skip"
    assert records[1].annotations == []


def test_quit_at_title_prompt():
    records = [record("a")]
    assert annotate(records, "human:M", save=lambda: None, input_fn=scripted("q")) == 0
    assert records[0].annotations == []


def test_save_dataset_roundtrip(tmp_path):
    path = tmp_path / "d.jsonl"
    records = [record("a", {"annotator": "human:M", "score": 3}), record("b")]
    save_dataset(path, records)
    assert load_dataset(path) == records
    assert not (tmp_path / "d.jsonl.tmp").exists()
