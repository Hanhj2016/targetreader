"""Gradio app for TargetReader AI."""

from __future__ import annotations

import gradio as gr
from pathlib import Path
import shutil
import subprocess

from src.config import APP_SUBTITLE, APP_TITLE
from src.export_utils import (
    checklist_to_markdown,
    export_session_markdown,
    render_report_preview_html,
    render_summary_cards_html,
    write_report_context_markdown,
)
from src.literature_ai import (
    ask_about_abstract,
    build_verification_checklist,
    build_source_helper_notes,
    build_study_notes,
    detect_red_flags,
    explain_key_terms,
    get_citation_example,
    get_manual_example,
    get_pmid_example,
    normalize_pmid,
    READING_LEVELS,
    SAMPLE_TOPICS,
    SOURCE_TYPES,
    summarize_scientific_abstract,
    validate_source_details,
)
from src.validation import validate_abstract


ACTION_BUTTON_LABELS = {
    "source_helper": "Generate Source Helper Notes",
    "summary": "Generate Structured Summary",
    "terms": "Explain Key Terms",
    "checklist": "Generate Verification Checklist",
    "notes": "Generate Study Notes",
    "red_flags": "Detect Red Flags",
    "followup": "Ask Follow-up Question",
    "clear_chat": "Clear Follow-up Chat",
    "export": "Export Session as Markdown",
    "report": "Generate HTML Report",
}

TAB_IDS = {
    "source_helper": "source_helper_tab",
    "summary": "summary_tab",
    "terms": "terms_tab",
    "checklist": "checklist_tab",
    "notes": "notes_tab",
    "red_flags": "red_flags_tab",
    "followup": "followup_tab",
    "export": "export_tab",
    "report": "report_tab",
}


def load_manual_example(topic: str) -> tuple[str, str, str, str, str]:
    """Load the manual-paste example."""
    return get_manual_example(topic)


def load_pmid_example(topic: str) -> tuple[str, str, str, str, str]:
    """Load the PMID example."""
    return get_pmid_example(topic)


def load_citation_example(topic: str) -> tuple[str, str, str, str, str]:
    """Load the citation example."""
    return get_citation_example(topic)


def generate_summary(
    title: str,
    abstract: str,
    reading_level: str,
    source_type: str,
    pmid: str,
    citation: str,
) -> tuple[str, str, str, str, str, str, str, str, None, str, None, str, list[dict[str, str]], list[dict[str, str]], str]:
    """Create a structured summary and surface warnings."""
    warnings = validate_abstract(title, abstract)
    warnings.extend(validate_source_details(source_type, pmid, citation))
    summary = summarize_scientific_abstract(
        title,
        abstract,
        reading_level=reading_level,
        source_type=source_type,
        pmid=pmid,
        citation=citation,
    )
    if warnings:
        warning_text = "### Input Checks\n" + "\n".join(f"- {item}" for item in warnings)
    else:
        warning_text = (
            "### Input Checks\n"
            "- No input warnings.\n"
            "- You should still verify all scientific claims against the original abstract."
        )
    terms_text = generate_terms(summary)
    checklist_text = generate_checklist(summary)
    study_notes_text = generate_study_notes(summary, reading_level)
    red_flags_text = generate_red_flags(title, abstract, summary)
    export_status_text = (
        "Summary outputs refreshed. Export is ready once you review the generated content."
    )
    report_status_text = (
        "Report can be generated from the current session when you are ready."
    )
    return (
        summary,
        render_summary_cards_html(summary),
        warning_text,
        terms_text,
        checklist_text,
        study_notes_text,
        red_flags_text,
        export_status_text,
        None,
        report_status_text,
        None,
        render_report_preview_html(None),
        [],
        [],
        "",
    )


def generate_source_helper(
    source_type: str, title: str, abstract: str, pmid: str, citation: str
) -> str:
    """Render source-specific workflow guidance."""
    normalized_pmid = normalize_pmid(pmid)
    return build_source_helper_notes(
        source_type=source_type,
        title=title,
        abstract=abstract,
        pmid=normalized_pmid,
        citation=citation,
    )


