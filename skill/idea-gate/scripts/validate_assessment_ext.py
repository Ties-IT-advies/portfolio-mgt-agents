"""Validate summary, classification and strategic_contribution keys.

Library: from validate_assessment_ext import validate_classification_section
"""
from __future__ import annotations

from pathlib import Path

import yaml

_LOCALES_DIR = Path(__file__).parent.parent / "locales"
_VALID_LEVELS = frozenset({"not_a_project", "normal_project", "portfolio_project"})
_CRITERIA_ORDER = [
    "change", "departments", "strategic_contribution",
    "complexity", "risk", "investment",
]
_VALID_CONTRIBUTIONS = frozenset({"contributes", "no_contribution", "not_stated"})
_SUMMARY_MAX_WORDS = 80


def _objective_group_order() -> list[str]:
    en_path = _LOCALES_DIR / "en.yaml"
    with en_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    objectives = (
        data.get("fields", {})
        .get("strategic_contribution", {})
        .get("objectives", {})
    )
    return list(objectives.keys())


def _check_summary(assessment: dict) -> list[str]:
    violations = []
    if "summary" not in assessment:
        violations.append("rule 8: 'summary' key is absent")
        return violations
    summary = assessment["summary"]
    if not isinstance(summary, str) or not summary.strip():
        violations.append("rule 8: 'summary' must be a non-empty string")
        return violations
    word_count = len(summary.split())
    if word_count > _SUMMARY_MAX_WORDS:
        violations.append(
            f"rule 8: 'summary' has {word_count} words; maximum is {_SUMMARY_MAX_WORDS}"
        )
    return violations


def _check_classification(assessment: dict) -> list[str]:
    violations = []
    if "classification" not in assessment:
        violations.append("rule 9: 'classification' key is absent")
        return violations
    cls = assessment["classification"]
    if not isinstance(cls, dict):
        violations.append("rule 9: 'classification' must be an object")
        return violations

    level = cls.get("level", "")
    if level not in _VALID_LEVELS:
        violations.append(
            f"rule 9: classification.level {level!r} is not one of {sorted(_VALID_LEVELS)}"
        )

    if "criteria" not in cls:
        violations.append("rule 9: 'classification.criteria' key is absent")
        return violations

    criteria = cls["criteria"]
    if not isinstance(criteria, list):
        violations.append("rule 9: 'classification.criteria' must be a list")
        return violations

    actual_ids = [
        e.get("criterion", "") for e in criteria if isinstance(e, dict)
    ]
    expected_set = set(_CRITERIA_ORDER)

    for cid, entry in zip(actual_ids, criteria):
        if cid not in expected_set:
            violations.append(f"rule 9: unknown criterion {cid!r}")
            continue
        finding = entry.get("finding", "")
        if not isinstance(finding, str) or not finding.strip():
            violations.append(f"rule 9: criterion {cid!r} has empty finding")

    seen: dict[str, int] = {}
    for cid in actual_ids:
        seen[cid] = seen.get(cid, 0) + 1
    for cid, count in seen.items():
        if count > 1:
            violations.append(f"rule 9: duplicate criterion {cid!r}")

    for cid in _CRITERIA_ORDER:
        if cid not in set(actual_ids):
            violations.append(f"rule 9: criterion {cid!r} is missing")

    unique_actual = list(dict.fromkeys(c for c in actual_ids if c in expected_set))
    if unique_actual != _CRITERIA_ORDER:
        violations.append(
            f"rule 9: criteria order is wrong; "
            f"expected {_CRITERIA_ORDER}, got {unique_actual}"
        )

    return violations


def _check_strategic_contribution(assessment: dict) -> list[str]:
    violations = []
    version = assessment.get("template_version", "")
    is_v9 = version == "v9"

    if "strategic_contribution" not in assessment:
        violations.append("rule 10: 'strategic_contribution' key is absent")
        return violations

    entries = assessment["strategic_contribution"]
    if not isinstance(entries, list):
        violations.append("rule 10: 'strategic_contribution' must be a list")
        return violations

    expected_groups = _objective_group_order()
    actual_groups = [e.get("group", "") for e in entries if isinstance(e, dict)]
    expected_set = set(expected_groups)

    for group, entry in zip(actual_groups, entries):
        if not isinstance(entry, dict):
            continue
        if group not in expected_set:
            violations.append(f"rule 10: unknown group {group!r}")
            continue
        contribution = entry.get("contribution", "")
        if contribution not in _VALID_CONTRIBUTIONS:
            violations.append(
                f"rule 10: group {group!r} contribution {contribution!r} is not valid"
            )
        if is_v9 and contribution != "not_stated":
            violations.append(
                f"rule 10: v9 assessment; group {group!r} must be 'not_stated'"
            )
        explanation = entry.get("explanation")
        if contribution == "not_stated":
            if explanation is not None:
                violations.append(
                    f"rule 10: group {group!r} is 'not_stated'; explanation must be null"
                )
        else:
            if not isinstance(explanation, str) or not explanation.strip():
                violations.append(
                    f"rule 10: group {group!r} has non-'not_stated' contribution; "
                    "explanation must be non-empty"
                )

    seen: dict[str, int] = {}
    for g in actual_groups:
        seen[g] = seen.get(g, 0) + 1
    for g, count in seen.items():
        if count > 1:
            violations.append(f"rule 10: duplicate group {g!r}")

    for g in expected_groups:
        if g not in set(actual_groups):
            violations.append(f"rule 10: group {g!r} is missing")

    unique_actual = list(
        dict.fromkeys(g for g in actual_groups if g in expected_set)
    )
    if unique_actual != expected_groups:
        violations.append(
            f"rule 10: group order is wrong; "
            f"expected {expected_groups}, got {unique_actual}"
        )

    return violations


def validate_classification_section(assessment: dict) -> list[str]:
    """Validate summary, classification and strategic_contribution; return violations."""
    violations = []
    violations.extend(_check_summary(assessment))
    violations.extend(_check_classification(assessment))
    violations.extend(_check_strategic_contribution(assessment))
    return violations
