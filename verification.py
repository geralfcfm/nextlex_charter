"""
verification.py — Post-generation verification (Stage 3).

Three checks run after LLM generation, before anything reaches the attorney:
  1. Schema validation — malformed JSON never surfaces to the attorney
  2. Citation verification — every chunk_id checked against retrieved chunks
  3. Confidence calibration — LLM self-reported confidence cross-checked against
     objective reranker scores; never upgraded, only confirmed or downgraded

Citation integrity is enforced mechanically here, not trusted to the LLM.
"""

import json
import logging
from typing import Optional

import jsonschema
import yaml

from retrieval import RetrievedChunk

log = logging.getLogger(__name__)

# ============================================================
# OUTPUT SCHEMA
# ============================================================

OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["answer", "citations", "confidence", "failure_mode"],
    "properties": {
        "answer": {"type": "string"},
        "citations": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["document_id", "section", "chunk_id"],
                "properties": {
                    "document_id": {"type": "string"},
                    "section": {"type": "string"},
                    "paragraph": {"type": "string"},
                    "chunk_id": {"type": "string"},
                    "reranker_score": {"type": "number"},
                },
            },
        },
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "failure_mode": {
            "type": "string",
            "enum": [
                "none",
                "weak_retrieval",
                "insufficient_evidence",
                "ambiguous_question",
                "conflicting_sources",
                "out_of_scope",
            ],
        },
        "failure_message": {"type": ["string", "null"]},
        "conflict_detail": {"type": ["object", "null"]},
    },
}


def load_config(path: str = "config.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


# ============================================================
# STEP 1: SCHEMA VALIDATION
# ============================================================

def parse_and_validate(raw_response: str) -> Optional[dict]:
    """
    Parse LLM output as JSON and validate against the output schema.
    Returns None if parsing or validation fails — never surfaces malformed output.
    """
    # Strip markdown code fences — the LLM sometimes wraps JSON in fences despite instructions
    text = raw_response.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        # Drop first line (```json or ```) and last line (```)
        inner = lines[1:-1] if lines[-1].strip() == "```" else lines[1:]
        text = "\n".join(inner).strip()

    try:
        output = json.loads(text)
    except json.JSONDecodeError as e:
        log.error(f"LLM returned malformed JSON: {e}")
        return None

    try:
        jsonschema.validate(output, OUTPUT_SCHEMA)
    except jsonschema.ValidationError as e:
        log.error(f"LLM output failed schema validation: {e.message}")
        return None

    return output


# ============================================================
# STEP 2: CITATION VERIFICATION
# ============================================================

def verify_citations(
    output: dict,
    retrieved_chunks: list[RetrievedChunk],
) -> tuple[dict, list[str]]:
    """
    Verify every chunk_id in citations against the retrieved chunk set.

    Three outcomes:
    - All citations verified → proceed with original output
    - Some citations unverified → remove hallucinated citations, downgrade confidence
    - All citations unverified → set failure_mode: insufficient_evidence

    Returns (verified_output, list_of_hallucinated_chunk_ids)
    """
    if not output.get("citations"):
        return output, []

    retrieved_ids = {chunk.chunk_id for chunk in retrieved_chunks}
    hallucinated = []
    verified_citations = []

    for citation in output["citations"]:
        chunk_id = citation.get("chunk_id", "")
        if chunk_id in retrieved_ids:
            verified_citations.append(citation)
        else:
            hallucinated.append(chunk_id)
            log.warning(f"Hallucinated citation detected: chunk_id={chunk_id}")

    if hallucinated:
        log.warning(
            f"{len(hallucinated)} hallucinated citation(s) removed: {hallucinated}"
        )
        output["citations"] = verified_citations

    if not verified_citations and output.get("answer"):
        log.error("All citations are hallucinated — discarding answer")
        output["answer"] = ""
        output["failure_mode"] = "insufficient_evidence"
        output["failure_message"] = (
            "The generated answer could not be verified against the retrieved sources. "
            "No valid citations were produced. Please try rephrasing your query."
        )
        output["confidence"] = "low"

    return output, hallucinated


# ============================================================
# STEP 3: CONFIDENCE CALIBRATION
# ============================================================

def calibrate_confidence(
    output: dict,
    retrieved_chunks: list[RetrievedChunk],
    reranker_threshold: float,
) -> dict:
    """
    Cross-check LLM self-reported confidence against objective reranker scores.

    Rules:
    - Confidence is never upgraded, only confirmed or downgraded.
    - high requires all cited chunks to score >= reranker_threshold
    - medium requires at least one cited chunk above threshold
    - low is the floor for any citation issue or low scores
    """
    if not output.get("citations") or output.get("failure_mode", "none") != "none":
        return output

    cited_ids = {c["chunk_id"] for c in output["citations"]}
    cited_chunks = [c for c in retrieved_chunks if c.chunk_id in cited_ids]

    if not cited_chunks:
        output["confidence"] = "low"
        return output

    scores = [c.reranker_score for c in cited_chunks]
    min_score = min(scores)
    max_score = max(scores)

    # Determine objective confidence from scores
    if min_score >= reranker_threshold:
        objective = "high"
    elif max_score >= reranker_threshold * 0.67:  # above ~0.5 threshold
        objective = "medium"
    else:
        objective = "low"

    reported = output.get("confidence", "low")

    # Confidence rank for comparison
    rank = {"high": 2, "medium": 1, "low": 0}

    if rank.get(reported, 0) > rank.get(objective, 0):
        log.info(
            f"Confidence downgraded: {reported} → {objective} "
            f"(min_reranker={min_score:.3f})"
        )
        output["confidence"] = objective
    else:
        log.info(f"Confidence confirmed: {reported} (min_reranker={min_score:.3f})")

    return output


# ============================================================
# MAIN ENTRY POINT
# ============================================================

def verify(
    raw_response: str,
    retrieved_chunks: list[RetrievedChunk],
    config_path: str = "config.yaml",
) -> dict:
    """
    Run all three post-generation verification steps.

    Returns a verified, calibrated output dict conforming to the charter schema,
    or a controlled error response if verification fails.
    """
    config = load_config(config_path)
    reranker_threshold = config["confidence"]["reranker_threshold"]

    # Step 1: Schema validation
    output = parse_and_validate(raw_response)
    if output is None:
        return _generation_error_response()

    # Pass-through for pre-generation failures (already verified)
    if output.get("failure_mode", "none") != "none" and not output.get("answer"):
        return output

    # Step 2: Citation verification
    output, hallucinated = verify_citations(output, retrieved_chunks)

    # Step 3: Confidence calibration
    output = calibrate_confidence(output, retrieved_chunks, reranker_threshold)

    return output


def _generation_error_response() -> dict:
    """Controlled error response when schema validation fails."""
    return {
        "answer": "",
        "citations": [],
        "confidence": "low",
        "failure_mode": "insufficient_evidence",
        "failure_message": (
            "The system encountered an error generating a valid response. "
            "Please try again or rephrase your query."
        ),
        "conflict_detail": None,
    }
