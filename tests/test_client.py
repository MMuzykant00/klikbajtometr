"""Tests for backend/client.py with a fake Groq client (no network)."""

import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from backend.client import EmptyLLMResponseError, evaluate_article
from backend.models import ArticleInput

ARTICLE = ArticleInput(title="Tytuł testowy", content="x" * 60)

VALID = {
    "promise": "p", "delivery": "d", "manipulation": "m", "score": 4,
    "label": "Clickbait", "honest_title": "h", "reasoning": "r",
}


class FakeGroq:
    """Mimics client.chat.completions.create and records the request."""

    def __init__(self, content, finish_reason="stop"):
        self._response = SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content=content), finish_reason=finish_reason,
        )])
        self.request = None
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.request = kwargs
        return self._response


def test_parses_valid_response():
    result = evaluate_article(ARTICLE, FakeGroq(json.dumps(VALID)))
    assert result.score == 4 and result.label == "Clickbait"


def test_requests_strict_schema_with_label_enum():
    fake = FakeGroq(json.dumps(VALID))
    evaluate_article(ARTICLE, fake)
    fmt = fake.request["response_format"]
    assert fmt["type"] == "json_schema" and fmt["json_schema"]["strict"] is True
    schema = fmt["json_schema"]["schema"]
    assert schema["additionalProperties"] is False
    assert "Clickbait" in schema["properties"]["label"]["enum"]


@pytest.mark.parametrize("content", [None, "", "   "])
def test_empty_content_raises_with_finish_reason(content):
    with pytest.raises(EmptyLLMResponseError) as exc:
        evaluate_article(ARTICLE, FakeGroq(content, finish_reason="length"))
    assert exc.value.finish_reason == "length"


def test_invalid_payload_raises_validation_error():
    with pytest.raises(ValidationError):
        evaluate_article(ARTICLE, FakeGroq(json.dumps({**VALID, "score": 9})))
