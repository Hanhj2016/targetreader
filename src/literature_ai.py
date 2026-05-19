"""TargetReader AI literature processing logic."""

from __future__ import annotations

import re
from textwrap import dedent

from src.llm_helper import call_llm, has_openai_api_key
from src.validation import validate_abstract

SUMMARY_SECTIONS = [
    "Research Question",
    "Drug Target",
    "Biological System",
    "Experimental Methods",
    "Key Findings",
    "Limitations",
    "Terms to Learn",
    "What to Verify Manually",
]

READING_LEVELS = [
    "Simple",
    "Undergraduate Biochemistry",
    "Research Assistant",
]

SOURCE_TYPES = [
    "Manual Paste",
    "PMID / PubMed Paste-Helper",
    "Citation + Abstract",
]

SAMPLE_TOPICS = [
    "EGFR inhibitor in cancer cells",
    "HER2 antibody in breast cancer cells",
    "Beta-lactamase inhibitor in resistant bacteria",
    "PD-L1 blocker in immune-responsive tumor cells",
]

EXAMPLE_LIBRARY = {
    "EGFR inhibitor in cancer cells": {
        "title": "A small-molecule inhibitor reduces EGFR signaling in cancer cells",
        "abstract": (
            "This fictional study examined the effect of Compound X on EGFR-mediated "
            "signaling in cultured epithelial cancer cells. Cells were treated with "
            "increasing concentrations of Compound X, and phosphorylation of downstream "
            "signaling proteins was measured using a western blot-based assay. The "
            "compound reduced pathway activation in a dose-dependent manner and decreased "
            "cell proliferation at higher concentrations. These findings suggest that "
            "Compound X may inhibit EGFR-dependent signaling. However, additional studies "
            "would be required to evaluate target specificity, off-target toxicity, and "
            "whether the observed effects occur in other cell types."
        ),
        "pmid": "39876543",
        "citation": (
            "Fictional Author A, Fictional Author B. A small-molecule inhibitor reduces "
            "EGFR signaling in cancer cells. Journal of Fictional Target Biology. "
            "2026;12(3):101-108."
        ),
    },
    "HER2 antibody in breast cancer cells": {
        "title": "An experimental antibody reduces HER2-associated signaling in breast cancer cells",
        "abstract": (
            "This fictional study evaluated Antibody Z in HER2-positive breast cancer "
            "cells to examine whether receptor-linked growth signaling could be reduced. "
            "Cells were exposed to increasing doses of Antibody Z, and downstream "
            "phosphorylation markers were measured using an immunoblot assay alongside a "
            "cell viability readout. Treatment was associated with reduced HER2-pathway "
            "activity and lower viability at higher doses. The findings suggest that "
            "Antibody Z may weaken HER2-associated growth signaling in this model. "
            "However, the abstract does not establish whether the effect is specific to "
            "HER2-positive cells or whether longer-term resistance mechanisms would emerge."
        ),
        "pmid": "39876544",
        "citation": (
            "Fictional Author C, Fictional Author D. An experimental antibody reduces "
            "HER2-associated signaling in breast cancer cells. International Journal of "
            "Fictional Oncology Studies. 2026;8(2):55-63."
        ),
    },
    "Beta-lactamase inhibitor in resistant bacteria": {
        "title": "A beta-lactamase inhibitor restores antibiotic sensitivity in resistant bacteria",
        "abstract": (
            "This fictional study investigated Compound B in beta-lactamase-producing "
            "bacterial isolates to determine whether antibiotic sensitivity could be "
            "partially restored. Bacterial cultures were treated with a beta-lactam "
            "antibiotic alone or together with increasing concentrations of Compound B, "
            "and growth inhibition was assessed using a microdilution-based assay. The "
            "combination condition showed stronger growth suppression than antibiotic "
            "alone, with a dose-dependent improvement in inhibition. These findings "
            "suggest that Compound B may reduce beta-lactamase-associated resistance. "
            "However, additional experiments would be needed to confirm the mechanism and "
            "to test whether the effect extends across multiple resistant strains."
        ),
        "pmid": "39876545",
        "citation": (
            "Fictional Author E, Fictional Author F. A beta-lactamase inhibitor restores "
            "antibiotic sensitivity in resistant bacteria. Fictional Microbial Therapeutics. "
            "2026;5(4):201-209."
        ),
    },
    "PD-L1 blocker in immune-responsive tumor cells": {
        "title": "A PD-L1 blocking antibody enhances immune-responsive signaling in tumor cell co-culture",
        "abstract": (
            "This fictional study examined whether Antibody P could alter PD-L1-linked "
            "immune suppression in a tumor cell and activated T-cell co-culture system. "
            "Tumor cells expressing PD-L1 were incubated with increasing concentrations "
            "of Antibody P, and cytokine release together with tumor-cell viability was "
            "measured using an ELISA-based assay and a viability readout. Treatment was "
            "associated with increased interferon-gamma release and a modest reduction in "
            "tumor-cell survival in the co-culture condition. These findings suggest that "
            "PD-L1 blockade may partially restore immune-responsive activity in this "
            "model. However, the abstract does not clarify whether the effect depends on "
            "direct PD-L1 inhibition, altered T-cell activation state, or other features "
            "of the co-culture system."
        ),
        "pmid": "39876546",
        "citation": (
            "Fictional Author G, Fictional Author H. A PD-L1 blocking antibody enhances "
            "immune-responsive signaling in tumor cell co-culture. Fictional Journal of "
            "Immuno-Oncology Models. 2026;4(1):11-20."
        ),
    },
}

