# TargetReader AI Development Plan

## Purpose

This guide turns the existing TargetReader documentation into a practical build plan for a beginner-friendly but polished project.

TargetReader AI should be built as:

- a Biochemistry learning project
- a Python-first workflow
- an AI-assisted literature reading tool
- a safe and verification-focused scientific app

The core rule throughout development is:

```text
Deterministic Python structure first
→ optional AI explanation second
```

---

## 1. Project Goal

Build **TargetReader AI**, a small Gradio app that helps a Biochemistry student:

- paste a paper title and abstract
- specify reading level and source mode
- optionally add PMID metadata for a PubMed abstract workflow
- optionally add citation text for citation-plus-abstract workflow
- generate a structured summary
- identify the drug target, methods, findings, and limitations
- extract terms to learn
- generate study notes
- detect red flags in abstract-only interpretation
- generate a manual verification checklist
- ask follow-up questions about the abstract

The app must clearly warn that AI output can be wrong and that important claims must be verified manually.

---

## 2. Final Deliverables

By the end of development, the project should include:

- `app.py` for the Gradio interface
- `src/literature_ai.py` for TargetReader logic
- `src/llm_helper.py` for OpenAI API access
- `src/validation.py` for abstract validation
- `data/examples/` with at least one fictional abstract example
- `notebooks/03_target_reader.ipynb` for exploration
- `report.qmd` for a polished project report
- `README.md` with setup, screenshots, and limitations
- `tests/` with light validation and formatting tests
- reading-level-aware outputs
- evidence-status labels in the summary
- study-note and red-flag views for real-world reading support
- source-helper support for manual paste, PMID, and citation workflows
- example input samples for each source workflow
- export support for saving a study session
- visible processing-state feedback during slower AI-assisted steps

---

## 3. Recommended Build Order

Use this sequence:

1. Set up environment and repo structure.
2. Create a fictional example abstract.
3. Build validation and prompt helpers.
4. Build a rule-based summary placeholder.
5. Build the first Gradio interface.
6. Add OpenAI-powered summarization behind an explicit button.
7. Add follow-up Q&A.
8. Add verification checklist and key-term extraction.
9. Add study notes, red flags, and evidence-status labels.
10. Add export and usability feedback for longer-running actions.
11. Write lightweight tests.
12. Create the Quarto report.
13. Polish visuals, screenshots, and README.
14. Optionally deploy.

This order keeps the project understandable and avoids blocking on the API too early.

---

## 4. Phase 1: Environment and Structure

### Step 1: Create or activate the Python environment

Recommended environment:

```bash
conda create -n biobridge-ai python=3.11 -y
conda activate biobridge-ai
```

### Step 2: Install core packages

```bash
pip install pandas numpy matplotlib plotly scipy statsmodels jupyter gradio biopython openai python-dotenv pytest
```

### Step 3: Create the starter project structure

Recommended structure:

```text
targetreader/
├── app.py
├── README.md
├── requirements.txt
├── environment.yml
├── report.qmd
├── .env
├── .gitignore
├── data/
│   └── examples/
├── notebooks/
│   └── 03_target_reader.ipynb
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── validation.py
│   ├── llm_helper.py
│   ├── literature_ai.py
│   └── export_utils.py
├── assets/
│   └── screenshots/
├── outputs/
│   ├── summaries/
│   └── reports/
└── tests/
```

### Step 4: Add safety files

Create `.gitignore` with at least:

```text
.env
.venv/
__pycache__/
*.pyc
.ipynb_checkpoints/
outputs/
```

---

## 5. Phase 2: Define the First Working Scope

The first usable version should support only:

- paper title input
- abstract input
- one fictional example abstract
- structured summary output
- visible AI warning

Do not start with:

- PDF parsing
- real paper ingestion
- automatic background API calls
- multi-document workflows

This keeps Version 1 stable and easy to explain.

## Enriched Scope for Real-World Use

The current enriched scope should add a more realistic student reading workflow:

- `Reading Level` selector:
  - Simple
  - Undergraduate Biochemistry
  - Research Assistant
- `Source Mode` selector:
  - Manual Paste
  - PMID / PubMed Paste-Helper
  - Citation + Abstract
- optional `PMID` field for keeping PubMed-linked notes traceable
- optional `Citation` field for keeping pasted abstracts linked to the paper record
- evidence-status labels for each summary section
- study notes for revision and journal club preparation
- red-flag detection for common abstract-reading risks

The app still uses title plus abstract as the core scientific text input. PMID and citation support are helper metadata layers that improve traceability and reading workflow without requiring online fetching.

This keeps the app grounded in real-world paper reading without yet requiring PDF parsing or automated search.

---

## 6. Phase 3: Notebook Exploration First

### Step 1: Create `notebooks/03_target_reader.ipynb`

