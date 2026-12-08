"""Tests for reference_cases.py — no model calls; synthetic cases; injected extractor."""
from __future__ import annotations

import importlib.util
import os
import subprocess
from pathlib import Path

import yaml

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"
_SCRIPT = _SCRIPTS / "reference_cases.py"

_V9_BODY = [
    "background", "objective", "sponsor", "people_involved",
    "costs", "budget", "benefits", "timelines", "risks",
]


def _load_module():
    spec = importlib.util.spec_from_file_location("reference_cases", _SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_mod = _load_module()


def _make_case(parent: Path, name: str, ratings: dict | None = None) -> Path:
    case_dir = parent / name
    case_dir.mkdir()
    (case_dir / "idea.docx").touch()
    r = ratings or {fid: "sufficient" for fid in _V9_BODY}
    (case_dir / "verdict.yaml").write_text(
        yaml.dump({"fields": r, "classification": "normal_project"}), encoding="utf-8"
    )
    return case_dir


def _v9_answers():
    return {"fields": {fid: f"Answer for {fid}." for fid in _V9_BODY}}


def _extractor(_path):
    return _v9_answers()


def test_lists_cases(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    _make_case(cal_dir, "case-01")
    _make_case(cal_dir, "case-02")
    result = _mod.list_reference_cases(cal_dir, extractor=_extractor)
    assert result is not None
    assert "case-01" in result
    assert "case-02" in result


def test_exclude_doc_skips_matching_case(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    case1 = _make_case(cal_dir, "case-01")
    _make_case(cal_dir, "case-02")
    exclude = case1 / "idea.docx"
    result = _mod.list_reference_cases(cal_dir, exclude_doc=exclude, extractor=_extractor)
    assert result is not None
    assert "case-01" not in result
    assert "case-02" in result


def test_max_limits_number_of_cases(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    for i in range(1, 4):
        _make_case(cal_dir, f"case-{i:02d}")
    result = _mod.list_reference_cases(cal_dir, max_cases=1, extractor=_extractor)
    assert result is not None
    assert result.count("== Reference case:") == 1


def test_empty_calibration_dir_returns_none(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    result = _mod.list_reference_cases(cal_dir, extractor=_extractor)
    assert result is None


def test_no_config_dir_returns_none(tmp_path):
    result = _mod.list_reference_cases(tmp_path / "nonexistent", extractor=_extractor)
    assert result is None


def test_all_excluded_returns_none(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    case1 = _make_case(cal_dir, "case-01")
    exclude = case1 / "idea.docx"
    result = _mod.list_reference_cases(cal_dir, exclude_doc=exclude, extractor=_extractor)
    assert result is None


def test_cli_no_cases_prints_note(tmp_path):
    env = os.environ.copy()
    env["PMA_CONFIG_DIR"] = str(tmp_path)
    result = subprocess.run(
        ["python", str(_SCRIPT)],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0
    assert "No reference cases available" in result.stdout


def test_output_includes_field_answers_and_ratings(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    ratings = {fid: "sufficient" for fid in _V9_BODY}
    ratings["background"] = "point_of_attention"
    _make_case(cal_dir, "case-01", ratings)
    result = _mod.list_reference_cases(cal_dir, extractor=_extractor)
    assert result is not None
    assert "background: point_of_attention" in result
    assert "classification: normal_project" in result
    assert "Answer for background" in result


def test_pma_exclude_case_env_excludes_case(tmp_path, monkeypatch):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    _make_case(cal_dir, "case-01")
    _make_case(cal_dir, "case-02")
    monkeypatch.setenv("PMA_EXCLUDE_CASE", "case-01")
    result = _mod.list_reference_cases(cal_dir, extractor=_extractor)
    assert result is not None
    assert "case-01" not in result
    assert "case-02" in result


def test_exclude_doc_name_fallback_excludes_case(tmp_path):
    """exclude_doc matches via parent-name fallback when path resolution differs."""
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    _make_case(cal_dir, "case-01")
    _make_case(cal_dir, "case-02")
    # Path that won't resolve to the actual case dir but has matching parent name
    fake_path = Path("/nonexistent") / "case-01" / "idea.docx"
    result = _mod.list_reference_cases(cal_dir, exclude_doc=fake_path, extractor=_extractor)
    assert result is not None
    assert "case-01" not in result
    assert "case-02" in result