TERM_EXPLANATIONS = {
    "egfr": "A cell-surface receptor involved in growth signaling. Papers often study whether blocking EGFR reduces abnormal cell growth.",
    "her2": "A receptor tyrosine kinase linked to growth signaling, especially in some cancers.",
    "beta-lactamase": "An enzyme that can break down beta-lactam antibiotics, making bacteria harder to treat.",
    "phosphorylation": "The addition of a phosphate group to a protein. It is often used as a readout of signaling pathway activity.",
    "western blot": "A lab method used to detect specific proteins or protein modifications in a sample.",
    "dose-dependent response": "A pattern where the effect changes as the treatment concentration increases or decreases.",
    "cell proliferation": "An increase in cell number caused by cell growth and division.",
    "inhibitor": "A molecule that reduces the activity of a target such as an enzyme or receptor.",
    "signaling": "Communication inside or between cells that controls biological responses.",
    "assay": "An experimental test used to measure a biological effect or activity.",
    "her2-positive": "Describes cells with high HER2 receptor expression, which can influence growth signaling and therapy response.",
    "cell viability": "A measurement of how many cells remain alive after treatment.",
    "microdilution": "A lab method often used to test how bacterial growth changes across different drug concentrations.",
    "antibiotic sensitivity": "How strongly bacterial growth is inhibited by an antibiotic treatment.",
    "pd-l1": "A ligand that can suppress T-cell activity. Blocking PD-L1 can help restore anti-tumor immune responses in some settings.",
    "elisa": "A plate-based assay commonly used to measure proteins such as cytokines in a sample.",
    "interferon-gamma": "An immune signaling molecule often used as a marker of T-cell activation.",
    "co-culture": "An experimental setup where two or more cell types are grown together to study their interactions.",
}


def build_abstract_summary_prompt(title: str, abstract: str) -> str:
    """Build the structured-summary prompt for the model."""
    return dedent(
        f"""
        Read the scientific abstract below and summarize it for an undergraduate
        Biochemistry student. Use cautious language. If a detail is not directly
        stated in the abstract, say that it is inferred.

        Return Markdown using exactly these section headings:
        ## Research Question
        ## Drug Target
        ## Biological System
        ## Experimental Methods
        ## Key Findings
        ## Limitations
        ## Terms to Learn
        ## What to Verify Manually

        Title: {title}

        Abstract:
        {abstract}
        """
    ).strip()


