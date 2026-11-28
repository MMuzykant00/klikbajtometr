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

    raw_text = response.choices[0].message.content.strip()

    # Strip markdown code fences if the model wraps JSON in them
    if raw_text.startswith("```"):
        raw_text = raw_text.split("\n", 1)[1]  # remove first line (```json)
        raw_text = raw_text.rsplit("```", 1)[0]  # remove closing ```
        raw_text = raw_text.strip()

    parsed = json.loads(raw_text)
    result = ClickbaitScore(**parsed)

    return result
