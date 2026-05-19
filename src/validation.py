"""Validation helpers for abstract inputs."""

from __future__ import annotations

from src.config import MAX_ABSTRACT_CHARS, MIN_ABSTRACT_WORDS


def validate_abstract(title: str, abstract: str) -> list[str]:
    """Return user-friendly warnings for weak abstract input."""
    warnings: list[str] = []
    clean_title = (title or "").strip()
    clean_abstract = (abstract or "").strip()

    if not clean_title:
        warnings.append("Title is empty.")
    if not clean_abstract:
        warnings.append("Abstract is empty.")
        return warnings

    word_count = len(clean_abstract.split())
    if word_count < MIN_ABSTRACT_WORDS:
        warnings.append(
            f"Abstract is short ({word_count} words). The summary may be incomplete."
        )
    if len(clean_abstract) > MAX_ABSTRACT_CHARS:
        warnings.append(
            "Abstract is very long. Consider shortening it before sending it to the AI."
        )
    if clean_abstract.lower().count("lorem") > 0:
        warnings.append("Abstract looks like placeholder text.")

    return warnings