def build_contextual_summary_prompt(
    title: str,
    abstract: str,
    reading_level: str,
    source_type: str,
    pmid: str = "",
    citation: str = "",
) -> str:
    """Build a summary prompt with real-world reading context."""
    source_context = build_source_context(source_type, pmid, citation)
    return dedent(
        f"""
        Read the scientific text below and summarize it for a {reading_level} audience.
        The source type is: {source_type}.
        {source_context}

        Use cautious scientific language.
        If a detail is not directly stated, mark it as an inference.
        For each section, include a short evidence label using one of:
        - Directly stated in abstract
        - Likely inference
        - Unclear / needs verification

        Return Markdown using exactly these section headings:
        ## Research Question
        ## Drug Target
        ## Biological System
        ## Experimental Methods
        ## Key Findings
        ## Limitations
        ## Terms to Learn
        ## What to Verify Manually

        Title: {title}

        Abstract:
        {abstract}
        """
    ).strip()


def build_followup_prompt(title: str, abstract: str, question: str) -> str:
    """Build a grounded follow-up prompt."""
    return dedent(
        f"""
        Answer the student's question using only the title and abstract below.
        If the answer is inferred rather than explicit, say so clearly.
        Keep the answer concise and beginner-friendly.

        Title: {title}

        Abstract:
        {abstract}

        Question:
        {question}
        """
    ).strip()


def normalize_pmid(pmid: str) -> str:
    """Keep only digits from a PMID-like input."""
    return "".join(character for character in (pmid or "") if character.isdigit())


def build_source_context(source_type: str, pmid: str = "", citation: str = "") -> str:
    """Build source metadata text for prompts and notes."""
    details: list[str] = []
    clean_pmid = normalize_pmid(pmid)
    clean_citation = (citation or "").strip()
    if source_type == "PMID / PubMed Paste-Helper" and clean_pmid:
        details.append(f"PMID: {clean_pmid}")
    if source_type == "Citation + Abstract" and clean_citation:
        details.append(f"Citation: {clean_citation}")
    return "\n".join(details) if details else "No extra source metadata was provided."


def validate_source_details(source_type: str, pmid: str = "", citation: str = "") -> list[str]:
    """Return warnings specific to source metadata."""
    warnings: list[str] = []
    clean_pmid = normalize_pmid(pmid)
    clean_citation = (citation or "").strip()
    if source_type == "PMID / PubMed Paste-Helper":
        if not clean_pmid:
            warnings.append("PMID mode is selected, but no PMID was provided.")
        elif len(clean_pmid) < 6:
            warnings.append("PMID looks shorter than expected. Please double-check it.")
    if source_type == "Citation + Abstract" and not clean_citation:
        warnings.append("Citation + Abstract mode is selected, but no citation text was provided.")
    return warnings


def build_source_helper_notes(
    source_type: str,
    title: str = "",
    abstract: str = "",
    pmid: str = "",
    citation: str = "",
) -> str:
    """Return workflow notes for the chosen source mode."""
    clean_pmid = normalize_pmid(pmid)
    clean_citation = (citation or "").strip()
    clean_title = (title or "").strip()
    abstract_present = bool((abstract or "").strip())

    if source_type == "PMID / PubMed Paste-Helper":
        pmid_line = f"- Current PMID: `{clean_pmid}`" if clean_pmid else "- Add a PMID to keep the record traceable."
        return dedent(
            f"""
            ### PMID / PubMed Paste Helper
            {pmid_line}
            - Use PubMed to locate the paper and confirm the title matches your entry.
            - Paste the paper title into the title field.
            - Paste only the abstract text into the abstract field.
            - Keep the PMID with your notes so you can return to the record later.
            - Verify that the abstract pasted here is the same one linked to the PMID.
            """
        ).strip()

    if source_type == "Citation + Abstract":
        citation_line = (
            f"- Citation captured: {clean_citation}"
            if clean_citation
            else "- Add the paper citation so the summary can be traced back to the source."
        )
        return dedent(
            f"""
            ### Citation + Abstract Workflow
            {citation_line}
            - Paste the paper title and abstract separately so the app can summarize the abstract cleanly.
            - Keep the citation with the summary for later referencing in notes or reports.
            - Double-check that the citation, title, and abstract all refer to the same paper.
            - If the citation includes journal or year details, use them when verifying claims later.
            """
        ).strip()

    title_line = f"- Current title: {clean_title}" if clean_title else "- Add a paper title if available."
    abstract_line = (
        "- Abstract is present and ready for summary generation."
        if abstract_present
        else "- Paste an abstract before generating the summary."
    )
    return dedent(
        f"""
        ### Manual Paste Workflow
        {title_line}
        {abstract_line}
        - Paste the title and abstract directly from a trusted source.
        - Keep the original source open while reviewing the summary.
        - If you later find a PMID or citation, add it to your notes even if the app does not require it.
        """
    ).strip()


