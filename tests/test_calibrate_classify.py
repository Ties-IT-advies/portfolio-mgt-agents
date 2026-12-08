"""Tests for calibrate.py V3 — classification agreement and evidence checks.

No model calls; synthetic cases; injected assessments.
"""
import importlib.util
from pathlib import Path

import pytest
import yaml

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"

_V9_BODY = [
    "background", "objective", "sponsor", "people_involved",
    "costs", "budget", "benefits", "timelines", "risks",
]
_CRITERIA = ["change", "departments", "strategic_contribution", "complexity", "risk", "investment"]
_GROUPS = ["strategic_performance", "revenue_growth", "operational_excellence"]


def _load_calibrate():
    spec = importlib.util.spec_from_file_location("calibrate", _SCRIPTS / "calibrate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_mod = _load_calibrate()


def _make_assessment(classification: str = "normal_project", findings: dict | None = None) -> dict:
    """Build a minimal v9 assessment with the given classification and optional finding overrides."""
    if findings is None:
        findings = {}
    criteria = [
        {
            "criterion": c,
            "finding": findings.get(c, f"Finding for {c}."),
            "fields": [],
        }
        for c in _CRITERIA
    ]
    fields = [
        {
            "id": fid,
            "rating": "sufficient",
            "quote": f"Answer for {fid}.",
            "reason": f"Reason for {fid}.",
            "question": None,
        }
        for fid in _V9_BODY
    ]
    return {
        "template_version": "v9",
        "language": "en",
        "summary": "A concise summary.",
        "classification": {"level": classification, "criteria": criteria},
        "strategic_contribution": [
            {"group": g, "contribution": "not_stated", "explanation": None}
            for g in _GROUPS
        ],
        "missing_field_questions": [
            {"id": fid, "question": "What?"}
            for fid in ["strategic_contribution", "departments_involved", "complexity"]
        ],
        "fields": fields,
    }


def _make_case(parent: Path, name: str, classification: str = "normal_project") -> Path:
    case_dir = parent / name
    case_dir.mkdir()
    (case_dir / "idea.docx").touch()
    ratings = {fid: "sufficient" for fid in _V9_BODY}
    (case_dir / "verdict.yaml").write_text(
        yaml.dump({"fields": ratings, "classification": classification}), encoding="utf-8"
    )
    return case_dir


def _v9_answers():
    return {"fields": {fid: f"Answer for {fid}." for fid in _V9_BODY}}


def _run(tmp_path, classification_verdict, classification_system, findings=None):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    _make_case(cal_dir, "case-01", classification_verdict)
    out_dir = tmp_path / "runs"
    out_dir.mkdir()
    assessment = _make_assessment(classification_system, findings)
    return _mod.run_calibration(
        cal_dir, out_dir,
        runner=lambda _: (assessment, _v9_answers()),
        extractor=lambda _: _v9_answers(),
    )


def test_classification_match_recorded(tmp_path):
    results = _run(tmp_path, "normal_project", "normal_project")
    assert results[0]["classification_match"] is True
    assert results[0]["verdict_classification"] == "normal_project"


def test_classification_mismatch_recorded(tmp_path):
    results = _run(tmp_path, "portfolio_project", "normal_project")
    assert results[0]["classification_match"] is False


def test_no_missing_evidence_when_all_findings_present(tmp_path):
    results = _run(tmp_path, "normal_project", "normal_project")
    assert results[0]["criteria_missing_evidence"] == []


def test_missing_evidence_strategic_contribution(tmp_path):
    results = _run(tmp_path, "normal_project", "normal_project", findings={"strategic_contribution": ""})
    assert "strategic_contribution" in results[0]["criteria_missing_evidence"]


def test_missing_evidence_complexity_whitespace(tmp_path):
    results = _run(tmp_path, "normal_project", "normal_project", findings={"complexity": "   "})
    assert "complexity" in results[0]["criteria_missing_evidence"]


def test_missing_evidence_risk(tmp_path):
    results = _run(tmp_path, "normal_project", "normal_project", findings={"risk": ""})
    assert "risk" in results[0]["criteria_missing_evidence"]


def test_investment_missing_flagged_for_portfolio_project(tmp_path):
    results = _run(tmp_path, "portfolio_project", "portfolio_project", findings={"investment": ""})
    assert "investment" in results[0]["criteria_missing_evidence"]


def test_investment_missing_not_flagged_for_normal_project(tmp_path):
    results = _run(tmp_path, "normal_project", "normal_project", findings={"investment": ""})
    assert "investment" not in results[0]["criteria_missing_evidence"]


def test_exit_nonzero_classification_mismatch(tmp_path, capsys):
    """Single case with classification mismatch (0% agreement) triggers FAIL."""
    results = _run(tmp_path, "portfolio_project", "normal_project")
    code = _mod._report(results)
    assert code == 1
    assert "FAIL" in capsys.readouterr().out


def test_exit_nonzero_missing_evidence(tmp_path, capsys):
    """Missing evidence for a required criterion triggers FAIL."""
    results = _run(tmp_path, "normal_project", "normal_project", findings={"risk": ""})
    code = _mod._report(results)
    assert code == 1
    assert "FAIL" in capsys.readouterr().out


def test_exit_zero_all_ok(tmp_path, capsys):
    """Full classification agreement + all evidence present exits 0."""
    results = _run(tmp_path, "normal_project", "normal_project")
    code = _mod._report(results)
    assert code == 0
