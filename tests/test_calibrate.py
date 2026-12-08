"""Tests for calibrate.py — no model calls; synthetic cases; injected assessments."""
import importlib.util
from pathlib import Path

import pytest
import yaml

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"

_V9_BODY = [
    "background", "objective", "sponsor", "people_involved",
    "costs", "budget", "benefits", "timelines", "risks",
]
_V12_ONLY_BODY = ["strategic_contribution", "departments_involved", "complexity"]
_CRITERIA = ["change", "departments", "strategic_contribution", "complexity", "risk", "investment"]
_GROUPS = ["strategic_performance", "revenue_growth", "operational_excellence"]


def _load_calibrate():
    spec = importlib.util.spec_from_file_location("calibrate", _SCRIPTS / "calibrate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_mod = _load_calibrate()


def _v9_pair(ratings: dict | None = None, classification: str = "normal_project"):
    """Return (assessment, answers) for a valid v9 case with the given ratings."""
    if ratings is None:
        ratings = {fid: "sufficient" for fid in _V9_BODY}
    answers = {"fields": {fid: f"Answer for {fid}." for fid in _V9_BODY}}
    fields = [
        {
            "id": fid,
            "rating": r,
            "quote": f"Answer for {fid}.",
            "reason": f"Reason for {fid}.",
            "question": "What is missing?" if r == "insufficient" else None,
        }
        for fid, r in ratings.items()
    ]
    assessment = {
        "template_version": "v9",
        "language": "en",
        "summary": "A concise summary of this project idea.",
        "classification": {
            "level": classification,
            "criteria": [{"criterion": c, "finding": f"Finding for {c}.", "fields": []} for c in _CRITERIA],
        },
        "strategic_contribution": [{"group": g, "contribution": "not_stated", "explanation": None} for g in _GROUPS],
        "missing_field_questions": [{"id": fid, "question": "What?"} for fid in _V12_ONLY_BODY],
        "fields": fields,
    }
    return assessment, answers


def _v9_answers():
    return {"fields": {fid: f"Answer for {fid}." for fid in _V9_BODY}}


def _make_case(parent: Path, name: str, ratings: dict, classification: str = "normal_project") -> Path:
    case_dir = parent / name
    case_dir.mkdir()
    (case_dir / "idea.docx").touch()
    (case_dir / "verdict.yaml").write_text(
        yaml.dump({"fields": ratings, "classification": classification}), encoding="utf-8"
    )
    return case_dir


def test_full_agreement_exit_zero(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    ratings = {fid: "sufficient" for fid in _V9_BODY}
    _make_case(cal_dir, "case-01", ratings)
    out_dir = tmp_path / "runs"
    out_dir.mkdir()
    assessment, answers = _v9_pair(ratings)

    results = _mod.run_calibration(
        cal_dir, out_dir,
        runner=lambda _: (assessment, answers),
        extractor=lambda _: _v9_answers(),
    )

    assert len(results) == 1
    assert results[0]["error"] is None
    assert results[0]["field_agreement"] == pytest.approx(1.0)
    assert results[0]["insufficient_to_sufficient"] == 0


def test_partial_agreement_computed_correctly(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    verdict_ratings = {fid: "sufficient" for fid in _V9_BODY}
    system_ratings = {**verdict_ratings, "background": "point_of_attention"}
    _make_case(cal_dir, "case-01", verdict_ratings)
    out_dir = tmp_path / "runs"
    out_dir.mkdir()
    assessment, answers = _v9_pair(system_ratings)

    results = _mod.run_calibration(
        cal_dir, out_dir,
        runner=lambda _: (assessment, answers),
        extractor=lambda _: _v9_answers(),
    )

    assert results[0]["field_agreement"] == pytest.approx(8 / 9)
    assert results[0]["insufficient_to_sufficient"] == 0


def test_insufficient_to_sufficient_flagged(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    verdict_ratings = {fid: "sufficient" for fid in _V9_BODY}
    verdict_ratings["background"] = "insufficient"
    system_ratings = {fid: "sufficient" for fid in _V9_BODY}
    _make_case(cal_dir, "case-01", verdict_ratings)
    out_dir = tmp_path / "runs"
    out_dir.mkdir()
    assessment, answers = _v9_pair(system_ratings)

    results = _mod.run_calibration(
        cal_dir, out_dir,
        runner=lambda _: (assessment, answers),
        extractor=lambda _: _v9_answers(),
    )

    assert results[0]["insufficient_to_sufficient"] == 1


def test_exit_code_nonzero_below_threshold(tmp_path, capsys):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    verdict_ratings = {fid: "sufficient" for fid in _V9_BODY}
    system_ratings = {fid: "insufficient" for fid in _V9_BODY}
    system_ratings["background"] = "sufficient"  # only background matches: 1/9
    _make_case(cal_dir, "case-01", verdict_ratings)
    out_dir = tmp_path / "runs"
    out_dir.mkdir()
    assessment, answers = _v9_pair(system_ratings)

    results = _mod.run_calibration(
        cal_dir, out_dir,
        runner=lambda _: (assessment, answers),
        extractor=lambda _: _v9_answers(),
    )
    code = _mod._report(results)

    assert code == 1
    out = capsys.readouterr().out
    assert "FAIL" in out


def test_exit_code_nonzero_insuff_to_suff_above_threshold(tmp_path, capsys):
    """i→s alone triggers exit 1 even when overall agreement is above 80%."""
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    verdict_ratings = {fid: "sufficient" for fid in _V9_BODY}
    verdict_ratings["background"] = "insufficient"  # PM said insufficient
    system_ratings = {fid: "sufficient" for fid in _V9_BODY}  # system: background=sufficient
    _make_case(cal_dir, "case-01", verdict_ratings)
    out_dir = tmp_path / "runs"
    out_dir.mkdir()
    assessment, answers = _v9_pair(system_ratings)

    results = _mod.run_calibration(
        cal_dir, out_dir,
        runner=lambda _: (assessment, answers),
        extractor=lambda _: _v9_answers(),
    )

    assert results[0]["field_agreement"] > 0.80
    assert results[0]["insufficient_to_sufficient"] == 1
    code = _mod._report(results)
    assert code == 1


def test_verdict_load_error_raises_before_any_run(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    case_dir = cal_dir / "case-bad"
    case_dir.mkdir()
    (case_dir / "idea.docx").touch()
    (case_dir / "verdict.yaml").write_text(
        yaml.dump({"fields": {fid: "sufficient" for fid in _V9_BODY}}), encoding="utf-8"
    )
    out_dir = tmp_path / "runs"
    out_dir.mkdir()

    runner_calls = []

    with pytest.raises(ValueError) as exc_info:
        _mod.run_calibration(
            cal_dir, out_dir,
            runner=lambda _: (runner_calls.append(1), _v9_pair())[1],
            extractor=lambda _: _v9_answers(),
        )

    assert "classification" in str(exc_info.value)
    assert len(runner_calls) == 0


def test_runner_not_called_when_one_verdict_invalid_in_multi_case(tmp_path):
    """When case-02 verdict is bad, the runner must not run for case-01 either."""
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    suff = {fid: "sufficient" for fid in _V9_BODY}
    _make_case(cal_dir, "case-01", suff)
    case_bad = cal_dir / "case-02"
    case_bad.mkdir()
    (case_bad / "idea.docx").touch()
    (case_bad / "verdict.yaml").write_text(
        yaml.dump({"fields": suff}), encoding="utf-8"
    )
    out_dir = tmp_path / "runs"
    out_dir.mkdir()

    runner_calls = []

    with pytest.raises(ValueError):
        _mod.run_calibration(
            cal_dir, out_dir,
            runner=lambda _: (runner_calls.append(1), _v9_pair())[1],
            extractor=lambda _: _v9_answers(),
        )

    assert len(runner_calls) == 0


def test_multiple_cases_independent(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    suff = {fid: "sufficient" for fid in _V9_BODY}
    _make_case(cal_dir, "case-01", suff)
    _make_case(cal_dir, "case-02", suff)
    out_dir = tmp_path / "runs"
    out_dir.mkdir()

    perfect, answers = _v9_pair(suff)
    zero, _ = _v9_pair({fid: "insufficient" for fid in _V9_BODY})

    n = [0]

    def runner(_):
        n[0] += 1
        return (perfect, answers) if n[0] == 1 else (zero, answers)

    results = _mod.run_calibration(
        cal_dir, out_dir, runner=runner, extractor=lambda _: _v9_answers()
    )

    assert len(results) == 2
    assert results[0]["field_agreement"] == pytest.approx(1.0)
    assert results[1]["field_agreement"] == pytest.approx(0.0)


def test_no_cases_returns_empty(tmp_path):
    cal_dir = tmp_path / "calibration"
    cal_dir.mkdir()
    out_dir = tmp_path / "runs"
    out_dir.mkdir()

    results = _mod.run_calibration(
        cal_dir, out_dir, runner=lambda _: _v9_pair(), extractor=lambda _: _v9_answers()
    )

    assert results == []
