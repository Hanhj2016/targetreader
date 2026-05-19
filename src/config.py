"""Shared configuration values for TargetReader AI."""

from __future__ import annotations

import os

APP_TITLE = "TargetReader AI"
APP_SUBTITLE = "Understand drug target papers faster"
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
MAX_ABSTRACT_CHARS = 8000
MIN_ABSTRACT_WORDS = 40

