"""Loading the evaluation dataset (data/*.jsonl)."""

import os
from pathlib import Path

from pydantic import ValidationError

from backend.models import DatasetRecord


def load_dataset(path: str | Path) -> list[DatasetRecord]:
    """Read a JSONL file and validate every line as a DatasetRecord.

    Fails loudly on the first bad line, pointing at the file and line
    number — a silently skipped record would skew the metrics.
    """
    path = Path(path)
    records: list[DatasetRecord] = []
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue  # allow blank lines, e.g. a trailing newline
            try:
                records.append(DatasetRecord.model_validate_json(line))
            except ValidationError as e:
                raise ValueError(f"{path}:{line_no}: invalid record\n{e}") from e
    return records


def save_dataset(path: str | Path, records: list[DatasetRecord]) -> None:
    """Write records as JSONL, atomically.

    We write to a temporary file next to the target and then swap it in
    with os.replace (atomic on the same filesystem). If the program dies
    mid-write, the original file stays intact instead of half-written.
    """
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(record.model_dump_json(exclude_none=True) + "\n")
    os.replace(tmp, path)