Use the notebook to prototype:

- how an abstract is represented
- what fields the summary should contain
- how to detect weak or missing input
- how the verification checklist should look

### Step 2: Use fictional abstract data first

Start from the fictional EGFR-style abstract described in the docs.

The notebook should include:

- project motivation
- example title and abstract
- desired output schema
- prompt experiments
- limitations and verification notes

### Step 3: Freeze the output format

Use this required structure:

```markdown
## Research Question
...

## Drug Target
...

## Biological System
...

## Experimental Methods
...

## Key Findings
...

## Limitations
...

## Terms to Learn
...

## What to Verify Manually
...
```

Do not change this structure casually, because the app, tests, and report will all depend on it.

---

## 7. Phase 4: Build Core Python Modules

### Step 1: Implement `src/validation.py`

Create a function such as:

```python
def validate_abstract(title: str, abstract: str) -> list[str]:
    ...
```

Validation should check for:

- empty title
- empty abstract
- abstract too short
- very long input
- obviously low-information input

Return user-friendly warnings, not raw exceptions.

### Step 2: Implement `src/literature_ai.py`

This module should own the TargetReader-specific logic.

Recommended functions:

```python
def build_abstract_summary_prompt(title, abstract):
    ...

def summarize_scientific_abstract(title, abstract):
    ...

def extract_key_terms(summary_text):
    ...

def build_verification_checklist(summary_text):
    ...

def build_followup_prompt(title, abstract, question):
    ...

def ask_about_abstract(title, abstract, question):
    ...
```

### Step 3: Start with a rule-based placeholder

Before calling a real LLM, implement a simple fallback that:

- returns the fixed section headings
- fills missing fields with cautious placeholder text
- proves the UI and flow work end-to-end

This matches the shared guidance: make the workflow work before adding AI dependence.

### Step 4: Implement `src/llm_helper.py`

This file should be the only place that:

- loads `.env`
- reads `OPENAI_API_KEY`
- reads `OPENAI_MODEL`
- creates the OpenAI client
- makes model calls

Keep API handling out of `app.py`.

---

## 8. Phase 5: Build the First Gradio App

### Step 1: Keep `app.py` thin

`app.py` should only contain:

- Gradio layout
- components
- event wiring
- light formatting

Do not put prompt text, API key logic, or heavy summary logic in the UI file.

### Step 2: Use `gr.Blocks`

Recommended layout:

- hero title: `TargetReader AI`
- subtitle: `Understand drug target papers faster`
- warning box about AI mistakes
- example abstract button
- tabs for workflow sections

Recommended tabs:

1. Source Helper
2. Structured Summary
3. Key Terms
4. Verification Checklist
5. Study Notes
6. Red Flags
7. Ask Follow-up

### Step 3: Add explicit buttons

Use explicit actions such as:

- `Generate Source Helper Notes`
- `Generate Structured Summary`
- `Explain Key Terms`
- `Generate Verification Checklist`
- `Generate Study Notes`
- `Detect Red Flags`
- `Ask Follow-up Question`

If AI is used, do not trigger API calls automatically on text change.

### Step 4: Include visible scientific caution

The interface should clearly say:

- AI can make mistakes
- the original abstract should be checked
- inferred limitations may not be explicitly stated in the source

---

## 9. Phase 6: Add Responsible OpenAI Integration

### Step 1: Use a cautious system prompt

The summary behavior should be scientifically conservative.

The model should:

- explain clearly
- avoid overstating conclusions
- separate observations from interpretations
- include limitations
- include manual verification steps
- avoid medical advice

### Step 2: Keep API use optional

The app should still function in a limited form without an API key.

Recommended behavior:

- if API key exists, use LLM summarization
- if API key is missing, return a rule-based template or friendly warning

### Step 3: Control cost and safety

Add safeguards for:

- max abstract length
- low-cost default model
- no hard-coded API keys
- no sensitive data use

### Step 4: Keep inputs narrow

Version 1 should only send:

- title
- abstract
- optional follow-up question

Do not expand to full paper ingestion yet.

---

## 10. Phase 7: Follow-up Q&A

After structured summarization works, add a follow-up question feature.

The user should be able to ask things like:

- What is the main method?
- What does dose-dependent mean?
- What should I verify?
- What terms should I learn first?

Implementation notes:

- keep the Q&A grounded in the provided abstract
- remind the user when the answer is inferred rather than directly stated
- reuse the same caution-first prompt design

---

## 11. Phase 8: Verification and Key-Term Features

### Verification checklist

Build a checklist that prompts the student to verify:

- target identification
- assay description
- whether the finding is causal or only correlative
- whether limitations were stated or inferred

### Key terms

Extract a short beginner-friendly list of:

- assay terms
- pathway terms
- drug target terms
- experimental terms worth learning

