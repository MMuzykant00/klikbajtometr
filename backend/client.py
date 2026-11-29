"""Groq API client for Klikbajtometr."""

import json
from pathlib import Path

from groq import Groq
from pydantic import ValidationError

from backend.models import ArticleInput, ClickbaitScore


# Load system prompt from file
PROMPT_PATH = Path(__file__).parent / "prompts" / "system_prompt.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

# Default model — Groq free tier
DEFAULT_MODEL = "openai/gpt-oss-120b"


class EmptyLLMResponseError(Exception):
    """LLM returned no text content (e.g. reasoning used up the token limit)."""

    def __init__(self, finish_reason: str | None):
        self.finish_reason = finish_reason
        super().__init__(
            f"LLM returned empty content (finish_reason={finish_reason!r})"
        )


def evaluate_article(
    article: ArticleInput,
    client: Groq,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.0,
) -> ClickbaitScore:
    """Send article to Groq LLM and parse structured response.

    Args:
        article: Title + content to evaluate
        client: Initialized Groq client
        model: Model ID on Groq
        temperature: 0 for deterministic output

    Returns:
        ClickbaitScore — validated, structured result

    Raises:
        EmptyLLMResponseError: LLM returned no content (check finish_reason)
        ValidationError: LLM returned invalid/incomplete JSON
        json.JSONDecodeError: LLM response wasn't valid JSON
    """
    user_message = f"TYTUŁ: {article.title}\n\nTREŚĆ: {article.content}"

    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
    )

    choice = response.choices[0]
    content = choice.message.content

    # Reasoning models can spend all tokens on hidden reasoning and return
    # no content (finish_reason="length") — fail with a clear error instead
    # of an AttributeError on None.
    if not content or not content.strip():
        raise EmptyLLMResponseError(choice.finish_reason)

    raw_text = content.strip()

    # Strip markdown code fences if the model wraps JSON in them
    if raw_text.startswith("```"):
        raw_text = raw_text.split("\n", 1)[1]  # remove first line (```json)
        raw_text = raw_text.rsplit("```", 1)[0]  # remove closing ```
        raw_text = raw_text.strip()

    parsed = json.loads(raw_text)
    result = ClickbaitScore(**parsed)

    return result