def generate_terms(summary_text: str) -> str:
    """Render extracted terms as Markdown."""
    explained_terms = explain_key_terms(summary_text)
    if not explained_terms:
        return "- Generate a structured summary first."
    return "\n\n".join(
        f"**{term}**\n{explanation}" for term, explanation in explained_terms
    )


def generate_checklist(summary_text: str) -> str:
    """Render a verification checklist as Markdown."""
    if not summary_text or not summary_text.strip():
        return "- Generate a structured summary first."
    return checklist_to_markdown(build_verification_checklist(summary_text))


def generate_study_notes(summary_text: str, reading_level: str) -> str:
    """Render study notes for the chosen audience."""
    if not summary_text or not summary_text.strip():
        return "- Generate a structured summary first."
    return build_study_notes(summary_text, reading_level)


def generate_red_flags(title: str, abstract: str, summary_text: str) -> str:
    """Render heuristic red flags."""
    if not summary_text or not summary_text.strip():
        return "- Generate a structured summary first."
    return checklist_to_markdown(detect_red_flags(title, abstract, summary_text))


def export_session(
    title: str,
    abstract: str,
    source_type: str,
    reading_level: str,
    pmid: str,
    citation: str,
    summary_text: str,
    terms_text: str,
    checklist_text: str,
    study_notes_text: str,
    red_flags_text: str,
) -> tuple[str, str]:
    """Export the current session to Markdown."""
    if not summary_text or not summary_text.strip():
        return "", "Generate a structured summary first before exporting."

    export_path = export_session_markdown(
        title=title,
        source_type=source_type,
        reading_level=reading_level,
        abstract=abstract,
        pmid=pmid,
        citation=citation,
        summary_text=summary_text,
        terms_text=terms_text,
        checklist_text=checklist_text,
        study_notes_text=study_notes_text,
        red_flags_text=red_flags_text,
    )
    return export_path, f"Export ready: `{export_path}`"


def generate_report(
    title: str,
    abstract: str,
    source_type: str,
    reading_level: str,
    pmid: str,
    citation: str,
    summary_text: str,
    terms_text: str,
    checklist_text: str,
    study_notes_text: str,
    red_flags_text: str,
) -> tuple[str | None, str, str]:
    """Generate a Quarto HTML report from the current session."""
    if not summary_text or not summary_text.strip():
        return (
            None,
            "Generate a structured summary first before creating a report.",
            render_report_preview_html(None),
        )

    write_report_context_markdown(
        title=title,
        source_type=source_type,
        reading_level=reading_level,
        abstract=abstract,
        pmid=pmid,
        citation=citation,
        summary_text=summary_text,
        terms_text=terms_text,
        checklist_text=checklist_text,
        study_notes_text=study_notes_text,
        red_flags_text=red_flags_text,
    )

    if shutil.which("quarto") is None:
        return (
            None,
            "Quarto is not installed or not on PATH in this environment.",
            render_report_preview_html(None),
        )

    project_root = Path.cwd()
    report_output_dir = project_root / "outputs" / "reports"
    report_output_dir.mkdir(parents=True, exist_ok=True)
    rendered_report = project_root / "report.html"
    latest_report = report_output_dir / "targetreader-report.html"

    try:
        subprocess.run(
            ["quarto", "render", "report.qmd"],
            cwd=project_root,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as error:
        stderr = error.stderr.strip() or error.stdout.strip() or "Unknown Quarto render error."
        return (
            None,
            f"Report generation failed: {stderr}",
            render_report_preview_html(None),
        )

    if not rendered_report.exists():
        return (
            None,
            "Quarto finished, but `report.html` was not created.",
            render_report_preview_html(None),
        )

    shutil.copy2(rendered_report, latest_report)
    latest_report_str = str(latest_report)
    return (
        latest_report_str,
        f"Report ready: `{latest_report}`",
        render_report_preview_html(latest_report_str),
    )


def ask_followup_with_history(
    title: str,
    abstract: str,
    question: str,
    history: list[tuple[str, str]] | None,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]], str]:
    """Append a follow-up exchange to persistent chat history."""
    clean_question = (question or "").strip()
    existing_history = list(history or [])
    if not clean_question:
        return existing_history, existing_history, ""

    answer = ask_about_abstract(title, abstract, clean_question)
    updated_history = existing_history + [(clean_question, answer)]
    return updated_history, updated_history, ""


