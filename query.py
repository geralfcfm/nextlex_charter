"""
query.py — Query pipeline orchestrator.

Ties together retrieval → generation → verification → rendering.
This is the single entry point for answering an attorney's question.

Pipeline:
    query → Retriever.retrieve() → generation.generate() → verification.verify()
          → render.render() → attorney-readable output
"""

import argparse
import json
import logging
import sys

import yaml

from generation import generate
from render import render
from retrieval import Retriever
from verification import verify

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)


def load_config(path: str = "config.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def answer(
    query: str,
    config_path: str = "config.yaml",
    return_json: bool = False,
) -> str | dict:
    """
    Answer a legal question end-to-end.

    Args:
        query: Natural language legal question from the attorney
        config_path: Path to config.yaml
        return_json: If True, return the raw verified JSON dict instead of rendered text

    Returns:
        Attorney-readable string (default) or verified output dict (if return_json=True)
    """
    if not query.strip():
        raise ValueError("Query must not be empty")

    config = load_config(config_path)

    # Step 1: Retrieve relevant chunks
    retriever = Retriever(config)
    retrieval_result = retriever.retrieve(query)
    chunks = retrieval_result.chunks

    log.info(
        f"Retrieved {retrieval_result.retrieved_count} candidates, "
        f"reranked {retrieval_result.reranked_count}"
    )

    # Step 2: Run generation pipeline (stages 1 and 2)
    generation_output = generate(
        query=query,
        chunks=chunks,
        config_path=config_path,
    )

    # Pre-generation failures return a complete response — skip verification
    if "_raw_response" not in generation_output:
        log.info(f"Returning pre-generation failure: {generation_output['failure_mode']}")
        if return_json:
            return generation_output
        return render(generation_output)

    # Step 3: Post-generation verification (stage 3)
    raw_response = generation_output["_raw_response"]
    verified_output = verify(
        raw_response=raw_response,
        retrieved_chunks=chunks,
        config_path=config_path,
    )

    log.info(
        f"Query complete — failure_mode={verified_output.get('failure_mode', 'none')}, "
        f"confidence={verified_output.get('confidence', 'n/a')}"
    )

    if return_json:
        return verified_output

    return render(verified_output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Ask a legal question over the ingested document corpus"
    )
    parser.add_argument(
        "--question",
        required=True,
        help="Natural language legal question",
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to config file",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output raw verified JSON instead of rendered text",
    )
    args = parser.parse_args()

    try:
        result = answer(
            query=args.question,
            config_path=args.config,
            return_json=args.json,
        )
    except FileNotFoundError as e:
        log.error(f"Setup error: {e}. Have you run ingest.py first?")
        sys.exit(1)
    except ValueError as e:
        log.error(f"Invalid input: {e}")
        sys.exit(1)

    if isinstance(result, dict):
        print(json.dumps(result, indent=2))
    else:
        print(result)