def _evidence_line(status: str) -> str:
    """Format an evidence-status line."""
    return f"**Evidence status:** {status}"


def _find_first_sentence_with_keywords(abstract: str, keywords: list[str]) -> str | None:
    """Return the first sentence containing any keyword."""
    sentences = re.split(r"(?<=[.!?])\s+", abstract.strip())
    for sentence in sentences:
        sentence_lower = sentence.lower()
        if any(keyword in sentence_lower for keyword in keywords):
            return sentence.strip()
    return None


def _guess_drug_target(title: str, abstract: str) -> str:
    """Infer a likely drug target from common target terms."""
    combined = f"{title} {abstract}".lower()
    known_targets = ["egfr", "her2", "beta-lactamase", "pd-1", "pd-l1", "vegf", "braf"]
    for target in known_targets:
        if target in combined:
            return target.upper() if target.islower() else target
    match = re.search(r"([A-Z]{2,}[A-Z0-9-]*)", f"{title} {abstract}")
    if match:
        return match.group(1)
    return "Not clearly stated in the abstract."


def _guess_biological_system(abstract: str) -> str:
    """Infer the biological system from common model phrases."""
    abstract_lower = abstract.lower()
    if "cancer cells" in abstract_lower:
        return "Cultured cancer cells."
    if "epithelial" in abstract_lower and "cells" in abstract_lower:
        return "Cultured epithelial cells."
    if "bacteria" in abstract_lower:
        return "Bacterial system."
    if "mouse" in abstract_lower or "mice" in abstract_lower:
        return "Mouse model."
    sentence = _find_first_sentence_with_keywords(abstract, ["cells", "cell line", "bacteria", "mouse", "mice"])
    if sentence:
        return sentence
    return "The biological system is not clearly stated."


def _guess_methods(abstract: str) -> list[str]:
    """Extract likely experimental methods from the abstract."""
    method_patterns = {
        "western blot": "Western blot-based protein measurement.",
        "cell viability": "Cell viability assay.",
        "proliferation": "Cell proliferation measurement.",
        "phosphorylation": "Phosphorylation readout for signaling activity.",
        "assay": "A cell-based or biochemical assay is mentioned.",
        "microscopy": "Microscopy-based observation.",
        "rna-seq": "RNA-seq or sequencing-based analysis.",
    }
    abstract_lower = abstract.lower()
    methods = [
        description
        for keyword, description in method_patterns.items()
        if keyword in abstract_lower
    ]
    return methods or ["The method is not clearly stated and should be checked manually."]


def _guess_terms(abstract: str) -> list[str]:
    """Return a compact list of study terms worth learning."""
    abstract_lower = abstract.lower()
    ordered_terms = [
        "egfr",
        "her2",
        "beta-lactamase",
        "phosphorylation",
        "western blot",
        "dose-dependent response",
        "cell proliferation",
        "inhibitor",
        "signaling",
        "assay",
    ]
    found = [term for term in ordered_terms if term in abstract_lower]
    if "dose-dependent" in abstract_lower and "dose-dependent response" not in found:
        found.append("dose-dependent response")
    if not found:
        return ["Drug target", "Assay", "Biological system"]
    return [term.upper() if term == "egfr" else term for term in found[:5]]


def _guess_limitations(abstract: str) -> list[str]:
    """Extract likely limitations from explicit limitation language."""
    sentence = _find_first_sentence_with_keywords(
        abstract,
        ["however", "limitation", "additional studies", "future work", "required"],
    )
    if sentence:
        return [
            "The abstract itself signals that more validation is needed.",
            sentence,
        ]
    return [
        "The abstract may not establish target specificity or broader relevance.",
        "Important limitations may be missing from the abstract and require checking the full paper.",
    ]


