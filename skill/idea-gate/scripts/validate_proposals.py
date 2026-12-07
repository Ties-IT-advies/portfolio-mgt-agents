"""Validate a proposals JSON against an answers JSON.

CLI: python validate_proposals.py <dir>/<stem>
Library: from validate_proposals import validate
"""
import json
import sys
from pathlib import Path

import yaml

_FIELDS_FILE = Path(__file__).parent.parent / "fields.yaml"
_VALID_LANGUAGES = frozenset({"en", "nl"})
_PROPOSAL_KEYS = frozenset({"id", "field", "original", "replacement", "reason"})
_QUESTION_KEYS = frozenset({"field", "question"})


def _load_body_field_ids() -> frozenset[str]:
    with _FIELDS_FILE.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return frozenset(
        entry["id"]
        for entry in data.get("fields", [])
        if entry.get("section") == "body"
    )


def _check_top_level(proposals: dict) -> list[str]:
    violations = []
    for key in ("source", "language", "proposals", "questions"):
        if key not in proposals:
            violations.append(f"missing top-level key: {key!r}")
    language = proposals.get("language", "")
    if language and language not in _VALID_LANGUAGES:
        violations.append(f"language {language!r} must be 'en' or 'nl'")
    return violations


def _check_proposal_structure(proposal: object, index: int) -> list[str]:
    if not isinstance(proposal, dict):
        return [f"proposals[{index}] is not an object"]
    violations = []
    missing = _PROPOSAL_KEYS - proposal.keys()
    for key in sorted(missing):
        violations.append(f"proposals[{index}] missing key {key!r}")
    for key in ("original", "replacement", "reason"):
        val = proposal.get(key)
        if key not in missing and (not isinstance(val, str) or not val.strip()):
            violations.append(f"proposals[{index}] {key!r} must be a non-empty string")
    return violations


def _check_question_structure(question: object, index: int) -> list[str]:
    if not isinstance(question, dict):
        return [f"questions[{index}] is not an object"]
    violations = []
    missing = _QUESTION_KEYS - question.keys()
    for key in sorted(missing):
        violations.append(f"questions[{index}] missing key {key!r}")
    val = question.get("question")
    if "question" not in missing and (not isinstance(val, str) or not val.strip()):
        violations.append(f"questions[{index}] 'question' must be a non-empty string")
    return violations


def _find_span(original: str, answer: str, label: str) -> tuple[tuple[int, int] | None, list[str]]:
    count = answer.count(original)
    if count == 0:
        return None, [f"{label}: 'original' not found verbatim in field answer"]
    if count > 1:
        return None, [f"{label}: 'original' occurs {count} times; must occur exactly once"]
    start = answer.index(original)
    return (start, start + len(original)), []


def _check_overlaps(spans: list[tuple[tuple[int, int], str]]) -> list[str]:
    sorted_spans = sorted(spans, key=lambda x: x[0][0])
    violations = []
    for i in range(len(sorted_spans) - 1):
        (a_start, a_end), a_label = sorted_spans[i]
        (b_start, _), b_label = sorted_spans[i + 1]
        if b_start < a_end:
            violations.append(
                f"proposals overlap in field: {a_label} and {b_label} share a span"
            )
    return violations


def validate(proposals: dict, answers: dict) -> list[str]:
    """Return a list of violation strings; empty list means valid."""
    violations = _check_top_level(proposals)
    if any("missing top-level key" in v for v in violations):
        return violations

    body_fields = _load_body_field_ids()
    answers_map = answers.get("fields", {})
    proposal_list = proposals.get("proposals", [])
    question_list = proposals.get("questions", [])

    ids_seen: dict[str, int] = {}
    field_spans: dict[str, list[tuple[tuple[int, int], str]]] = {}

    for i, proposal in enumerate(proposal_list):
        label = f"proposals[{i}]"
        struct_violations = _check_proposal_structure(proposal, i)
        violations.extend(struct_violations)
        if struct_violations:
            continue

        pid = proposal["id"]
        field = proposal["field"]
        original = proposal["original"]
        replacement = proposal["replacement"]

        if pid in ids_seen:
            violations.append(f"{label} id {pid!r} duplicates proposals[{ids_seen[pid]}]")
        else:
            ids_seen[pid] = i

        if field not in body_fields:
            violations.append(f"{label} field {field!r} is not a body field in fields.yaml")
            continue

        answer = answers_map.get(field, "")
        span, span_violations = _find_span(original, answer, label)
        violations.extend(span_violations)

        if span is not None:
            field_spans.setdefault(field, []).append((span, label))

        if original.strip() == replacement.strip():
            violations.append(f"{label} 'replacement' must differ from 'original'")

    for field, spans in field_spans.items():
        violations.extend(_check_overlaps(spans))

    for i, question in enumerate(question_list):
        label = f"questions[{i}]"
        struct_violations = _check_question_structure(question, i)
        violations.extend(struct_violations)
        if not struct_violations:
            field = question.get("field", "")
            if field not in body_fields:
                violations.append(f"{label} field {field!r} is not a body field in fields.yaml")

    return violations


def main() -> int:
    from cli_utils import configure_utf8_streams
    configure_utf8_streams()

    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <dir>/<stem>", file=sys.stderr)
        return 2

    stem = Path(sys.argv[1])
    proposals_path = stem.parent / (stem.name + ".proposals.json")
    answers_path = stem.parent / (stem.name + ".answers.json")

    with proposals_path.open(encoding="utf-8") as f:
        proposals = json.load(f)
    with answers_path.open(encoding="utf-8") as f:
        answers = json.load(f)

    violations = validate(proposals, answers)
    if violations:
        for v in violations:
            print(v)
        return 1

    n = len(proposals.get("proposals", []))
    q = len(proposals.get("questions", []))
    print(f"valid: {n} proposal(s), {q} question(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
