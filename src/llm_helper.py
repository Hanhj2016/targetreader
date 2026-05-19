"""OpenAI client helpers for optional AI features."""

from __future__ import annotations

import os

from src.config import DEFAULT_MODEL

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - handled at runtime for setup flexibility
    def load_dotenv() -> bool:
        return False

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - handled at runtime for setup flexibility
    OpenAI = None  # type: ignore[assignment]

load_dotenv()

SYSTEM_PROMPT = """You are an AI assistant helping a third-year undergraduate Biochemistry student.
Explain scientific results clearly and cautiously.
Do not overstate conclusions.
Separate observations from interpretations.
Always include limitations and what to verify manually.
Do not give clinical or medical advice.
"""


def has_openai_api_key() -> bool:
    """Return whether an API key is available."""
    return bool(os.getenv("OPENAI_API_KEY"))


def get_openai_client():
    """Create an OpenAI client or raise a helpful error."""
    if OpenAI is None:
        raise RuntimeError(
            "The openai package is not installed. Run `pip install -r requirements.txt`."
        )

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Copy `.env.example` to `.env` and add your key."
        )
    return OpenAI(api_key=api_key)


def call_llm(user_prompt: str, system_prompt: str = SYSTEM_PROMPT, model: str | None = None) -> str:
    """Call the OpenAI Responses API and return plain text."""
    client = get_openai_client()
    selected_model = model or DEFAULT_MODEL
    response = client.responses.create(
        model=selected_model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
    )
    return response.output_text.strip()
