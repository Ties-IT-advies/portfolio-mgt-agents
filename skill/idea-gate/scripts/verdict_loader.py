"""Load and validate a calibration verdict.yaml file."""
from pathlib import Path

import yaml

VALID_RATINGS = frozenset({"sufficient", "point_of_attention", "insufficient"})
VALID_CLASSIFICATIONS = frozenset({"not_a_project", "normal_project", "portfolio_project"})


def load_verdict(path: Path, body_field_ids: list[str]) -> dict:
    """Load verdict.yaml; raise ValueError with one message per violation if invalid.

    Returns {"fields": {id: rating}, "classification": str, "notes": str|None}.
    """
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    errors = []

    fields_raw = data.get("fields")
    if fields_raw is None:
        errors.append("'fields' key is required")
    elif not isinstance(fields_raw, dict):
        errors.append("'fields' must be a mapping of field_id: rating")
    else:
        expected = set(body_field_ids)
        actual = set(fields_raw.keys())
        for fid in sorted(expected - actual):
            errors.append(f"'fields.{fid}' is missing for this template version")
        for fid in sorted(actual - expected):
            errors.append(f"'fields.{fid}' is not a body field of this template version")
        for fid, rating in sorted(fields_raw.items()):
            if fid in expected and rating not in VALID_RATINGS:
                errors.append(
                    f"'fields.{fid}' has invalid rating {rating!r}; "
                    f"expected one of: {', '.join(sorted(VALID_RATINGS))}"
                )

    classification = data.get("classification")
    if classification is None:
        errors.append("'classification' key is required")
    elif classification not in VALID_CLASSIFICATIONS:
        errors.append(
            f"'classification' has invalid value {classification!r}; "
            f"expected one of: {', '.join(sorted(VALID_CLASSIFICATIONS))}"
        )

    if errors:
        raise ValueError("\n".join(errors))

    return {
        "fields": dict(fields_raw),
        "classification": classification,
        "notes": data.get("notes"),
    }
