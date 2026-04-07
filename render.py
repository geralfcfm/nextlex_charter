"""
render.py — JSON output contract → attorney-readable format.

The internal output is structured JSON for machine consumption (evaluation harness,
audit logging). This module transforms that JSON into clean, readable output for
the attorney — no braces, no field names, no implementation details.

Separation of concerns: the charter governs what is produced; this module
governs how it is presented.
"""

from typing import Optional


def render(output: dict) -> str:
    """
    Render the verified output dict into attorney-readable text.

    Args:
        output: Verified dict conforming to the charter output contract

    Returns:
        Formatted string for display to the attorney
    """
    failure_mode = output.get("failure_mode", "none")

    if failure_mode != "none":
        return _render_failure(output)

    return _render_answer(output)


def _render_answer(output: dict) -> str:
    lines = []

    answer = output.get("answer", "").strip()
    if answer:
        lines.append(answer)
        lines.append("")

    citations = output.get("citations") or []
    if citations:
        lines.append("Sources:")
        for i, citation in enumerate(citations, start=1):
            doc_id = citation.get("document_id", "unknown")
            section = citation.get("section", "")
            paragraph = citation.get("paragraph", "")

            parts = [doc_id]
            if section:
                parts.append(section)
            if paragraph:
                parts.append(f"¶{paragraph}")

            lines.append(f"  [{i}] {' → '.join(parts)}")
        lines.append("")

    confidence = output.get("confidence", "").capitalize()
    if confidence:
        lines.append(f"Confidence: {confidence}")
        lines.append("")

    lines.append(
        "Note: This is legal information grounded in the provided corpus, "
        "not legal advice."
    )

    return "\n".join(lines)


def _render_failure(output: dict) -> str:
    failure_mode = output.get("failure_mode", "")
    failure_message = output.get("failure_message", "").strip()
    conflict_detail = output.get("conflict_detail")

    lines = []

    # Human-readable mode label
    mode_labels = {
        "weak_retrieval": "Insufficient Retrieval",
        "insufficient_evidence": "Insufficient Evidence",
        "ambiguous_question": "Ambiguous Question",
        "conflicting_sources": "Conflicting Sources",
        "out_of_scope": "Out of Scope",
    }
    label = mode_labels.get(failure_mode, failure_mode.replace("_", " ").title())
    lines.append(f"[{label}]")
    lines.append("")

    if failure_message:
        lines.append(failure_message)
        lines.append("")

    if failure_mode == "conflicting_sources" and conflict_detail:
        lines.extend(_render_conflict(conflict_detail))

    return "\n".join(lines)


def _render_conflict(conflict_detail: dict) -> list[str]:
    """Render conflicting positions side by side with citations."""
    lines = ["Conflicting positions found:"]
    lines.append("")

    pos_a = conflict_detail.get("position_a") or {}
    pos_b = conflict_detail.get("position_b") or {}

    if pos_a:
        lines.append("Position A:")
        citation_a = pos_a.get("citation") or {}
        lines.append(f"  Source: {_format_citation(citation_a)}")
        if pos_a.get("document_date"):
            lines.append(f"  Date: {pos_a['document_date']}")
        lines.append(f"  {pos_a.get('text', '').strip()}")
        lines.append("")

    if pos_b:
        lines.append("Position B:")
        citation_b = pos_b.get("citation") or {}
        lines.append(f"  Source: {_format_citation(citation_b)}")
        if pos_b.get("document_date"):
            lines.append(f"  Date: {pos_b['document_date']}")
        lines.append(f"  {pos_b.get('text', '').strip()}")
        lines.append("")

    conflict_type = conflict_detail.get("conflict_type", "intra_corpus")
    temporal_note = conflict_detail.get("temporal_note", "")

    if conflict_type == "temporal" and temporal_note:
        lines.append(f"Temporal note: {temporal_note}")
        lines.append("")

    lines.append(
        "Determining which authority prevails requires legal judgment "
        "beyond the scope of this system."
    )

    return lines


def _format_citation(citation: dict) -> str:
    """Format a citation dict as 'doc_id → Section → ¶paragraph'."""
    parts = []
    if citation.get("document_id"):
        parts.append(citation["document_id"])
    if citation.get("section"):
        parts.append(citation["section"])
    if citation.get("paragraph"):
        parts.append(f"¶{citation['paragraph']}")
    return " → ".join(parts) if parts else "unknown source"
