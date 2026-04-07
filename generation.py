"""
generation.py — Three-stage answer generation pipeline.

Stage 1: Pre-generation checks
    Score gating, conflict detection, ambiguity detection.
    Failures return immediately — no LLM call is made.
    Fail fast, fail cheap, fail specifically.

Stage 2: LLM generation
    Charter verbatim in system prompt. Metadata-wrapped context blocks
    make citation mechanical, not interpretive. Temperature 0.0 for
    deterministic, reproducible legal answers.

Stage 3: Post-generation verification (see verification.py)
    Citation verification, schema validation, confidence calibration.
"""

import json
import logging
from typing import Optional

import anthropic
import yaml
from openai import OpenAI

from retrieval import RetrievedChunk

log = logging.getLogger(__name__)

FAILURE_MODES = {
    "none",
    "weak_retrieval",
    "insufficient_evidence",
    "ambiguous_question",
    "conflicting_sources",
    "out_of_scope",
}


def load_config(path: str = "config.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def load_charter(config: dict) -> dict:
    with open(config["charter"]["path"]) as f:
        return yaml.safe_load(f)


# ============================================================
# STAGE 1: PRE-GENERATION CHECKS
# ============================================================

def check_retrieval_scores(
    chunks: list[RetrievedChunk],
    reranker_threshold: float,
    vector_threshold: float,
) -> Optional[dict]:
    """
    Gate 1: Score check.
    Returns a failure response if no chunk meets the threshold, else None.
    """
    if not chunks:
        return _failure_response(
            "out_of_scope",
            "This question falls outside the scope of the current document corpus. "
            "No relevant material was found across semantic and keyword search.",
        )

    max_reranker = max(c.reranker_score for c in chunks)
    max_vector = max(c.vector_score for c in chunks)

    if max_reranker < reranker_threshold and max_vector < vector_threshold:
        return _failure_response(
            "weak_retrieval",
            "The retrieval pipeline did not return chunks with sufficient relevance "
            "to your query. Consider rephrasing using more specific legal terminology "
            "or section references.",
        )
    return None


def check_for_conflicts(
    query: str,
    chunks: list[RetrievedChunk],
    client: OpenAI,
    model: str,
) -> Optional[dict]:
    """
    Gate 2: Contradiction detection via lightweight OpenAI GPT-4o-mini call.

    Uses gpt-4o-mini for cost efficiency — this is a binary classification task
    that does not require a frontier model. response_format enforces JSON output.

    Surfaces both positions if conflicting sources are found.
    Never resolves the conflict — that is a legal judgment.
    """
    if len(chunks) < 2:
        return None

    context = _format_chunks_for_conflict_check(chunks[:3])
    prompt = (
        f"You are a legal analyst checking whether these source passages genuinely "
        f"contradict each other on the same legal point relevant to this query: '{query}'\n\n"
        f"{context}\n\n"
        f"Set conflict_detected=true ONLY if passages make opposite or incompatible claims "
        f"about the EXACT SAME legal situation — meaning if both apply simultaneously, "
        f"they cannot both be followed.\n\n"
        f"Set conflict_detected=false when:\n"
        f"- Passages cover different tiers or categories of the same rule "
        f"(e.g. Article 83(4) vs Article 83(5) of GDPR — different violation levels, not contradictions)\n"
        f"- Passages are complementary provisions from the same document addressing different subcases\n"
        f"- Passages address the same broad topic but govern different actors, situations, or conditions\n"
        f"- One passage qualifies or adds nuance to another without contradicting it\n\n"
        f"Set conflict_detected=true when:\n"
        f"- Two sources impose different rules on the same actor in the same situation\n"
        f"- Two jurisdictions require incompatible actions of the same party\n"
        f"- A later document explicitly overrides a specific provision in an earlier one\n\n"
        f"Return JSON with keys: conflict_detected (bool), "
        f"conflict_type (\"intra_corpus\", \"temporal\", or null), "
        f"position_a (object with text, chunk_id, document_date or null), "
        f"position_b (object with text, chunk_id, document_date or null), "
        f"temporal_note (string or null)."
    )

    try:
        response = client.chat.completions.create(
            model=model,
            max_tokens=512,
            temperature=0.0,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
        )
        result = json.loads(response.choices[0].message.content)
    except (json.JSONDecodeError, Exception) as e:
        log.warning(f"Conflict detection failed, skipping: {e}")
        return None

    if not result.get("conflict_detected"):
        return None

    chunk_map = {c.chunk_id: c for c in chunks}
    pos_a = result.get("position_a") or {}
    pos_b = result.get("position_b") or {}

    chunk_a = chunk_map.get(pos_a.get("chunk_id", ""))
    chunk_b = chunk_map.get(pos_b.get("chunk_id", ""))

    conflict_detail = {
        "conflict_type": result.get("conflict_type", "intra_corpus"),
        "temporal_note": result.get("temporal_note"),
        "position_a": {
            "text": pos_a.get("text", chunk_a.text if chunk_a else ""),
            "citation": _chunk_citation(chunk_a) if chunk_a else {},
            "document_date": pos_a.get("document_date", chunk_a.document_date if chunk_a else ""),
        },
        "position_b": {
            "text": pos_b.get("text", chunk_b.text if chunk_b else ""),
            "citation": _chunk_citation(chunk_b) if chunk_b else {},
            "document_date": pos_b.get("document_date", chunk_b.document_date if chunk_b else ""),
        },
    }

    return {
        "answer": "",
        "citations": [],
        "confidence": "low",
        "failure_mode": "conflicting_sources",
        "failure_message": (
            "The corpus contains conflicting information on this legal point. "
            "Both positions are presented with their sources. Determining which "
            "authority prevails requires legal judgment beyond the scope of this system."
        ),
        "conflict_detail": conflict_detail,
    }


def check_for_ambiguity(
    query: str,
    client: OpenAI,
    model: str,
) -> Optional[dict]:
    """
    Gate 3: Ambiguity detection via lightweight OpenAI GPT-4o-mini call.

    Uses gpt-4o-mini for cost efficiency — binary output, short context.
    response_format enforces JSON output reliably.

    Detects queries that map to multiple distinct legal interpretations
    with materially different answers.
    """
    prompt = (
        f"You are a legal analyst determining whether this query is genuinely ambiguous: '{query}'\n\n"
        f"Set ambiguous=true ONLY if a reasonable attorney cannot determine what single legal "
        f"question is being asked, AND different interpretations would require consulting "
        f"completely different areas of law or reaching opposite legal conclusions.\n\n"
        f"Set ambiguous=false when:\n"
        f"- The question asks for a list of items (rights, conditions, requirements) — "
        f"a multi-part answer does not make a question ambiguous\n"
        f"- The question has one clear legal topic even if the answer is detailed\n"
        f"- The question is broad but the subject matter is unambiguous\n"
        f"- Different aspects of the answer complement rather than contradict each other\n\n"
        f"Set ambiguous=true when:\n"
        f"- An undefined pronoun or reference could refer to different legal subjects\n"
        f"- The same key term has materially different legal meanings in different contexts "
        f"and the context is not clear from the query\n"
        f"- The question conflates two different legal frameworks requiring opposite answers\n\n"
        f"Return JSON with keys: ambiguous (bool), interpretations (list of strings or null)."
    )

    try:
        response = client.chat.completions.create(
            model=model,
            max_tokens=256,
            temperature=0.0,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
        )
        result = json.loads(response.choices[0].message.content)
    except (json.JSONDecodeError, Exception) as e:
        log.warning(f"Ambiguity detection failed, skipping: {e}")
        return None

    if not result.get("ambiguous"):
        return None

    interpretations = result.get("interpretations") or []
    interp_list = "\n".join(f"- {i}" for i in interpretations)

    return _failure_response(
        "ambiguous_question",
        f"This question can be interpreted in multiple ways that would lead to "
        f"different answers under the corpus. Possible interpretations:\n{interp_list}\n"
        f"Please clarify which interpretation applies.",
    )


# ============================================================
# STAGE 2: LLM GENERATION
# ============================================================

def build_context_block(chunks: list[RetrievedChunk]) -> str:
    """
    Wrap each chunk with its metadata so citation is mechanical, not interpretive.
    The LLM copies identifiers from these blocks — it does not construct them.
    """
    blocks = []
    for i, chunk in enumerate(chunks, start=1):
        block = (
            f"[SOURCE {i}]\n"
            f"Document ID: {chunk.document_id}\n"
            f"Section: {chunk.section or 'N/A'}\n"
            f"Paragraph: {chunk.paragraph or 'N/A'}\n"
            f"Chunk ID: {chunk.chunk_id}\n"
            f"Date: {chunk.document_date or 'N/A'}\n"
            f"---\n"
            f"{chunk.text}"
        )
        blocks.append(block)
    return "\n\n".join(blocks)


def build_user_prompt(query: str, context: str) -> str:
    return (
        f"SOURCES:\n{context}\n\n"
        f"ATTORNEY QUERY: {query}\n\n"
        f"Using only the sources provided above, answer the query. "
        f"For every claim in your answer, reference the SOURCE number and its Chunk ID. "
        f"Return valid JSON conforming to the output schema. No text outside the JSON."
    )


def call_llm(
    system_prompt: str,
    user_prompt: str,
    client: anthropic.Anthropic,
    model: str,
    max_tokens: int,
) -> str:
    """
    Single Anthropic LLM call for answer generation. Returns raw text response.
    Claude Sonnet is used here for conservative behavior and strict JSON contracts.
    """
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=0.0,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return response.content[0].text


def generate(
    query: str,
    chunks: list[RetrievedChunk],
    config_path: str = "config.yaml",
) -> dict:
    """
    Full three-stage generation pipeline.

    Model routing:
      - Pre-generation checks (conflict, ambiguity): OpenAI gpt-4o-mini
        Binary classification — cheap, fast, no frontier model needed.
      - Answer generation: Anthropic claude-sonnet-4-6
        Conservative behavior, strict output contract, legal Q&A.

    Args:
        query: Attorney's natural language question
        chunks: Reranked retrieved chunks from retrieval.py
        config_path: Path to config.yaml

    Returns:
        dict conforming to the charter output contract
    """
    config = load_config(config_path)
    charter = load_charter(config)

    generation_cfg = config["models"]["generation"]
    classification_cfg = config["models"]["classification"]

    anthropic_client = anthropic.Anthropic()
    openai_client = OpenAI()

    reranker_threshold = config["confidence"]["reranker_threshold"]
    vector_threshold = config["confidence"]["vector_threshold"]

    # --- Stage 1: Pre-generation checks (OpenAI gpt-4o-mini) ---

    score_failure = check_retrieval_scores(
        chunks, reranker_threshold, vector_threshold
    )
    if score_failure:
        log.info(f"Pre-generation gate: {score_failure['failure_mode']}")
        return score_failure

    conflict_failure = check_for_conflicts(
        query, chunks, openai_client, classification_cfg["name"]
    )
    if conflict_failure:
        log.info("Pre-generation gate: conflicting_sources")
        return conflict_failure

    ambiguity_failure = check_for_ambiguity(
        query, openai_client, classification_cfg["name"]
    )
    if ambiguity_failure:
        log.info("Pre-generation gate: ambiguous_question")
        return ambiguity_failure

    # --- Stage 2: LLM generation (Anthropic claude-sonnet-4-6) ---

    system_prompt = charter["system_prompt"] + (
        "\n\nOutput JSON schema (return exactly this structure, no other text):\n"
        "{\n"
        '  "answer": "<string — direct answer, empty if failure_mode != none>",\n'
        '  "citations": [\n'
        '    {\n'
        '      "document_id": "<string>",\n'
        '      "section": "<string>",\n'
        '      "paragraph": "<string>",\n'
        '      "chunk_id": "<string — must match a SOURCE Chunk ID above>",\n'
        '      "reranker_score": <number>\n'
        '    }\n'
        '  ],\n'
        '  "confidence": "<high|medium|low>",\n'
        '  "failure_mode": "<none|insufficient_evidence|weak_retrieval|ambiguous_question|conflicting_sources|out_of_scope>",\n'
        '  "failure_message": "<string or null>",\n'
        '  "conflict_detail": null\n'
        "}"
    )
    context = build_context_block(chunks)
    user_prompt = build_user_prompt(query, context)

    log.info(
        f"Pre-generation checks passed. Calling {generation_cfg['name']} for generation..."
    )
    raw_response = call_llm(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        client=anthropic_client,
        model=generation_cfg["name"],
        max_tokens=generation_cfg["max_output_tokens"],
    )

    # Stage 3 (verification) is called by the orchestrator in query.py
    return {"_raw_response": raw_response, "_chunks": chunks}


# ============================================================
# HELPERS
# ============================================================

def _failure_response(failure_mode: str, message: str) -> dict:
    return {
        "answer": "",
        "citations": [],
        "confidence": "low",
        "failure_mode": failure_mode,
        "failure_message": message,
        "conflict_detail": None,
    }


def _chunk_citation(chunk: RetrievedChunk) -> dict:
    return {
        "document_id": chunk.document_id,
        "section": chunk.section,
        "paragraph": chunk.paragraph,
        "chunk_id": chunk.chunk_id,
        "reranker_score": chunk.reranker_score,
    }


def _format_chunks_for_conflict_check(chunks: list[RetrievedChunk]) -> str:
    return "\n\n".join(
        f"[{i+1}] chunk_id={c.chunk_id} doc={c.document_id} date={c.document_date}\n{c.text}"
        for i, c in enumerate(chunks)
    )