def _guess_research_question(title: str, abstract: str) -> str:
    """Infer a beginner-friendly research question."""
    target = _guess_drug_target(title, abstract)
    if "inhibit" in abstract.lower() or "reduc" in abstract.lower():
        return (
            f"Whether the intervention in the study changes {target}-linked biology "
            "in the reported experimental system."
        )
    return (
        "What biological effect the intervention has in the reported experimental system."
    )


def _guess_key_findings(abstract: str) -> list[str]:
    """Extract likely findings using simple heuristics."""
    abstract_lower = abstract.lower()
    findings: list[str] = []
    if "dose-dependent" in abstract_lower:
        findings.append("The abstract reports a dose-dependent change in the measured response.")
    if "reduced" in abstract_lower or "decreased" in abstract_lower:
        findings.append("The intervention appears to reduce signaling activity or cell growth in the described system.")
    if "suggest" in abstract_lower:
        findings.append("The claims are framed cautiously and appear to be suggestive rather than definitive.")
    if not findings:
        findings.append("A possible target-linked effect is described, but the evidence should be reviewed carefully.")
    return findings


def _format_section(body: str, evidence_status: str) -> str:
    """Combine evidence label and section body."""
    return f"{_evidence_line(evidence_status)}\n\n{body}"


def _format_list_section(items: list[str], evidence_status: str) -> str:
    """Combine evidence label and bulleted content."""
    return f"{_evidence_line(evidence_status)}\n\n{_format_bullets(items)}"


def _build_summary_body(
    title: str,
    abstract: str,
    reading_level: str,
    source_type: str,
    pmid: str = "",
    citation: str = "",
) -> dict[str, str]:
    """Create a deterministic structured summary payload."""
    target = _guess_drug_target(title, abstract)
    system = _guess_biological_system(abstract)
    methods = _guess_methods(abstract)
    findings = _guess_key_findings(abstract)
    limitations = _guess_limitations(abstract)
    terms = _guess_terms(abstract)

    question = _guess_research_question(title, abstract)
    if reading_level == "Simple":
        question = question.replace("intervention", "treatment").replace(
            "experimental system", "study setup"
        )
    elif reading_level == "Research Assistant":
        question = (
            f"Whether the reported intervention modulates {target}-associated signaling "
            "or phenotype in the stated biological system."
        )

    verification_items = [
        "Confirm that the target is identified correctly from the original text.",
        "Check whether the described method is explicit or inferred from assay wording.",
        "Check whether the reported effect is direct evidence or only a suggestion.",
        "Check whether limitations are explicitly stated or inferred.",
    ]
    clean_pmid = normalize_pmid(pmid)
    clean_citation = (citation or "").strip()
    if source_type == "PMID / PubMed Paste-Helper" and clean_pmid:
        verification_items.append(
            f"Confirm that PMID {clean_pmid} matches the pasted title and abstract."
        )
    if source_type == "Citation + Abstract" and clean_citation:
        verification_items.append(
            "Confirm that the citation, title, and abstract all refer to the same paper."
        )

    return {
        "Research Question": _format_section(question, "Likely inference"),
        "Drug Target": _format_section(target, "Directly stated in abstract" if target != "Not clearly stated in the abstract." else "Unclear / needs verification"),
        "Biological System": _format_section(system, "Directly stated in abstract" if system != "The biological system is not clearly stated." else "Unclear / needs verification"),
        "Experimental Methods": _format_list_section(methods, "Directly stated in abstract" if methods and "not clearly stated" not in methods[0].lower() else "Likely inference"),
        "Key Findings": _format_list_section(findings + ["This summary may simplify details and should be checked against the source text."], "Directly stated in abstract"),
        "Limitations": _format_list_section(
            ["This summary was generated with rule-based extraction rather than a full scientific reading model."] + limitations,
            "Directly stated in abstract" if any("abstract itself signals" in item.lower() or "however" in item.lower() for item in limitations) else "Likely inference",
        ),
        "Terms to Learn": _format_list_section(terms, "Directly stated in abstract"),
        "What to Verify Manually": _format_list_section(verification_items, "Unclear / needs verification"),
    }


