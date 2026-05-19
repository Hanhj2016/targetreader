from pathlib import Path

from src.export_utils import checklist_to_markdown
from src.export_utils import (
    export_session_markdown,
    parse_summary_sections,
    render_report_preview_html,
    render_summary_cards_html,
    write_report_context_markdown,
)
from src.literature_ai import (
    build_source_helper_notes,
    build_verification_checklist,
    build_study_notes,
    detect_red_flags,
    explain_key_terms,
    EXAMPLE_LIBRARY,
    get_citation_example,
    get_example_abstract,
    get_manual_example,
    get_pmid_example,
    normalize_pmid,
    SAMPLE_TOPICS,
    summarize_scientific_abstract,
    validate_source_details,
)
from src.validation import validate_abstract
from app import ask_followup_with_history, generate_report, generate_summary


def test_validate_abstract_empty_input():
    warnings = validate_abstract("", "")
    assert "Title is empty." in warnings
    assert "Abstract is empty." in warnings


def test_summary_contains_required_headings():
    title, abstract = get_example_abstract()
    summary = summarize_scientific_abstract(title, abstract)
    assert "## Research Question" in summary
    assert "## Terms to Learn" in summary
    assert "## What to Verify Manually" in summary


def test_parse_summary_sections_extracts_headings():
    parsed = parse_summary_sections("## Research Question\nTest\n\n## Drug Target\nEGFR")
    assert parsed["Research Question"] == "Test"
    assert parsed["Drug Target"] == "EGFR"


def test_verification_checklist_is_nonempty():
    checklist = build_verification_checklist("dose-dependent response")
    assert len(checklist) >= 4
    assert "dose-dependent" in checklist_to_markdown(checklist).lower()


def test_explain_key_terms_returns_descriptions():
    summary = """## Terms to Learn
- EGFR
- Western blot
"""
    explained = explain_key_terms(summary)
    assert explained
    assert explained[0][0] == "EGFR"
    assert "growth signaling" in explained[0][1].lower()


def test_helpers_handle_missing_summary_text():
    assert explain_key_terms(None) == []
    assert build_verification_checklist(None) == []
    assert build_study_notes(None, "Simple") == "Generate a structured summary first."


def test_normalize_pmid_keeps_digits_only():
    assert normalize_pmid("PMID: 12345abc") == "12345"


def test_validate_source_details_for_pmid_mode():
    warnings = validate_source_details("PMID / PubMed Paste-Helper", "", "")
    assert any("no pmid" in warning.lower() for warning in warnings)


def test_source_helper_mentions_pmid():
    notes = build_source_helper_notes(
        "PMID / PubMed Paste-Helper", pmid="12345678"
    )
    assert "12345678" in notes
    assert "PubMed" in notes


def test_example_loaders_match_source_modes():
    manual = get_manual_example()
    pmid = get_pmid_example()
    citation = get_citation_example()
    assert manual[2] == "Manual Paste"
    assert pmid[2] == "PMID / PubMed Paste-Helper"
    assert pmid[3] == "39876543"
    assert citation[2] == "Citation + Abstract"
    assert "Journal of Fictional Target Biology" in citation[4]


def test_example_library_contains_multiple_targets():
    assert len(SAMPLE_TOPICS) >= 4
    assert "HER2 antibody in breast cancer cells" in SAMPLE_TOPICS
    assert "Beta-lactamase inhibitor in resistant bacteria" in SAMPLE_TOPICS
    assert "PD-L1 blocker in immune-responsive tumor cells" in SAMPLE_TOPICS
    assert "HER2-associated" in EXAMPLE_LIBRARY["HER2 antibody in breast cancer cells"]["abstract"]
    assert "PD-L1 blockade" in EXAMPLE_LIBRARY["PD-L1 blocker in immune-responsive tumor cells"]["abstract"]


def test_topic_specific_example_loader_changes_title():
    manual = get_manual_example("Beta-lactamase inhibitor in resistant bacteria")
    assert "beta-lactamase inhibitor" in manual[0].lower()
    pmid = get_pmid_example("HER2 antibody in breast cancer cells")
    assert pmid[3] == "39876544"
    citation = get_citation_example("PD-L1 blocker in immune-responsive tumor cells")
    assert "Immuno-Oncology" in citation[4]


