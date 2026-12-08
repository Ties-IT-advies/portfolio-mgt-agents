"""Acceptance check: measure how many proposals the PM accepted in Word.

Reads reviewed-final.docx (tracked changes already resolved) and the
case's latest proposals.json from calibration-runs/, then classifies
each proposal as accepted, rejected, or edited.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_ACCEPTANCE_THRESHOLD = 0.70


def _find_latest_proposals(
    runs_dir: Path, case_name: str, before_ts: float
) -> tuple[str, Path | None]:
    """Return the newest proposals.json whose run timestamp is not later than before_ts.

    Returns (status, path):
      'ok'              — found a qualifying path
      'no_proposals'    — no run directories with proposals for this case
      'no_matching_run' — runs exist but all are newer than before_ts
    """
    if not runs_dir.exists():
        return "no_proposals", None
    any_run_found = False
    for run_dir in sorted(runs_dir.iterdir(), reverse=True):
        if not run_dir.is_dir():
            continue
        try:
            run_ts = (
                datetime.strptime(run_dir.name, "%Y%m%dT%H%M%SZ")
                .replace(tzinfo=timezone.utc)
                .timestamp()
            )
        except ValueError:
            continue
        candidate = run_dir / case_name / "idea.proposals.json"
        if not candidate.exists():
            continue
        any_run_found = True
        if run_ts > before_ts:
            continue
        return "ok", candidate
    if any_run_found:
        return "no_matching_run", None
    return "no_proposals", None


def classify_proposal(proposal: dict, field_text: dict) -> str:
    """Return 'accepted', 'rejected', or 'edited' for one proposal.

    accepted: replacement present AND (original absent OR original is a substring of replacement)
    rejected: original still present in the field
    edited:   PM modified the text in some other way
    """
    fid = proposal["field"]
    text = field_text.get(fid, "")
    original = proposal["original"]
    replacement = proposal["replacement"]
    if replacement in text and (original not in text or original in replacement):
        return "accepted"
    if original in text:
        return "rejected"
    return "edited"


def _check_case(case_dir: Path, runs_dir: Path, extractor) -> dict:
    case_name = case_dir.name
    reviewed_path = case_dir / "reviewed-final.docx"

    if not reviewed_path.exists():
        return {"case": case_name, "status": "pending"}

    reviewed_mtime = reviewed_path.stat().st_mtime
    status, proposals_path = _find_latest_proposals(runs_dir, case_name, reviewed_mtime)
    if proposals_path is None:
        return {"case": case_name, "status": status}

    with proposals_path.open(encoding="utf-8") as fh:
        proposals_data = json.load(fh)

    proposals = proposals_data.get("proposals", [])
    if not proposals:
        return {
            "case": case_name, "status": "ok",
            "accepted": 0, "rejected": 0, "edited": 0, "acceptance_rate": 1.0,
        }

    answers = extractor(reviewed_path)
    field_text = answers.get("fields", {})

    counts: dict[str, int] = {"accepted": 0, "rejected": 0, "edited": 0}
    for proposal in proposals:
        verdict = classify_proposal(proposal, field_text)
        counts[verdict] += 1

    total = len(proposals)
    return {
        "case": case_name,
        "status": "ok",
        **counts,
        "acceptance_rate": counts["accepted"] / total,
    }


def _load_cases(calibration_dir: Path) -> list[Path]:
    if not calibration_dir.exists():
        return []
    return sorted(
        p for p in calibration_dir.iterdir()
        if p.is_dir() and (p / "idea.docx").exists()
    )


def run_acceptance(
    calibration_dir: Path,
    runs_dir: Path,
    extractor=None,
) -> list[dict]:
    """Run acceptance check on all cases; return case result dicts."""
    if extractor is None:
        _scripts = Path(__file__).parent
        if str(_scripts) not in sys.path:
            sys.path.insert(0, str(_scripts))
        from extract_idea import extract as extractor  # noqa: F811

    cases = _load_cases(calibration_dir)
    return [_check_case(c, runs_dir, extractor) for c in cases]
