"""Tests for backend/dataset.py."""

import json

import pytest

from backend.dataset import load_dataset

RECORD = {
    "id": "t-001",
    "title": "Tytuł",
    "content": "Treść",
    "source": "test",
    "annotations": [{"annotator": "human:A", "score": 3}],
}


def write_jsonl(path, lines: list[str]):
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_loads_valid_records(tmp_path):
    path = write_jsonl(tmp_path / "d.jsonl", [json.dumps(RECORD)] * 2)
    records = load_dataset(path)
    assert len(records) == 2
    assert records[0].annotations[0].annotator == "human:A"


def test_skips_blank_lines(tmp_path):
    path = write_jsonl(tmp_path / "d.jsonl", [json.dumps(RECORD), "", "   "])
    assert len(load_dataset(path)) == 1


def test_invalid_record_reports_line_number(tmp_path):
    bad = {**RECORD, "annotations": [{"annotator": "human:A", "score": 9}]}
    path = write_jsonl(tmp_path / "d.jsonl", [json.dumps(RECORD), json.dumps(bad)])
    with pytest.raises(ValueError, match=r"d\.jsonl:2:"):
        load_dataset(path)


def test_record_without_annotations_is_valid(tmp_path):
    unannotated = {k: v for k, v in RECORD.items() if k != "annotations"}
    path = write_jsonl(tmp_path / "d.jsonl", [json.dumps(unannotated)])
    assert load_dataset(path)[0].annotations == []


def test_repo_sample_dataset_is_valid():
    assert len(load_dataset("data/sample_headlines.jsonl")) > 0
