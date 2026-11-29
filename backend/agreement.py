"""Inter-annotator agreement for the 1–5 clickbait scale."""

from backend.models import DatasetRecord

SCALE = range(1, 6)


def paired_scores(
    records: list[DatasetRecord], annotator_a: str, annotator_b: str
) -> tuple[list[str], list[int], list[int]]:
    """Scores of two annotators on the records both of them rated.

    Returns (record ids, scores of A, scores of B), aligned by position.
    Annotations noted "skip" don't count as a rating.
    """
    ids: list[str] = []
    a_scores: list[int] = []
    b_scores: list[int] = []
    for record in records:
        by_annotator = {
            a.annotator: a.score for a in record.annotations if a.note != "skip"
        }
        if annotator_a in by_annotator and annotator_b in by_annotator:
            ids.append(record.id)
            a_scores.append(by_annotator[annotator_a])
            b_scores.append(by_annotator[annotator_b])
    return ids, a_scores, b_scores


def quadratic_weighted_kappa(a: list[int], b: list[int]) -> float | None:
    """Cohen's kappa with quadratic weights.

    1.0 = perfect agreement, 0.0 = no better than chance, < 0 = worse.
    Quadratic weights fit an ordinal scale: disagreeing by 4 points is
    penalised 16x more than by 1 point, unlike plain kappa which treats
    every disagreement the same.

    Returns None when kappa is undefined (no pairs, or both annotators
    gave one and the same score to everything, so chance agreement is 100%).
    """
    if len(a) != len(b):
        raise ValueError("score lists must have equal length")
    n = len(a)
    if n == 0:
        return None

    k = len(SCALE)

    def weight(i: int, j: int) -> float:
        return (i - j) ** 2 / (k - 1) ** 2

    # observed disagreement: average weight over the actual pairs
    observed = sum(weight(x, y) for x, y in zip(a, b)) / n

    # expected disagreement if the two annotators rated independently,
    # each keeping their own score distribution (marginals)
    p_a = {s: a.count(s) / n for s in SCALE}
    p_b = {s: b.count(s) / n for s in SCALE}
    expected = sum(weight(i, j) * p_a[i] * p_b[j] for i in SCALE for j in SCALE)

    if expected == 0:
        return None
    return 1 - observed / expected