def clear_followup_history() -> tuple[list[tuple[str, str]], list[tuple[str, str]], str]:
    """Reset follow-up chat history and input."""
    return [], [], ""


def render_status(message: str, state: str = "idle") -> str:
    """Render a styled status box."""
    state_class = "busy" if state == "busy" else "idle"
    icon = "⏳" if state == "busy" else "✓"
    return (
        f"<div class='status-box {state_class}'>"
        f"<span class='status-icon'>{icon}</span>"
        f"<div><strong>Processing Status</strong><br>{message}</div>"
        f"</div>"
    )


def render_next_step(message: str) -> str:
    """Render a lightweight workflow guidance box."""
    return (
        "<div class='next-step-box'>"
        "<strong>Suggested Next Step</strong><br>"
        f"{message}"
        "</div>"
    )


def set_action_state(is_busy: bool) -> tuple[gr.update, ...]:
    """Enable or disable all action buttons together."""
    suffix = "..." if is_busy else ""
    labels = ACTION_BUTTON_LABELS
    return (
        gr.update(interactive=not is_busy, value=f"{labels['source_helper']}{suffix}"),
        gr.update(interactive=not is_busy, value=f"{labels['summary']}{suffix}"),
        gr.update(interactive=not is_busy, value=f"{labels['terms']}{suffix}"),
        gr.update(interactive=not is_busy, value=f"{labels['checklist']}{suffix}"),
        gr.update(interactive=not is_busy, value=f"{labels['notes']}{suffix}"),
        gr.update(interactive=not is_busy, value=f"{labels['red_flags']}{suffix}"),
        gr.update(interactive=not is_busy, value=f"{labels['followup']}{suffix}"),
        gr.update(interactive=not is_busy, value=f"{labels['clear_chat']}{suffix}"),
        gr.update(interactive=not is_busy, value=f"{labels['export']}{suffix}"),
        gr.update(interactive=not is_busy, value=f"{labels['report']}{suffix}"),
    )


def begin_action(message: str) -> tuple[str, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update]:
    """Show busy status and disable action buttons."""
    return (render_status(message, state="busy"), *set_action_state(True))


def finish_action(message: str) -> tuple[str, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update]:
    """Show idle-ready status and re-enable action buttons."""
    return (render_status(message, state="idle"), *set_action_state(False))


def finish_action_with_guidance(message: str, next_step: str, selected_tab: str) -> tuple[str, str, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update]:
    """Restore buttons, update workflow hint, and optionally focus a tab."""
    return (
        render_status(message, state="idle"),
        render_next_step(next_step),
        gr.update(selected=selected_tab),
        *set_action_state(False),
    )


def after_example_load(source_mode: str) -> tuple[str, gr.update]:
    """Guide the user after loading an example workflow."""
    return (
        render_next_step(
            f"Example loaded for {source_mode}. Review the input, then generate source helper notes or go straight to the structured summary."
        ),
        gr.update(selected=TAB_IDS["source_helper"]),
    )