def test_fallback_summary_uses_example_details():
    title, abstract = get_example_abstract()
    summary = summarize_scientific_abstract(title, abstract)
    assert "Western blot-based protein measurement." in summary
    assert "Cultured cancer cells." in summary
    assert "Evidence status" in summary


def test_study_notes_include_journal_club_questions():
    summary = "## Terms to Learn\n- EGFR\n"
    notes = build_study_notes(summary, "Undergraduate Biochemistry")
    assert "Journal Club Questions" in notes
    assert "EGFR" in notes


def test_red_flags_detect_missing_controls():
    title, abstract = get_example_abstract()
    summary = summarize_scientific_abstract(
        title,
        abstract,
        source_type="PMID / PubMed Paste-Helper",
        pmid="12345678",
    )
    flags = detect_red_flags(title, abstract, summary)
    assert any("control" in flag.lower() for flag in flags)


def test_render_summary_cards_html_contains_cards():
    html = render_summary_cards_html("## Research Question\nTest question")
    assert "summary-card" in html
    assert "Research Question" in html


def test_render_report_preview_html_handles_missing_file():
    preview = render_report_preview_html(None)
    assert "Generate an HTML report" in preview


def test_export_session_markdown_writes_file(tmp_path):
    path = export_session_markdown(
        title="EGFR test",
        source_type="Manual Paste",
        reading_level="Simple",
        abstract="Sample abstract.",
        pmid="",
        citation="",
        summary_text="## Research Question\nTest question",
        terms_text="- EGFR",
        checklist_text="- Check target",
        study_notes_text="Study notes",
        red_flags_text="- No control mentioned",
        output_dir=str(tmp_path),
    )
    export_text = Path(path).read_text(encoding="utf-8")
    assert "TargetReader AI Export" in export_text
    assert "EGFR test" in export_text


def test_write_report_context_markdown_writes_file(tmp_path):
    path = write_report_context_markdown(
        title="EGFR report",
        source_type="Manual Paste",
        reading_level="Simple",
        abstract="Sample abstract.",
        pmid="",
        citation="",
        summary_text="## Research Question\nTest question",
        terms_text="- EGFR",
        checklist_text="- Check target",
        study_notes_text="Study notes",
        red_flags_text="- No control mentioned",
        output_path=str(tmp_path / "latest_session.md"),
    )
    report_text = Path(path).read_text(encoding="utf-8")
    assert "Latest Session Snapshot" in report_text
    assert "EGFR report" in report_text


def test_generate_summary_refreshes_dependent_outputs():
    title, abstract = get_example_abstract()
    result = generate_summary(
        title,
        abstract,
        "Undergraduate Biochemistry",
        "Manual Paste",
        "",
        "",
    )
    assert "## Research Question" in result[0]
    assert "summary-card" in result[1]
    assert "EGFR" in result[3]
    assert "Check whether the drug target is correctly identified." in result[4]
    assert "Journal Club Questions" in result[5]
    assert result[8] is None
    assert "Report can be generated" in result[9]
    assert result[10] is None
    assert "Generate an HTML report" in result[11]
    assert result[12] == []
    assert result[13] == []
    assert result[14] == ""


def test_ask_followup_with_history_appends_turns():
    history, state, cleared_input = ask_followup_with_history(
        "Example title",
        "Example abstract about EGFR signaling.",
        "What is the target?",
        [],
    )
    assert len(history) == 1
    assert history[0][0] == "What is the target?"
    assert history[0][1]
    assert history == state
    assert cleared_input == ""


def test_generate_report_requires_summary():
    path, status, preview = generate_report(
        title="",
        abstract="",
        source_type="Manual Paste",
        reading_level="Simple",
        pmid="",
        citation="",
        summary_text="",
        terms_text="",
        checklist_text="",
        study_notes_text="",
        red_flags_text="",
    )
    assert path is None
    assert "Generate a structured summary first" in status
    assert "Generate an HTML report" in preview
