"""Export helpers and summary rendering utilities."""

from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path
import re


def checklist_to_markdown(items: list[str]) -> str:
    """Convert checklist items into Markdown bullets."""
    return "\n".join(f"- {item}" for item in items)


def parse_summary_sections(summary_text: str | None) -> dict[str, str]:
    """Parse Markdown summary sections into a mapping."""
    if not summary_text:
        return {}

    sections: dict[str, str] = {}
    current_heading: str | None = None
    current_lines: list[str] = []
    for line in summary_text.splitlines():
        if line.startswith("## "):
            if current_heading is not None:
                sections[current_heading] = "\n".join(current_lines).strip()
            current_heading = line[3:].strip()
            current_lines = []
            continue
        if current_heading is not None:
            current_lines.append(line)
    if current_heading is not None:
        sections[current_heading] = "\n".join(current_lines).strip()
    return sections


def _convert_block_to_html(block: str) -> str:
    """Convert simple Markdown-like text into HTML."""
    if not block.strip():
        return "<p>No content available.</p>"

    parts: list[str] = []
    bullet_items: list[str] = []
    for raw_line in block.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("- "):
            bullet_items.append(line[2:].strip())
            continue
        if bullet_items:
            bullet_markup = "".join(f"<li>{escape(item)}</li>" for item in bullet_items)
            parts.append(f"<ul>{bullet_markup}</ul>")
            bullet_items = []
        if line.startswith("**Evidence status:**"):
            parts.append(
                f"<p class='evidence-pill'>{escape(line.replace('**', ''))}</p>"
            )
        else:
            parts.append(f"<p>{escape(line)}</p>")
    if bullet_items:
        bullet_markup = "".join(f"<li>{escape(item)}</li>" for item in bullet_items)
        parts.append(f"<ul>{bullet_markup}</ul>")
    return "".join(parts)


def render_summary_cards_html(summary_text: str | None) -> str:
    """Render parsed summary sections as card-like HTML."""
    sections = parse_summary_sections(summary_text)
    if not sections:
        return (
            "<div class='empty-state'>Generate a structured summary to see the study cards.</div>"
        )

    cards: list[str] = []
    for heading, body in sections.items():
        cards.append(
            f"""
            <section class="summary-card">
              <h3>{escape(heading)}</h3>
              <div class="summary-card-body">{_convert_block_to_html(body)}</div>
            </section>
            """
        )
    return f"<div class='summary-grid'>{''.join(cards)}</div>"


def slugify_filename(text: str) -> str:
    """Create a filesystem-friendly slug."""
    clean = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return clean or "targetreader-session"


def export_session_markdown(
    title: str,
    source_type: str,
    reading_level: str,
    abstract: str,
    pmid: str,
    citation: str,
    summary_text: str,
    terms_text: str,
    checklist_text: str,
    study_notes_text: str,
    red_flags_text: str,
    output_dir: str = "outputs/summaries",
) -> str:
    """Write a Markdown export bundle and return its path."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = slugify_filename(title)
    file_path = output_path / f"{timestamp}-{slug}.md"

    body = f"""# TargetReader AI Export

## Metadata

- Title: {title or "Untitled"}
- Source mode: {source_type}
- Reading level: {reading_level}
- PMID: {pmid or "Not provided"}
- Citation: {citation or "Not provided"}
- Exported at: {datetime.now().isoformat(timespec="seconds")}

## Abstract

{abstract or "No abstract provided."}

## Structured Summary

{summary_text or "No summary generated."}

## Key Terms

{terms_text or "- No key terms generated."}

## Verification Checklist

{checklist_text or "- No checklist generated."}

## Study Notes

{study_notes_text or "- No study notes generated."}

## Red Flags

{red_flags_text or "- No red flags generated."}
"""
    file_path.write_text(body, encoding="utf-8")
    return str(file_path)


def write_report_context_markdown(
    title: str,
    source_type: str,
    reading_level: str,
    abstract: str,
    pmid: str,
    citation: str,
    summary_text: str,
    terms_text: str,
    checklist_text: str,
    study_notes_text: str,
    red_flags_text: str,
    output_path: str = "outputs/reports/latest_session.md",
) -> str:
    """Write the current session into a Quarto-include Markdown file."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    body = f"""## Latest Session Snapshot

### Session Metadata

- Title: {title or "Untitled"}
- Source mode: {source_type}
- Reading level: {reading_level}
- PMID: {pmid or "Not provided"}
- Citation: {citation or "Not provided"}
- Generated at: {datetime.now().isoformat(timespec="seconds")}

### Input Abstract

{abstract or "No abstract provided."}

### Structured Summary

{summary_text or "No summary generated."}

### Key Terms

{terms_text or "- No key terms generated."}

### Verification Checklist

{checklist_text or "- No verification checklist generated."}

### Study Notes

{study_notes_text or "- No study notes generated."}

### Red Flags

{red_flags_text or "- No red flags generated."}
"""
    destination.write_text(body, encoding="utf-8")
    return str(destination)


def render_report_preview_html(report_path: str | None) -> str:
    """Render a generated HTML report inside an iframe preview."""
    if not report_path:
        return (
            "<div class='empty-state'>Generate an HTML report to preview it here.</div>"
        )

    path = Path(report_path)
    if not path.exists():
        return (
            "<div class='empty-state'>The report file could not be found. Generate it again to refresh the preview.</div>"
        )

    document = path.read_text(encoding="utf-8")
    escaped = escape(document, quote=True)
    return (
        "<iframe "
        "style='width: 100%; min-height: 900px; border: 1px solid #d9c89a; border-radius: 0.75rem; background: white;' "
        f"srcdoc=\"{escaped}\"></iframe>"
    )