def _format_bullets(items: list[str]) -> str:
    """Render a list as Markdown bullets."""
    return "\n".join(f"- {item}" for item in items)


def _placeholder_summary(
    title: str,
    abstract: str,
    reading_level: str = "Undergraduate Biochemistry",
    source_type: str = "Manual Paste",
    pmid: str = "",
    citation: str = "",
) -> str:
    """Return a deterministic fallback summary when no API key is configured."""
    sections = _build_summary_body(
        title,
        abstract,
        reading_level,
        source_type,
        pmid=pmid,
        citation=citation,
    )

    return dedent(
        f"""
        ## Research Question
        {sections["Research Question"]}

        ## Drug Target
        {sections["Drug Target"]}

        ## Biological System
        {sections["Biological System"]}

        ## Experimental Methods
        {sections["Experimental Methods"]}

        ## Key Findings
        {sections["Key Findings"]}

        ## Limitations
        {sections["Limitations"]}

        ## Terms to Learn
        {sections["Terms to Learn"]}

        ## What to Verify Manually
        {sections["What to Verify Manually"]}
        """
    ).strip()


def summarize_scientific_abstract(
    title: str,
    abstract: str,
    reading_level: str = "Undergraduate Biochemistry",
    source_type: str = "Manual Paste",
    pmid: str = "",
    citation: str = "",
) -> str:
    """Return either an LLM summary or a deterministic fallback."""
    warnings = validate_abstract(title, abstract)
    if any(item == "Abstract is empty." for item in warnings):
        return "Please provide a title and abstract before generating a summary."

    if not has_openai_api_key():
        return _placeholder_summary(
            title,
            abstract,
            reading_level,
            source_type,
            pmid=pmid,
            citation=citation,
        )

    prompt = build_contextual_summary_prompt(
        title,
        abstract,
        reading_level,
        source_type,
        pmid=pmid,
        citation=citation,
    )
    try:
        return call_llm(prompt)
    except Exception:
        return _placeholder_summary(
            title,
            abstract,
            reading_level,
            source_type,
            pmid=pmid,
            citation=citation,
        )


def extract_key_terms(summary_text: str | None) -> list[str]:
    """Extract a small term list from the summary text."""
    if not summary_text:
        return []
    terms: list[str] = []
    capture = False
    for line in summary_text.splitlines():
        stripped = line.strip()
        if stripped == "## Terms to Learn":
            capture = True
            continue
        if capture and stripped.startswith("## "):
            break
        if capture and stripped.startswith("- "):
            terms.append(stripped[2:].strip())
    return terms


def explain_key_terms(summary_text: str | None) -> list[tuple[str, str]]:
    """Turn extracted terms into short study explanations."""
    explained_terms: list[tuple[str, str]] = []
    for term in extract_key_terms(summary_text):
        lookup_key = term.lower()
        explanation = TERM_EXPLANATIONS.get(
            lookup_key,
            "This is a scientific term worth checking in a textbook or review article.",
        )
        explained_terms.append((term, explanation))
    return explained_terms


def build_verification_checklist(summary_text: str | None) -> list[str]:
    """Return a simple checklist for manual review."""
    if not summary_text:
        return []
    summary_lower = summary_text.lower()
    checklist = [
        "Check whether the drug target is correctly identified.",
        "Check whether the assay or method description matches the original abstract.",
        "Check whether the AI confused correlation with causation.",
        "Check whether stated limitations are explicit or inferred.",
    ]
    if "dose-dependent" in summary_lower:
        checklist.append(
            "Check whether the dose-dependent claim is directly supported by the abstract."
        )
    if "specificity" in summary_lower or "off-target" in summary_lower:
        checklist.append(
            "Check whether the paper provides any direct evidence about target specificity or off-target effects."
        )
    return checklist


