"""Tests for backend/agreement.py."""

import pytest

from backend.agreement import paired_scores, quadratic_weighted_kappa
from backend.models import DatasetRecord


def record(rid: str, *annotations: dict) -> DatasetRecord:
    return DatasetRecord(
        id=rid, title="t", content="c", source="s", annotations=list(annotations)
    )


def test_perfect_agreement_is_one():
    assert quadratic_weighted_kappa([1, 2, 3, 5], [1, 2, 3, 5]) == pytest.approx(1.0)


def test_swapped_scores_are_minus_one():
    # hand-computed: observed = 1/16, expected = 0.5/16 -> 1 - 2 = -1
    assert quadratic_weighted_kappa([1, 2], [2, 1]) == pytest.approx(-1.0)


def test_small_disagreement_beats_large_one():
    near = quadratic_weighted_kappa([1, 3, 5], [2, 3, 5])
    far = quadratic_weighted_kappa([1, 3, 5], [5, 3, 5])
    assert near > far


def test_undefined_cases_return_none():
    assert quadratic_weighted_kappa([], []) is None
    assert quadratic_weighted_kappa([3, 3], [3, 3]) is None


def test_unequal_lengths_raise():
    with pytest.raises(ValueError):
        quadratic_weighted_kappa([1], [1, 2])


def test_paired_scores_uses_only_records_rated_by_both():
    records = [
        record("1", {"annotator": "human:A", "score": 2}, {"annotator": "human:B", "score": 3}),
        record("2", {"annotator": "human:A", "score": 4}),  # B missing
        record("3", {"annotator": "human:A", "score": 1},
               {"annotator": "human:B", "score": 1, "note": "skip"}),  # B skipped
        record("4", {"annotator": "human:B", "score": 5}, {"annotator": "human:A", "score": 4}),
    ]
    assert paired_scores(records, "human:A", "human:B") == (["1", "4"], [2, 4], [3, 5])