This should reinforce the educational purpose of the app, not just summarization.

## 11A. Phase 8A: Evidence, Study Notes, and Red Flags

### Evidence labels

Each summary section should indicate whether the content is:

- directly stated in the abstract
- a likely inference
- unclear and in need of verification

This is one of the most practical safety features for real-world reading.

### Study notes

The app should generate:

- a plain-English takeaway
- exam-style facts
- journal club questions
- terms worth reviewing

### Red flags

The app should detect issues such as:

- no control mentioned
- no statistical detail mentioned
- unclear target specificity
- cautious abstract wording that could be overstated by a summary
- very short abstract with missing context risk

## 11B. Phase 8B: Source Metadata Support

Add support for realistic student workflows that still rely on pasted text:

- `Manual Paste`:
  - paste title and abstract directly
- `PMID / PubMed Paste-Helper`:
  - keep a PMID with the pasted abstract
  - verify that the pasted title and abstract match the PubMed record
- `Citation + Abstract`:
  - store the citation alongside the pasted abstract
  - verify that the citation, title, and abstract refer to the same paper

This phase improves traceability and note quality without requiring live PubMed integration.

Recommended sample inputs:

- one `Manual Paste` example
- one `PMID / PubMed Paste-Helper` example
- one `Citation + Abstract` example
- additional topic variants such as EGFR, HER2, and beta-lactamase so the app does not feel single-target only

These should exist both as repo sample files and as one-click UI loaders so the app is easy to demo and test.

---

## 12. Phase 9: Testing

Keep testing light but useful.

Recommended tests:

- `validate_abstract()` catches empty input
- short abstracts produce warnings
- summary output contains all required headings
- verification checklist returns expected bullet structure
- fallback mode works when API key is absent

The goal is not enterprise-grade coverage. The goal is to protect the beginner workflow from simple breakage.

---

## 13. Phase 10: Quarto Report

Create `report.qmd` after the app workflow is stable.

Recommended sections:

1. Overview
2. Why Scientific Papers Are Difficult
3. Responsible Use of AI
4. Example Abstract
5. Summary Output
6. Key Terms
7. Verification Checklist
8. Study Notes
9. Red Flags and Evidence Strength
10. Risks of AI Hallucination
11. Limitations
12. Future Improvements
13. What I Learned

Recommended visual/report features:

- warning callout
- tabs for original abstract vs summary
- screenshots
- workflow diagram
- code folding

Important message of the report:

> The tool is a learning aid, not a replacement for reading and verifying the original paper.

---

## 14. Phase 11: README and Portfolio Polish

The README should include:

- what TargetReader AI does
- how to install dependencies
- how to run `app.py`
- one example abstract
- screenshot of the app
- responsible AI warning
- limitations
- future improvements

Also capture screenshots of:

- home screen
- summary output
- key terms area
- verification checklist
- Quarto report page

---

## 15. Phase 12: Optional Deployment

Once local development is stable, publish:

- source code to GitHub
- Gradio app to Hugging Face Spaces
- Quarto report to GitHub Pages

Only deploy after:

- the app works locally
- the warning language is visible
- example data is included
- API key handling is private

---

## 16. Recommended Milestone Plan

### Milestone 1: Basic local prototype

Complete:

- repo structure
- fictional abstract
- validation function
- rule-based structured summary
- simple Gradio app

### Milestone 2: AI-assisted version

Complete:

- `llm_helper.py`
- OpenAI-backed summary
- follow-up Q&A
- verification checklist
- key-term extraction
- reading level and source type controls
- evidence-status labels
- study notes
- red-flag detection

### Milestone 3: Presentation-ready version

Complete:

- polished Gradio tabs
- screenshots
- `README.md`
- `report.qmd`
- lightweight tests

### Milestone 4: Shareable portfolio version

Complete:

- GitHub repo cleanup
- deployment
- final report publishing

---

## 17. Non-Goals for Version 1

Avoid these until the basic project is stable:

- PDF parsing
- full paper uploads
- citation management
- multi-paper comparison
- automatic literature search
- clinical recommendation features
- heavy backend/frontend separation

These can become later enhancements, but they are not needed for the first successful build.

---

## 18. Success Criteria

### Minimum success

- the app accepts a title and abstract
- the app returns the required structured summary
- the app shows an AI verification warning

### Good success

- the UI is polished
- key terms and checklist are useful
- the student can explain Python analysis vs AI explanation

### Excellent success

- follow-up Q&A works well
- report and README are polished
- the app is deployed and shareable

---

## 19. One-Sentence Build Strategy

Build TargetReader AI as a **modular, beginner-friendly, verification-focused Gradio app** that starts with a fictional abstract and a stable structured-summary workflow before adding optional OpenAI-powered explanation and follow-up Q&A.
