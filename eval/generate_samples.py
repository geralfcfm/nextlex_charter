"""
eval/generate_samples.py — Generate examples/sample_outputs.md from test_cases.yaml.

DO NOT edit examples/sample_outputs.md by hand. Re-run this script to regenerate it.

Usage:
    python eval/generate_samples.py [--config config.yaml] [--output PATH]
"""

import argparse
import json
import sys
import textwrap
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent))

from query import answer
from render import render

_FAILURE_LABELS = {
    "none": "Answered",
    "weak_retrieval": "Weak Retrieval",
    "insufficient_evidence": "Insufficient Evidence",
    "ambiguous_question": "Ambiguous Question",
    "conflicting_sources": "Conflicting Sources",
    "out_of_scope": "Out of Scope",
}


def _section_label(output: dict) -> str:
    failure_mode = output.get("failure_mode", "none")
    if failure_mode == "none":
        confidence = output.get("confidence", "")
        if confidence == "high":
            return "Answered — High Confidence"
        return "Answered"
    return _FAILURE_LABELS.get(failure_mode, failure_mode.replace("_", " ").title())


def _build_section(index: int, tc: dict, text_output: str, json_output: dict) -> str:
    label = _section_label(json_output)
    lines = []

    lines.append(f"## Query {index} — {label} (`{tc['id']}`)")
    lines.append("")
    lines.append(f"**Query:** {tc['query']}")
    lines.append("")
    lines.append("**Output:**")
    lines.append("```")
    lines.append(text_output.rstrip())
    lines.append("```")
    lines.append("")
    lines.append("**JSON output:**")
    lines.append("```json")
    lines.append(json.dumps(json_output, indent=2))
    lines.append("```")

    notes = (tc.get("notes") or "").strip()
    if notes:
        wrapped = textwrap.fill(notes, width=80)
        lines.append("")
        lines.append(f"*{wrapped}*")

    lines.append("")
    lines.append("---")
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate examples/sample_outputs.md from eval/test_cases.yaml"
    )
    parser.add_argument("--config", default="config.yaml", help="Path to config.yaml")
    parser.add_argument(
        "--output",
        default=None,
        help="Output path (default: examples/sample_outputs.md)",
    )
    args = parser.parse_args()

    root = Path(__file__).parent.parent
    test_cases_path = root / "eval" / "test_cases.yaml"
    output_path = Path(args.output) if args.output else root / "examples" / "sample_outputs.md"

    with open(test_cases_path) as f:
        data = yaml.safe_load(f)

    corpus = data.get("corpus", "unknown")
    version = data.get("version", "unknown")
    test_cases = data["test_cases"]

    print(
        f"Loaded {len(test_cases)} test cases from {test_cases_path} "
        f"(version {version}, corpus: {corpus})",
        flush=True,
    )

    sections = []
    errors = []

    for i, tc in enumerate(test_cases, start=1):
        print(f"  [{i}/{len(test_cases)}] {tc['id']}: {tc['query'][:70]}", flush=True)
        try:
            json_output = answer(tc["query"], config_path=args.config, return_json=True)
            text_output = render(json_output)
        except Exception as e:
            msg = f"    ERROR running {tc['id']}: {e}"
            print(msg, flush=True)
            errors.append(msg)
            continue

        sections.append(_build_section(i, tc, text_output, json_output))
        print(f"    ok — failure_mode={json_output.get('failure_mode')}, confidence={json_output.get('confidence')}", flush=True)

    if errors:
        print(f"\n{len(errors)} test case(s) failed. Aborting — output not written.", flush=True)
        sys.exit(1)

    header = f"""\
<!-- THIS FILE IS GENERATED. Do not edit by hand.
     Regenerate: python eval/generate_samples.py
     Source:     eval/test_cases.yaml (version {version}) -->

# Sample Queries and Outputs

Representative queries and grounded outputs from the Nextlex legal research prototype.
Corpus: {corpus}.

---

"""

    output_path.write_text(header + "\n".join(sections), encoding="utf-8")
    print(f"\nWrote {len(test_cases)} queries to {output_path}")


if __name__ == "__main__":
    main()
