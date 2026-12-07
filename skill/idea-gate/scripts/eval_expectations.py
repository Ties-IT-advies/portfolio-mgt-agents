"""Compare eval run ratings against expectations and check questions."""
from pathlib import Path

import yaml

_REPO_ROOT = Path(__file__).parent.parent.parent.parent
_EXPECTATIONS_DIR = _REPO_ROOT / "tests" / "fixtures" / "expectations"
_FIELDS_PATH = Path(__file__).parent.parent / "fields.yaml"


def _v12_only_field_ids() -> set[str]:
    """Return body field ids present in v12 but not in v9."""
    with _FIELDS_PATH.open(encoding="utf-8") as f:
        registry = yaml.safe_load(f)["fields"]
    return {
        field["id"]
        for field in registry
        if field.get("section") == "body"
        and "v12" in field.get("versions", [])
        and "v9" not in field.get("versions", [])
    }


def load_expectations(fixture_path: Path) -> dict | None:
    """Return expectations dict or None if no expectations file exists.

    Returns: {template_version: str|None, fields: {field_id: rating}}
    """
    exp_file = _EXPECTATIONS_DIR / f"{fixture_path.stem}.yaml"
    if not exp_file.exists():
        return None
    with exp_file.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not data:
        return {"template_version": None, "fields": {}}
    return {
        "template_version": data.get("template_version"),
        "fields": data.get("fields") or {},
    }


def check_run(assessment: dict, exp: dict) -> dict:
    """Compare assessment ratings and version against expectations.

    exp: {template_version: str|None, fields: {field_id: rating}}
    Returns counts, version check results, and mismatch details.
    """
    fields_map = {f["id"]: f for f in assessment.get("fields", [])}
    fields_exp = exp.get("fields") or {}
    expected_version = exp.get("template_version")

    ratings_matched = 0
    mismatches = []
    v8_mismatches = []

    for field_id, expected_rating in fields_exp.items():
        field = fields_map.get(field_id)
        if field is None:
            mismatches.append(f"{field_id}: missing from assessment")
            continue
        actual_rating = field.get("rating", "")
        if actual_rating == expected_rating:
            ratings_matched += 1
        else:
            mismatches.append(
                f"{field_id}: expected {expected_rating!r}, got {actual_rating!r}"
            )

    insufficient_fields = [
        f for f in assessment.get("fields", [])
        if f.get("rating") == "insufficient"
    ]
    questions_ok = sum(
        1 for f in insufficient_fields
        if isinstance(f.get("question"), str) and f["question"].strip()
    )
    for f in insufficient_fields:
        if not (isinstance(f.get("question"), str) and f["question"].strip()):
            mismatches.append(f"{f['id']}: insufficient without question")

    version_ok = None
    missing_covered = None
    missing_total = None

    if expected_version is not None:
        actual_version = assessment.get("template_version", "")
        version_ok = actual_version == expected_version
        if not version_ok:
            v8_mismatches.append(
                f"template_version: expected {expected_version!r}, got {actual_version!r}"
            )
        if expected_version == "v9":
            v12_only = _v12_only_field_ids()
            mfq = assessment.get("missing_field_questions") or []
            actual_ids = {
                entry["id"]
                for entry in mfq
                if isinstance(entry, dict) and "id" in entry
            }
            missing_total = len(v12_only)
            missing_covered = len(v12_only & actual_ids)
            for fid in sorted(v12_only - actual_ids):
                v8_mismatches.append(
                    f"{fid}: v12-only field not in missing_field_questions"
                )

    return {
        "ratings_matched": ratings_matched,
        "ratings_total": len(fields_exp),
        "questions_ok": questions_ok,
        "questions_total": len(insufficient_fields),
        "version_ok": version_ok,
        "missing_covered": missing_covered,
        "missing_total": missing_total,
        "mismatches": mismatches,
        "v8_mismatches": v8_mismatches,
    }


def format_run_v7(exp: dict) -> str:
    """Return a formatted V7 detail block for one run's expectations result."""
    lines = [
        f"  V7 {exp['ratings_matched']}/{exp['ratings_total']} ratings, "
        f"{exp['questions_ok']}/{exp['questions_total']} questioned"
    ]
    lines.extend(f"    {m}" for m in exp["mismatches"])
    return "\n".join(lines)


def format_run_v8(exp: dict) -> str:
    """Return a formatted V8 line for one run; empty string if no version check."""
    if exp.get("version_ok") is None:
        return ""
    v_status = "✓" if exp["version_ok"] else "✗"
    summary = f"  V8: version {v_status}"
    if exp.get("missing_total") is not None:
        mq_ok = exp["missing_covered"] == exp["missing_total"]
        summary += (
            f", missing_questions={exp['missing_covered']}/{exp['missing_total']}"
            f" {'✓' if mq_ok else '✗'}"
        )
    lines = [summary]
    lines.extend(f"    {m}" for m in (exp.get("v8_mismatches") or []))
    return "\n".join(lines)


def summarize(results: list[dict]) -> tuple[str | None, bool]:
    """Aggregate V7 metrics across results; return (summary_line_or_None, ok)."""
    v7_runs = [r for r in results if r.get("expectations") is not None]
    if not v7_runs:
        return None, True
    rm = sum(r["expectations"]["ratings_matched"] for r in v7_runs)
    rt = sum(r["expectations"]["ratings_total"] for r in v7_runs)
    qo = sum(r["expectations"]["questions_ok"] for r in v7_runs)
    qt = sum(r["expectations"]["questions_total"] for r in v7_runs)
    return f"V7: {rm}/{rt} ratings matched, {qo}/{qt} questioned", rm == rt and qo == qt


def summarize_v8(results: list[dict]) -> tuple[str | None, bool]:
    """Aggregate V8 metrics across results; return (summary_line_or_None, ok)."""
    v8_runs = [
        r for r in results
        if r.get("expectations") is not None
        and r["expectations"].get("version_ok") is not None
    ]
    if not v8_runs:
        return None, True
    correct = sum(1 for r in v8_runs if r["expectations"]["version_ok"])
    total_versions = len(v8_runs)
    mq_runs = [
        r for r in v8_runs if r["expectations"].get("missing_total") is not None
    ]
    mq_covered = sum(r["expectations"]["missing_covered"] for r in mq_runs)
    mq_total = sum(r["expectations"]["missing_total"] for r in mq_runs)
    line = (
        f"V8: {correct}/{total_versions} versions correct, "
        f"{mq_covered}/{mq_total} missing fields questioned"
    )
    return line, correct == total_versions and mq_covered == mq_total