with gr.Blocks(title=APP_TITLE) as demo:
    gr.HTML(
        """
        <style>
          .status-box {
            display: flex;
            gap: 0.75rem;
            align-items: center;
            border-radius: 1rem;
            padding: 0.85rem 1rem;
            margin: 0.5rem 0 1rem 0;
            border: 1px solid #d9c89a;
            background: #fff9e8;
          }
          .status-box.busy {
            background: linear-gradient(90deg, #fff4db 0%, #fff8ee 100%);
          }
          .status-box.idle {
            background: linear-gradient(90deg, #f7f6ee 0%, #fffdf7 100%);
          }
          .status-icon {
            font-size: 1.2rem;
            min-width: 1.5rem;
            text-align: center;
            animation: pulse 1.1s ease-in-out infinite;
          }
          .status-box.idle .status-icon {
            animation: none;
          }
          @keyframes pulse {
            0% { opacity: 0.35; transform: scale(0.95); }
            50% { opacity: 1; transform: scale(1.05); }
            100% { opacity: 0.35; transform: scale(0.95); }
          }
          .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 1rem;
            margin-top: 0.5rem;
          }
          .next-step-box {
            border-radius: 1rem;
            border: 1px solid #cfe0c1;
            background: linear-gradient(90deg, #f4fbef 0%, #fbfff8 100%);
            padding: 0.85rem 1rem;
            margin-bottom: 1rem;
            color: #2d4a2f;
          }
          .summary-card {
            background: linear-gradient(180deg, #fffdf7 0%, #fff7e6 100%);
            border: 1px solid #ead7a6;
            border-radius: 1rem;
            padding: 1rem;
            box-shadow: 0 10px 25px rgba(53, 44, 18, 0.06);
          }
          .summary-card h3 {
            margin: 0 0 0.75rem 0;
            font-size: 1rem;
          }
          .summary-card p {
            margin: 0 0 0.6rem 0;
            line-height: 1.45;
          }
          .summary-card ul {
            margin: 0.4rem 0 0 1rem;
            padding: 0;
          }
          .evidence-pill {
            display: inline-block;
            background: #f6e3a4;
            border-radius: 999px;
            padding: 0.2rem 0.55rem;
            font-size: 0.85rem;
            font-weight: 600;
          }
          .empty-state {
            border: 1px dashed #d4c7a1;
            border-radius: 1rem;
            padding: 1rem;
            color: #6f654c;
            background: #fffdf8;
          }
        </style>
        """
    )
    gr.Markdown(f"# {APP_TITLE}\n\n**{APP_SUBTITLE}**")
    gr.Markdown(
        """
        <div style="padding: 0.85rem 1rem; border-radius: 0.75rem; background: #fff4db; border: 1px solid #f0c36d;">
          <strong>AI Caution</strong><br>
          AI can make mistakes. Always verify important scientific claims against the original abstract.
        </div>
        """
    )

    with gr.Row():
        title_input = gr.Textbox(label="Paper Title", lines=2)
        manual_example_button = gr.Button("Load Manual Example")
        pmid_example_button = gr.Button("Load PMID Example")
        citation_example_button = gr.Button("Load Citation Example")

    example_topic_input = gr.Dropdown(
        choices=SAMPLE_TOPICS,
        value=SAMPLE_TOPICS[0],
        label="Example Topic",
    )

    with gr.Row():
        reading_level_input = gr.Dropdown(
            choices=READING_LEVELS,
            value="Undergraduate Biochemistry",
            label="Reading Level",
        )
        source_type_input = gr.Dropdown(
            choices=SOURCE_TYPES,
            value="Manual Paste",
            label="Abstract Source",
        )

    with gr.Row():
        pmid_input = gr.Textbox(
            label="PMID",
            lines=1,
            placeholder="Optional unless using PMID / PubMed Paste-Helper",
        )
        citation_input = gr.Textbox(
            label="Citation",
            lines=2,
            placeholder="Optional unless using Citation + Abstract",
        )

    abstract_input = gr.Textbox(label="Abstract", lines=12)
    followup_history_state = gr.State([])
    status_output = gr.HTML(
        value=render_status("Ready for input.", state="idle"),
        label="Processing Status",
    )
    next_step_output = gr.HTML(
        value=render_next_step("Choose a source mode, paste an abstract, then generate a structured summary."),
        label="Suggested Next Step",
    )

    with gr.Tabs(selected=TAB_IDS["summary"]) as main_tabs:
        with gr.Tab("Source Helper", id=TAB_IDS["source_helper"]):
            source_helper_button = gr.Button(ACTION_BUTTON_LABELS["source_helper"])
            source_helper_output = gr.Markdown(label="Source Helper")

        with gr.Tab("Structured Summary", id=TAB_IDS["summary"]):
            summary_button = gr.Button(ACTION_BUTTON_LABELS["summary"])
            summary_cards_output = gr.HTML(label="Structured Summary Cards")
            with gr.Accordion("Raw Structured Summary", open=False):
                summary_output = gr.Markdown(label="Structured Summary")
            warning_output = gr.Markdown(label="Input Warnings")

        with gr.Tab("Key Terms", id=TAB_IDS["terms"]):
            terms_button = gr.Button(ACTION_BUTTON_LABELS["terms"])
            terms_output = gr.Markdown(label="Key Terms")

        with gr.Tab("Verification Checklist", id=TAB_IDS["checklist"]):
            checklist_button = gr.Button(ACTION_BUTTON_LABELS["checklist"])
            checklist_output = gr.Markdown(label="Verification Checklist")

        with gr.Tab("Study Notes", id=TAB_IDS["notes"]):
            notes_button = gr.Button(ACTION_BUTTON_LABELS["notes"])
            notes_output = gr.Markdown(label="Study Notes")

        with gr.Tab("Red Flags", id=TAB_IDS["red_flags"]):
            red_flags_button = gr.Button(ACTION_BUTTON_LABELS["red_flags"])
            red_flags_output = gr.Markdown(label="Red Flags")

        with gr.Tab("Ask Follow-up", id=TAB_IDS["followup"]):
            followup_chatbot = gr.Chatbot(
                label="Follow-up Discussion",
                value=[],
            )
            question_input = gr.Textbox(label="Follow-up Question", lines=3)
            with gr.Row():
                ask_button = gr.Button(ACTION_BUTTON_LABELS["followup"])
                clear_chat_button = gr.Button(ACTION_BUTTON_LABELS["clear_chat"])

        with gr.Tab("Export", id=TAB_IDS["export"]):
            export_button = gr.Button(ACTION_BUTTON_LABELS["export"])
            export_status_output = gr.Markdown(label="Export Status")
            export_file_output = gr.File(label="Download Export")

        with gr.Tab("Report", id=TAB_IDS["report"]):
            report_button = gr.Button(ACTION_BUTTON_LABELS["report"])
            report_status_output = gr.Markdown(label="Report Status")
            report_file_output = gr.File(label="Download HTML Report")
            report_preview_output = gr.HTML(
                value=render_report_preview_html(None),
                label="Report Preview",
            )

    manual_example_button.click(
        load_manual_example,
        inputs=[example_topic_input],
        outputs=[title_input, abstract_input, source_type_input, pmid_input, citation_input],
    ).then(
        lambda: after_example_load("Manual Paste"),
        outputs=[next_step_output, main_tabs],
    )
    pmid_example_button.click(
        load_pmid_example,
        inputs=[example_topic_input],
        outputs=[title_input, abstract_input, source_type_input, pmid_input, citation_input],
    ).then(
        lambda: after_example_load("PMID / PubMed Paste-Helper"),
        outputs=[next_step_output, main_tabs],
    )
    citation_example_button.click(
        load_citation_example,
        inputs=[example_topic_input],
        outputs=[title_input, abstract_input, source_type_input, pmid_input, citation_input],
    ).then(
        lambda: after_example_load("Citation + Abstract"),
        outputs=[next_step_output, main_tabs],
    )
    source_helper_button.click(
        lambda: begin_action("Preparing source-specific guidance..."),
        outputs=[
            status_output,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
        queue=False,
        show_progress="hidden",
    ).then(
        generate_source_helper,
        inputs=[source_type_input, title_input, abstract_input, pmid_input, citation_input],
        outputs=[source_helper_output],
    ).then(
        lambda: finish_action_with_guidance(
            "Source helper notes ready.",
            "Review the source notes, then generate a structured summary.",
            TAB_IDS["source_helper"],
        ),
        outputs=[
            status_output,
            next_step_output,
            main_tabs,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
    )
    summary_button.click(
        lambda: begin_action("Analyzing abstract and building summary cards..."),
        outputs=[
            status_output,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
        queue=False,
        show_progress="hidden",
    ).then(
        generate_summary,
        inputs=[
            title_input,
            abstract_input,
            reading_level_input,
            source_type_input,
            pmid_input,
            citation_input,
        ],
        outputs=[
            summary_output,
            summary_cards_output,
            warning_output,
            terms_output,
            checklist_output,
            notes_output,
            red_flags_output,
            export_status_output,
            export_file_output,
            report_status_output,
            report_file_output,
            report_preview_output,
            followup_chatbot,
            followup_history_state,
            question_input,
        ],
        show_progress="full",
    ).then(
        lambda: finish_action_with_guidance(
            "Summary ready.",
            "Review the study cards here, then open Study Notes or Red Flags for guided interpretation.",
            TAB_IDS["summary"],
        ),
        outputs=[
            status_output,
            next_step_output,
            main_tabs,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
    )
    terms_button.click(generate_terms, inputs=[summary_output], outputs=[terms_output])
    checklist_button.click(
        generate_checklist, inputs=[summary_output], outputs=[checklist_output]
    )
    notes_button.click(
        generate_study_notes,
        inputs=[summary_output, reading_level_input],
        outputs=[notes_output],
    )
    red_flags_button.click(
        generate_red_flags,
        inputs=[title_input, abstract_input, summary_output],
        outputs=[red_flags_output],
    )
    ask_button.click(
        lambda: begin_action("Sending follow-up question to the reader..."),
        outputs=[
            status_output,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
        queue=False,
        show_progress="hidden",
    ).then(
        ask_followup_with_history,
        inputs=[title_input, abstract_input, question_input, followup_history_state],
        outputs=[followup_chatbot, followup_history_state, question_input],
        show_progress="full",
    ).then(
        lambda: finish_action_with_guidance(
            "Follow-up answer ready.",
            "If the answer is useful, export the session or review the checklist before moving on.",
            TAB_IDS["followup"],
        ),
        outputs=[
            status_output,
            next_step_output,
            main_tabs,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
    )
    clear_chat_button.click(
        clear_followup_history,
        outputs=[followup_chatbot, followup_history_state, question_input],
    ).then(
        lambda: render_next_step(
            "Follow-up chat cleared. Ask a new question about the current abstract whenever you're ready."
        ),
        outputs=[next_step_output],
    )
    export_button.click(
        lambda: begin_action("Preparing export bundle..."),
        outputs=[
            status_output,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
        queue=False,
        show_progress="hidden",
    ).then(
        export_session,
        inputs=[
            title_input,
            abstract_input,
            source_type_input,
            reading_level_input,
            pmid_input,
            citation_input,
            summary_output,
            terms_output,
            checklist_output,
            notes_output,
            red_flags_output,
        ],
        outputs=[export_file_output, export_status_output],
    ).then(
        lambda: finish_action_with_guidance(
            "Export step complete.",
            "Open the downloaded Markdown bundle or return to the summary to continue reading.",
            TAB_IDS["export"],
        ),
        outputs=[
            status_output,
            next_step_output,
            main_tabs,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
    )
    report_button.click(
        lambda: begin_action("Rendering the Quarto HTML report from the current session..."),
        outputs=[
            status_output,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
        queue=False,
        show_progress="hidden",
    ).then(
        generate_report,
        inputs=[
            title_input,
            abstract_input,
            source_type_input,
            reading_level_input,
            pmid_input,
            citation_input,
            summary_output,
            terms_output,
            checklist_output,
            notes_output,
            red_flags_output,
        ],
        outputs=[report_file_output, report_status_output, report_preview_output],
        show_progress="full",
    ).then(
        lambda: finish_action_with_guidance(
            "Report generation complete.",
            "Download the HTML report or return to the summary to continue editing the session.",
            TAB_IDS["report"],
        ),
        outputs=[
            status_output,
            next_step_output,
            main_tabs,
            source_helper_button,
            summary_button,
            terms_button,
            checklist_button,
            notes_button,
            red_flags_button,
            ask_button,
            clear_chat_button,
            export_button,
            report_button,
        ],
    )


if __name__ == "__main__":
    demo.launch()