def build_study_notes(summary_text: str | None, reading_level: str) -> str:
    """Create study-oriented notes from the structured summary."""
    if not summary_text:
        return "Generate a structured summary first."
    terms = extract_key_terms(summary_text)
    note_tone = {
        "Simple": "Keep the takeaways short and intuitive.",
        "Undergraduate Biochemistry": "Connect the paper to core biochemistry ideas and assay interpretation.",
        "Research Assistant": "Focus on mechanism, assay readout, and evidence strength.",
    }.get(reading_level, "Keep the takeaways clear and useful.")

    exam_points = [
        "Know the reported drug target and why it matters biologically.",
        "Know which assay readout was used and what that readout can and cannot prove.",
        "Be able to explain at least one limitation of abstract-only interpretation.",
    ]
    if terms:
        exam_points.append(f"Review these terms before revisiting the paper: {', '.join(terms[:4])}.")

    return dedent(
        f"""
        ### Plain-English Takeaway
        The abstract describes how a treatment may affect a biological target or pathway, but the strength of evidence must be checked carefully in the original source.

        ### Study Focus
        {note_tone}

        ### Exam-Style Facts
        {_format_bullets(exam_points)}

        ### Journal Club Questions
        - What evidence in the abstract directly supports the target claim?
        - Which method provides the main readout, and what are its limits?
        - What additional experiment would strengthen the conclusion?
        """
    ).strip()


def detect_red_flags(title: str, abstract: str, summary_text: str) -> list[str]:
    """Identify common abstract-reading red flags."""
    abstract_lower = abstract.lower()
    summary_lower = summary_text.lower()
    flags: list[str] = []
    if "control" not in abstract_lower:
        flags.append("No control group or control condition is mentioned in the abstract.")
    if "stat" not in abstract_lower and "p <" not in abstract_lower and "significant" not in abstract_lower:
        flags.append("No statistical detail is mentioned, so effect strength is hard to judge from the abstract alone.")
    if "specificity" not in abstract_lower and "off-target" not in abstract_lower:
        flags.append("Target specificity is not clearly established in the abstract.")
    if "suggest" in abstract_lower and ("prove" in summary_lower or "direct" in summary_lower):
        flags.append("The abstract sounds cautious, so stronger summary language may overstate the evidence.")
    if len(abstract.split()) < 80:
        flags.append("The abstract is short, which increases the risk of missing important context.")
    return flags or ["No major red flags were detected heuristically, but abstract-only reading is still limited."]


def ask_about_abstract(title: str, abstract: str, question: str) -> str:
    """Answer a follow-up question with fallback behavior."""
    clean_question = (question or "").strip()
    if not clean_question:
        return "Please enter a follow-up question."

    if not has_openai_api_key():
        return (
            "Follow-up Q&A is running in fallback mode because no API key is configured. "
            "Please add an API key to get grounded AI answers."
        )

    prompt = build_followup_prompt(title, abstract, clean_question)
    try:
        return call_llm(prompt)
    except Exception:
        return (
            "Live follow-up Q&A is temporarily unavailable, so the app cannot reach the model right now. "
            "Please retry later or review the abstract manually."
        )


def get_example_abstract(topic: str = SAMPLE_TOPICS[0]) -> tuple[str, str]:
    """Return the built-in fictional demo example."""
    example = EXAMPLE_LIBRARY.get(topic, EXAMPLE_LIBRARY[SAMPLE_TOPICS[0]])
    return example["title"], example["abstract"]


def get_manual_example(topic: str = SAMPLE_TOPICS[0]) -> tuple[str, str, str, str, str]:
    """Return example inputs for the manual paste workflow."""
    title, abstract = get_example_abstract(topic)
    return title, abstract, "Manual Paste", "", ""


def get_pmid_example(topic: str = SAMPLE_TOPICS[0]) -> tuple[str, str, str, str, str]:
    """Return example inputs for the PMID workflow."""
    example = EXAMPLE_LIBRARY.get(topic, EXAMPLE_LIBRARY[SAMPLE_TOPICS[0]])
    return (
        example["title"],
        example["abstract"],
        "PMID / PubMed Paste-Helper",
        example["pmid"],
        "",
    )


def get_citation_example(topic: str = SAMPLE_TOPICS[0]) -> tuple[str, str, str, str, str]:
    """Return example inputs for the citation workflow."""
    example = EXAMPLE_LIBRARY.get(topic, EXAMPLE_LIBRARY[SAMPLE_TOPICS[0]])
    return (
        example["title"],
        example["abstract"],
        "Citation + Abstract",
        "",
        example["citation"],
    )
