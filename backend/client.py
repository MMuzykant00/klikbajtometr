"""Groq API client for Klikbajtometr."""

from pathlib import Path

from groq import Groq

from backend.models import LABEL_MAP, ArticleInput, ClickbaitScore


# Load system prompt from file
PROMPT_PATH = Path(__file__).parent / "prompts" / "system_prompt.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

# Default model — Groq free tier
DEFAULT_MODEL = "openai/gpt-oss-120b"


def build_response_schema() -> dict:
    """JSON Schema sent to Groq for structured output.

    Generated from the Pydantic model, so prompt-side and code-side
    schemas can't drift apart. Strict mode needs additionalProperties=false;
    the label enum stops the model from inventing labels.
    """
    schema = ClickbaitScore.model_json_schema()
    schema["additionalProperties"] = False
    schema["properties"]["label"]["enum"] = list(LABEL_MAP.values())
    return schema


RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "clickbait_score",
        "strict": True,
        "schema": build_response_schema(),
    },
}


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
        ValidationError: response doesn't match ClickbaitScore (kept as a
            safety net — strict mode should already prevent this)
    """
    user_message = f"TYTUŁ: {article.title}\n\nTREŚĆ: {article.content}"

    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        response_format=RESPONSE_FORMAT,
    )

    choice = response.choices[0]
    content = choice.message.content

    # Reasoning models can spend all tokens on hidden reasoning and return
    # no content (finish_reason="length") — fail with a clear error instead
    # of an AttributeError on None.
    if not content or not content.strip():
        raise EmptyLLMResponseError(choice.finish_reason)

    return ClickbaitScore.model_validate_json(content)
