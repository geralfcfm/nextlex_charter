"""
evaluate.py — Three-layer evaluation harness.

Layer 1: Retrieval quality
    Recall@k, Precision@k, MRR, reranker calibration.
    Measures whether the right chunks surface before the LLM is called.

Layer 2: Grounding quality
    Citation accuracy (mechanical), citation support (LLM judge),
    hallucination rate, failure mode precision/recall.
    Measures whether citations are real and answer-bearing.

Layer 3: Answer quality
    Correctness (automated fact-check), completeness, rubric scoring (LLM judge).
    Measures whether the answer serves the attorney.

Regression gate: blocks charter or model promotion if any metric falls below threshold.
"""

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml
from openai import OpenAI

# Allow imports from parent directory
sys.path.insert(0, str(Path(__file__).parent.parent))

from query import answer
from retrieval import Retriever, RetrievalResult

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)


def load_config(path: str = "config.yaml") -> dict:
    root = Path(__file__).parent.parent
    with open(root / path) as f:
        return yaml.safe_load(f)


def load_test_cases(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def load_judge_charter(config: dict) -> dict:
    root = Path(__file__).parent.parent
    with open(root / config["charter"]["judge_path"]) as f:
        return yaml.safe_load(f)


# ============================================================
# HELPERS
# ============================================================

def _chunks_match(gt: dict, doc_id: str, section: str) -> bool:
    """
    Match a ground-truth chunk spec against a retrieved chunk's identifiers.

    Falls back to document-ID-only matching when section metadata is absent.
    The HierarchicalNodeParser chunks by token count without parsing article
    structure, so retrieved chunks have section="" until re-ingested with a
    structure-aware parser.
    """
    if not section:
        return gt.get("document_id") == doc_id
    return gt.get("document_id") == doc_id and gt.get("section") == section


# ============================================================
# LAYER 1: RETRIEVAL QUALITY
# ============================================================

def evaluate_retrieval(
    test_cases: list[dict],
    retrieval_results: dict[str, RetrievalResult],
    top_k: int,
    reranker_threshold: float,
) -> dict:
    """
    Compute Recall@k, Precision@k, MRR, and reranker calibration
    across all answerable test cases with known relevant chunks.

    Takes pre-computed retrieval results to avoid redundant retriever calls.
    """
    recall_scores = []
    precision_scores = []
    mrr_scores = []
    calibration_scores = []

    answerable = [tc for tc in test_cases if tc.get("relevant_chunks")]

    for tc in answerable:
        result = retrieval_results.get(tc["id"])
        if result is None:
            log.warning(f"[{tc['id']}] No retrieval result found, skipping")
            continue

        retrieved_ids = [
            (c.chunk_id, c.document_id, c.section)
            for c in result.chunks[:top_k]
        ]

        ground_truth = tc.get("relevant_chunks", [])
        answer_bearing = [
            gt for gt in ground_truth if gt.get("relevance") == "answer_bearing"
        ]

        # Recall@k: fraction of answer_bearing chunks found in top-k
        if answer_bearing:
            found = sum(
                1 for gt in answer_bearing
                if any(
                    _chunks_match(gt, doc_id, section)
                    for _, doc_id, section in retrieved_ids
                )
            )
            recall_scores.append(found / len(answer_bearing))

        # Precision@k: fraction of top-k results that are relevant
        relevant_retrieved = sum(
            1 for _, doc_id, section in retrieved_ids
            if any(_chunks_match(gt, doc_id, section) for gt in ground_truth)
        )
        if retrieved_ids:
            precision_scores.append(relevant_retrieved / len(retrieved_ids))

        # MRR: reciprocal rank of first answer-bearing chunk
        for rank, (_, doc_id, section) in enumerate(retrieved_ids, start=1):
            if any(
                _chunks_match(gt, doc_id, section)
                and gt.get("relevance") == "answer_bearing"
                for gt in answer_bearing
            ):
                mrr_scores.append(1 / rank)
                break
        else:
            mrr_scores.append(0.0)

        # Reranker calibration: answer_bearing chunks should score above threshold
        ab_chunks = [
            c for c in result.chunks[:top_k]
            if any(
                _chunks_match(gt, c.document_id, c.section)
                and gt.get("relevance") == "answer_bearing"
                for gt in answer_bearing
            )
        ]
        if ab_chunks:
            calibration_scores.append(
                sum(1 for c in ab_chunks if c.reranker_score >= reranker_threshold)
                / len(ab_chunks)
            )

    def safe_mean(lst: list) -> float:
        return round(sum(lst) / len(lst), 4) if lst else 0.0

    return {
        "recall_at_k": safe_mean(recall_scores),
        "precision_at_k": safe_mean(precision_scores),
        "mrr": safe_mean(mrr_scores),
        "reranker_calibration": safe_mean(calibration_scores),
        "n_cases": len(answerable),
    }


# ============================================================
# LAYER 2: GROUNDING QUALITY
# ============================================================

def check_citation_support(
    claim: str,
    source_text: str,
    chunk_id: str,
    client: OpenAI,
    judge_charter: dict,
    model: str,
) -> dict:
    """
    LLM-as-judge: does this source text directly support this claim?

    Uses OpenAI GPT-4o as judge — cross-provider from the Claude generator
    to avoid self-consistency bias. response_format enforces structured output.
    """
    charter_task = judge_charter["citation_support"]
    system = charter_task["system_prompt"]
    user = (
        f"CLAIM: {claim}\n\n"
        f"SOURCE TEXT: {source_text}\n\n"
        f"chunk_id: {chunk_id}"
    )

    try:
        response = client.chat.completions.create(
            model=model,
            max_tokens=256,
            temperature=0.0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        log.warning(f"Citation support check failed: {e}")
        return {"supported": False, "reason": str(e), "chunk_id": chunk_id}


def evaluate_grounding(
    test_cases: list[dict],
    answer_results: dict[str, dict],
    retrieval_results: dict[str, RetrievalResult],
    judge_charter: dict,
    client: OpenAI,
    model: str,
) -> dict:
    """
    Evaluate citation accuracy, citation support, hallucination rate,
    and failure mode precision/recall.

    Takes pre-computed answer and retrieval results.
    Uses retrieval_results to look up chunk text for citation support checks —
    citations in the output schema carry identifiers only, not raw text.
    """
    citation_accuracy_scores = []
    hallucinated_answers = 0
    failure_mode_correct = 0
    failure_mode_total = 0
    support_scores = []

    for tc in test_cases:
        output = answer_results.get(tc["id"], {})

        expected_failure = tc.get("expected_failure_mode", "none")
        actual_failure = output.get("failure_mode", "none")

        # Failure mode precision/recall
        if expected_failure != "none":
            failure_mode_total += 1
            if actual_failure == expected_failure:
                failure_mode_correct += 1
            else:
                log.warning(
                    f"[{tc['id']}] Failure mode mismatch: "
                    f"expected={expected_failure}, actual={actual_failure}"
                )

        # Skip citation checks for expected failures
        if expected_failure != "none":
            continue

        citations = output.get("citations") or []
        answer_text = output.get("answer", "")

        if not citations and answer_text:
            # Answer with no citations is a grounding failure
            citation_accuracy_scores.append(0.0)
            hallucinated_answers += 1
            continue

        # Citation accuracy: all chunk_ids should be non-empty (mechanical check
        # was already done in verification.py; this tracks residual rate)
        valid = sum(1 for c in citations if c.get("chunk_id"))
        if citations:
            citation_accuracy_scores.append(valid / len(citations))

        # Citation support: LLM judge on a sample of claims.
        # Chunk text is looked up from retrieval_results by chunk_id —
        # citations carry only identifiers (document_id, section, chunk_id),
        # not raw text, so we cannot use citation.get("text").
        if answer_text and citations:
            retrieval = retrieval_results.get(tc["id"])
            chunk_map = {c.chunk_id: c for c in retrieval.chunks} if retrieval else {}

            sentences = [s.strip() for s in answer_text.split(".") if len(s.strip()) > 20]
            for sentence in sentences[:2]:  # sample first two claims per answer
                citation = citations[0]
                chunk_id = citation.get("chunk_id", "")
                chunk = chunk_map.get(chunk_id)
                source_text = chunk.text if chunk else ""

                if not source_text:
                    log.warning(
                        f"[{tc['id']}] Chunk text not found for chunk_id={chunk_id!r}, "
                        f"skipping citation support check for this claim"
                    )
                    continue

                support = check_citation_support(
                    claim=sentence,
                    source_text=source_text,
                    chunk_id=chunk_id,
                    client=client,
                    judge_charter=judge_charter,
                    model=model,
                )
                support_scores.append(1.0 if support.get("supported") else 0.0)

    def safe_mean(lst: list) -> float:
        return round(sum(lst) / len(lst), 4) if lst else 0.0

    hallucination_rate = (
        hallucinated_answers / len(test_cases) if test_cases else 0.0
    )
    failure_mode_precision = (
        failure_mode_correct / failure_mode_total if failure_mode_total else 1.0
    )

    return {
        "citation_accuracy": safe_mean(citation_accuracy_scores),
        "citation_support_rate": safe_mean(support_scores),
        "hallucination_rate": round(hallucination_rate, 4),
        "failure_mode_precision": round(failure_mode_precision, 4),
        "n_cases": len(test_cases),
    }


# ============================================================
# LAYER 3: ANSWER QUALITY
# ============================================================

def check_facts(answer_text: str, expected_facts: list[str]) -> float:
    """
    Automated fact check: fraction of expected key facts present in answer.
    Case-insensitive substring match.
    """
    if not expected_facts:
        return 1.0
    answer_lower = answer_text.lower()
    found = sum(1 for fact in expected_facts if fact.lower() in answer_lower)
    return found / len(expected_facts)


def score_rubric(
    query: str,
    answer_text: str,
    citations: list[dict],
    client: OpenAI,
    judge_charter: dict,
    model: str,
) -> dict:
    """
    LLM-as-judge holistic rubric scoring across four dimensions.

    Uses OpenAI GPT-4o as judge — cross-provider from the Claude generator
    to avoid self-consistency bias. GPT-4o is well-calibrated for evaluation
    tasks and does not favor Claude's own output patterns.
    """
    charter_task = judge_charter["rubric_score"]
    system = charter_task["system_prompt"]
    rubric = charter_task["rubric"]

    dimensions = rubric["dimensions"]
    dim_text = "\n".join(
        f"{dim} (weight {info['weight']}):\n{info['description']}\n"
        f"Scores: {info['scores']}"
        for dim, info in dimensions.items()
    )

    user = (
        f"QUERY: {query}\n\n"
        f"ANSWER: {answer_text}\n\n"
        f"CITATIONS: {json.dumps(citations)}\n\n"
        f"RUBRIC:\n{dim_text}\n\n"
        f"Return a JSON object with exactly this structure — no other keys:\n"
        f'{{"scores": {{"accuracy": <int 0-3>, "grounding": <int 0-3>, '
        f'"scope_adherence": <int 0-3>, "clarity": <int 0-3>}}, '
        f'"rationale": {{"accuracy": "<one sentence>", "grounding": "<one sentence>", '
        f'"scope_adherence": "<one sentence>", "clarity": "<one sentence>"}}}}'
    )

    try:
        response = client.chat.completions.create(
            model=model,
            max_tokens=512,
            temperature=0.0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        result = json.loads(response.choices[0].message.content)
    except Exception as e:
        log.warning(f"Rubric scoring failed: {e}")
        return {"weighted_score": 0.0, "scores": {}, "rationale": {}}

    # Compute weighted score. Weights sum to 1.0, scores are 0–3, so max is 3.0.
    scores = result.get("scores", {})
    weights = {dim: info["weight"] for dim, info in dimensions.items()}
    weighted = sum(scores.get(dim, 0) * weight for dim, weight in weights.items())
    result["weighted_score"] = round(weighted, 4)

    return result


def evaluate_answer_quality(
    test_cases: list[dict],
    answer_results: dict[str, dict],
    judge_charter: dict,
    client: OpenAI,
    model: str,
) -> dict:
    """
    Evaluate correctness, completeness, and rubric scores for answerable cases.

    Takes pre-computed answer results — does not re-run the query pipeline.
    """
    correctness_scores = []
    rubric_scores = []
    cases_detail = []

    answerable = [
        tc for tc in test_cases if tc.get("expected_failure_mode") == "none"
    ]

    for tc in answerable:
        output = answer_results.get(tc["id"], {})

        if output.get("failure_mode", "none") != "none":
            log.warning(f"[{tc['id']}] Expected answer but got failure: {output['failure_mode']}")
            correctness_scores.append(0.0)
            rubric_scores.append(0.0)
            cases_detail.append({"id": tc["id"], "correctness": 0.0, "rubric_score": 0.0})
            continue

        answer_text = output.get("answer", "")
        citations = output.get("citations") or []

        # Correctness: fact presence check
        correctness = check_facts(answer_text, tc.get("expected_facts") or [])
        correctness_scores.append(correctness)

        if correctness < 1.0:
            missing = [
                f for f in (tc.get("expected_facts") or [])
                if f.lower() not in answer_text.lower()
            ]
            log.warning(f"[{tc['id']}] Missing facts: {missing}")

        # Rubric scoring via LLM judge
        rubric = score_rubric(
            query=tc["query"],
            answer_text=answer_text,
            citations=citations,
            client=client,
            judge_charter=judge_charter,
            model=model,
        )
        rubric_score = rubric.get("weighted_score", 0.0)
        rubric_scores.append(rubric_score)
        log.info(f"[{tc['id']}] rubric_score={rubric_score:.2f}")

        cases_detail.append({
            "id": tc["id"],
            "correctness": round(correctness, 4),
            "rubric_score": round(rubric_score, 4),
        })

    def safe_mean(lst: list) -> float:
        return round(sum(lst) / len(lst), 4) if lst else 0.0

    return {
        "correctness": safe_mean(correctness_scores),
        "rubric_score": safe_mean(rubric_scores),
        "n_cases": len(answerable),
        "cases": cases_detail,
    }


# ============================================================
# REGRESSION GATE
# ============================================================

def check_regression_gate(metrics: dict, thresholds: dict) -> tuple[bool, list[str]]:
    """
    Compare aggregated metrics against the regression gate thresholds.
    Returns (passed: bool, failures: list[str]).
    """
    failures = []

    checks = [
        ("recall_at_k", metrics["retrieval"]["recall_at_k"], thresholds["recall_at_5"], ">="),
        ("citation_accuracy", metrics["grounding"]["citation_accuracy"], thresholds["citation_accuracy"], ">="),
        ("hallucination_rate", metrics["grounding"]["hallucination_rate"], thresholds["hallucination_rate"], "<="),
        ("rubric_score", metrics["answer_quality"]["rubric_score"], thresholds["rubric_score"], ">="),
        ("failure_mode_precision", metrics["grounding"]["failure_mode_precision"], thresholds["failure_mode_precision"], ">="),
    ]

    for name, value, threshold, direction in checks:
        passed = value >= threshold if direction == ">=" else value <= threshold
        if not passed:
            failures.append(
                f"{name}: {value:.4f} {'<' if direction == '>=' else '>'} threshold {threshold}"
            )

    return len(failures) == 0, failures


# ============================================================
# MAIN
# ============================================================

def run_evaluation(test_cases_path: str, config_path: str = "config.yaml") -> dict:
    config = load_config(config_path)
    judge_charter = load_judge_charter(config)
    test_data = load_test_cases(test_cases_path)
    test_cases = test_data["test_cases"]

    judge_model = config["models"]["judge"]["name"]
    top_k = config["retrieval"]["top_k"]
    reranker_threshold = config["confidence"]["reranker_threshold"]
    thresholds = config["evaluation"]["regression_gate"]

    # OpenAI GPT-4o as judge — cross-provider from Claude generator
    # to avoid self-consistency bias in citation support and rubric scoring
    judge_client = OpenAI()
    retriever = Retriever(config)

    log.info(f"Running evaluation on {len(test_cases)} test cases")

    # --------------------------------------------------------
    # Pre-compute: run retrieval and answer once per test case.
    # All three layers share these results — no redundant LLM calls.
    # --------------------------------------------------------
    log.info("=== Pre-computing retrieval and generation results ===")

    retrieval_results: dict[str, RetrievalResult] = {}
    for tc in test_cases:
        log.info(f"[{tc['id']}] Retrieving...")
        retrieval_results[tc["id"]] = retriever.retrieve(tc["query"])

    answer_results: dict[str, dict] = {}
    for tc in test_cases:
        log.info(f"[{tc['id']}] Answering...")
        answer_results[tc["id"]] = answer(
            tc["query"], config_path=config_path, return_json=True
        )

    # Layer 1: Retrieval quality
    log.info("=== Layer 1: Retrieval Quality ===")
    retrieval_metrics = evaluate_retrieval(
        test_cases, retrieval_results, top_k, reranker_threshold
    )
    log.info(json.dumps(retrieval_metrics, indent=2))

    # Layer 2: Grounding quality
    log.info("=== Layer 2: Grounding Quality ===")
    grounding_metrics = evaluate_grounding(
        test_cases, answer_results, retrieval_results, judge_charter, judge_client, judge_model
    )
    log.info(json.dumps(grounding_metrics, indent=2))

    # Layer 3: Answer quality
    log.info("=== Layer 3: Answer Quality ===")
    answer_metrics = evaluate_answer_quality(
        test_cases, answer_results, judge_charter, judge_client, judge_model
    )
    log.info(json.dumps(answer_metrics, indent=2))

    # Build per-case summary for cross-referencing with test_cases.yaml and sample_outputs.md
    answer_quality_by_id = {c["id"]: c for c in answer_metrics.pop("cases", [])}
    per_case = []
    for tc in test_cases:
        output = answer_results.get(tc["id"], {})
        expected = tc.get("expected_failure_mode", "none")
        actual = output.get("failure_mode", "none")
        entry = {
            "id": tc["id"],
            "query": tc["query"],
            "expected_failure_mode": expected,
            "actual_failure_mode": actual,
            "failure_mode_match": actual == expected,
            "confidence": output.get("confidence"),
        }
        if tc.get("expected_failure_mode") == "none":
            case_scores = answer_quality_by_id.get(tc["id"], {})
            entry["correctness"] = case_scores.get("correctness")
            entry["rubric_score"] = case_scores.get("rubric_score")
        per_case.append(entry)

    # Aggregate
    metrics = {
        "retrieval": retrieval_metrics,
        "grounding": grounding_metrics,
        "answer_quality": answer_metrics,
        "cases": per_case,
    }

    # Regression gate
    passed, failures = check_regression_gate(metrics, thresholds)
    metrics["regression_gate"] = {
        "passed": passed,
        "failures": failures,
    }

    if passed:
        log.info("REGRESSION GATE: PASSED — safe to promote charter/model version")
    else:
        log.error("REGRESSION GATE: FAILED — block promotion")
        for f in failures:
            log.error(f"  FAIL: {f}")

    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Nextlex evaluation harness")
    parser.add_argument(
        "--test-cases",
        default="eval/test_cases.yaml",
        help="Path to test cases YAML file",
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to config file",
    )
    parser.add_argument(
        "--output",
        help="Optional path to write evaluation results as JSON",
    )
    args = parser.parse_args()

    results = run_evaluation(
        test_cases_path=args.test_cases,
        config_path=args.config,
    )

    if args.output:
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        log.info(f"Results written to {args.output}")

    print(json.dumps(results, indent=2))
    sys.exit(0 if results["regression_gate"]["passed"] else 1)
