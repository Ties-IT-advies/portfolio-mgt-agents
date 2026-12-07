"""Rule 7: validate missing_field_questions for template version gaps."""
from pathlib import Path

import yaml

_FIELDS_FILE = Path(__file__).parent.parent / "fields.yaml"


def _load_fields() -> list[dict]:
    with _FIELDS_FILE.open(encoding="utf-8") as f:
        return yaml.safe_load(f).get("fields", [])


def _newest_version(fields: list[dict]) -> str:
    """Return the last version encountered across all field entries."""
    seen: dict[str, None] = {}
    for entry in fields:
        for v in entry.get("versions", []):
            seen[v] = None
    return list(seen)[-1] if seen else ""


def _gap_field_ids(version: str, fields: list[dict]) -> list[str]:
    """Body field ids in newest version but absent from `version`, in registry order."""
    newest = _newest_version(fields)
    if version == newest:
        return []
    version_field_ids = {
        entry["id"]
        for entry in fields
        if entry.get("section") == "body" and version in entry.get("versions", [])
    }
    return [
        entry["id"]
        for entry in fields
        if entry.get("section") == "body"
        and newest in entry.get("versions", [])
        and entry["id"] not in version_field_ids
    ]


def check_missing_field_questions(assessment: dict) -> list[str]:
    """Rule 7: validate missing_field_questions key content."""
    violations = []
    version = assessment.get("template_version", "")

    if "missing_field_questions" not in assessment:
        violations.append("rule 7: 'missing_field_questions' key is absent")
        return violations

    questions = assessment["missing_field_questions"]
    if not isinstance(questions, list):
        violations.append("rule 7: 'missing_field_questions' must be a list")
        return violations

    all_fields = _load_fields()
    expected_ids = _gap_field_ids(version, all_fields)

    if not expected_ids:
        if questions:
            violations.append(
                f"rule 7: {version!r} has no missing fields; "
                "'missing_field_questions' must be an empty list"
            )
        return violations

    actual_ids = []
    for entry in questions:
        if not isinstance(entry, dict):
            violations.append("rule 7: each question entry must be an object")
            continue
        qid = entry.get("id", "")
        actual_ids.append(qid)
        q = entry.get("question", "")
        if not isinstance(q, str) or not q.strip():
            violations.append(
                f"rule 7: field {qid!r} has an empty or missing question"
            )

    seen_counts: dict[str, int] = {}
    for aid in actual_ids:
        seen_counts[aid] = seen_counts.get(aid, 0) + 1
    for aid, count in seen_counts.items():
        if count > 1:
            violations.append(f"rule 7: duplicate question for field {aid!r}")

    expected_set = set(expected_ids)
    actual_set = set(actual_ids)

    for eid in expected_ids:
        if eid not in actual_set:
            violations.append(f"rule 7: missing question for field {eid!r}")

    for aid in actual_ids:
        if aid not in expected_set:
            violations.append(
                f"rule 7: unexpected field {aid!r} in 'missing_field_questions'"
            )

    unique_actual = list(dict.fromkeys(aid for aid in actual_ids if aid in expected_set))
    if unique_actual != expected_ids:
        violations.append(
            f"rule 7: question order is wrong; "
            f"expected {expected_ids}, got {unique_actual}"
        )

    return violations
