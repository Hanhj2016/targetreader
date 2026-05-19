# TargetReader AI

TargetReader AI is a beginner-friendly Gradio app for summarizing drug target abstracts into a structured study format for Biochemistry students.

## What It Does

- accepts a paper title and abstract
- supports `Manual Paste`, `PMID / PubMed Paste-Helper`, and `Citation + Abstract` workflows
- generates a structured summary
- renders the summary as cleaner study cards
- adds evidence-status labels to summary sections
- extracts key terms
- creates a manual verification checklist
- generates study notes
- detects red flags in abstract-only interpretation
- exports the current session as Markdown
- supports follow-up questions when an OpenAI API key is configured

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

## Responsible AI Warning

AI output may be incomplete, inferred, or wrong. Always verify important scientific claims against the original abstract.

## Current Scope

Version 1 is focused on fictional or pasted abstracts. It does not yet support PDF parsing, multi-paper comparison, or automatic literature search.

## Real-World Reading Features

- `Reading Level` selector for simpler or more advanced explanations
- `Abstract Source` selector for fictional examples, manual paste, PubMed-style abstracts, or class notes
- optional `PMID` metadata field for PubMed-linked note keeping
- optional `Citation` field for citation-plus-abstract workflows
- evidence-aware summary sections
- red-flag detection for common paper-reading risks
- study-note generation for revision and journal club prep

## Input Model

The core scientific input is still:

- paper title
- abstract text

The app can also store helper metadata:

- PMID for PubMed-style pasted abstracts
- citation text for citation-plus-abstract workflows

## Included Example Inputs

- `data/examples/example_manual_paste.md`
- `data/examples/example_pmid_helper.md`
- `data/examples/example_citation_abstract.md`

The UI also includes one-click buttons to load example inputs for all three source modes.

Current example topics include:

- EGFR inhibitor in cancer cells
- HER2 antibody in breast cancer cells
- beta-lactamase inhibitor in resistant bacteria
- PD-L1 blocker in immune-responsive tumor cells

## Usability Features

- visible processing-status messages during slower steps
- built-in Gradio progress indication for summary and follow-up generation
- export tab for downloading a Markdown study bundle

## Report

The repo also includes [report.qmd](/home/scott/workspace/targetreader/report.qmd), a more presentation-ready Quarto report draft that explains the workflow, example topics, safety model, and future directions.

## Project Layout

- `app.py`: Gradio UI
- `src/literature_ai.py`: summary, terms, and follow-up logic
- `src/llm_helper.py`: OpenAI API integration
- `src/validation.py`: abstract validation
- `report.qmd`: presentation report scaffold
- `tests/`: lightweight sanity tests
