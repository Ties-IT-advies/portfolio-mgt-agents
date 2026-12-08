"""Tests for calibrate_report.py — no model calls."""
import importlib.util
from pathlib import Path

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"


def _load_calibrate_report():
    spec = importlib.util.spec_from_file_location(
        "calibrate_report", _SCRIPTS / "calibrate_report.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_mod = _load_calibrate_report()


def _case_result(version="v9"):
    return {
        "case": "case-01",
        "version": version,
        "field_agreement": 1.0,
        "insufficient_to_sufficient": 0,
        "classification_match": True,
        "verdict_classification": "normal_project",
        "system_classification": "normal_project",
        "criteria_missing_evidence": [],
        "field_results": [{"id": "background", "match": True, "verdict": "sufficient", "system": "sufficient"}],
    }


def test_version_label_no_double_v(capsys):
    _mod._report([_case_result("v9")])
    out = capsys.readouterr().out
    assert "(v9)" in out
    assert "(vv9)" not in out


def test_version_label_v12(capsys):
    _mod._report([_case_result("v12")])
    out = capsys.readouterr().out
    assert "(v12)" in out
    assert "(vv12)" not in out
