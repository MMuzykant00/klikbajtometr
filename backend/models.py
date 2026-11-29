"""Pydantic models for Klikbajtometr — schema validation for LLM output."""

from pydantic import BaseModel, Field, field_validator
from enum import IntEnum


class ClickbaitLevel(IntEnum):
    """Skala clickbaitu 1–5."""
    RZETELNY = 1       # Tytuł wiernie oddaje treść
    NIESCISLOSCI = 2   # Lekkie ubarwienie, ale treść pokrywa obietnicę
    NACIAGANY = 3      # Tytuł obiecuje więcej niż artykuł dostarcza
    CLICKBAIT = 4      # Wyraźna manipulacja — fałszywe oczekiwania
    MANIPULACJA = 5    # Tytuł nie ma związku z treścią


LABEL_MAP: dict[int, str] = {
    1: "Rzetelny",
    2: "Nieścisłości",
    3: "Naciągany",
    4: "Clickbait",
    5: "Manipulacja",
}


class ClickbaitScore(BaseModel):
    """Structured output from the LLM-as-judge.

    Pydantic validates every field — if the LLM returns score=15
    or forgets a field, we get a clear error instead of garbage.
    """
    promise: str = Field(
        description="Co tytuł sugeruje czytelnikowi — jakich informacji oczekuje?"
    )
    delivery: str = Field(
        description="Czy treść spełnia obietnicę tytułu? Co jest, czego brakuje?"
    )
    manipulation: str = Field(
        description="Jakie sztuczki zastosowano? (superlatiwy, fałszywa pilność, ukryty podmiot...)"
    )
    score: int = Field(ge=1, le=5, description="Ocena clickbaitu 1–5")
    label: str = Field(description="Label: Rzetelny / Nieścisłości / Naciągany / Clickbait / Manipulacja")
    honest_title: str = Field(description="Propozycja uczciwego tytułu")
    reasoning: str = Field(description="Jedno zdanie podsumowania")

    @property
    def expected_label(self) -> str:
        """Return the label that matches the score, for validation."""
        return LABEL_MAP.get(self.score, "???")

    
    @field_validator("label")
    @classmethod
    def label_must_be_valid(cls, v: str) -> str:
        valid = set(LABEL_MAP.values())
        if v not in valid:
            raise ValueError(f"Label '{v}' not in {valid}")
        return v

class ArticleInput(BaseModel):
    """Input: article title + content to evaluate."""
    title: str = Field(min_length=5, description="Tytuł artykułu")
    content: str = Field(min_length=50, description="Treść artykułu (min. 50 znaków)")
    source_url: str | None = Field(default=None, description="URL artykułu (opcjonalny)")


class Annotation(BaseModel):
    """One reference score for an article, with its provenance.

    `annotator` says who produced the score, e.g. "human:A" or
    "llm:claude-chat". Only "human:*" annotations count as ground truth.
    """
    annotator: str = Field(pattern=r"^(human|llm):\S+$")
    score: int = Field(ge=1, le=5)
    note: str | None = None  # annotator's comment, e.g. doubts or "skip"


class DatasetRecord(BaseModel):
    """One line of data/*.jsonl — an article plus its annotations.

    `annotations` may be empty: a freshly collected article waits in the
    dataset until someone annotates it (annotate.py). Evaluation skips
    records without a usable reference score.
    """
    id: str
    title: str
    content: str
    source: str
    annotations: list[Annotation] = Field(default_factory=list)
