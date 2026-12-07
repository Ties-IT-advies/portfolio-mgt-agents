"""Tests for V8 (template version check) in eval_expectations (no model calls)."""
import importlib.util
from pathlib import Path

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"

_V9_BODY_FIELDS = [
    "background", "objective", "sponsor", "people_involved",
    "costs", "budget", "benefits", "timelines", "risks",
]
_V12_ONLY_FIELDS = ["strategic_contribution", "departments_involved", "complexity"]
_V12_BODY_FIELDS = _V9_BODY_FIELDS + _V12_ONLY_FIELDS


def _load_eval_expectations():
    spec = importlib.util.spec_from_file_location(
        "eval_expectations", _SCRIPTS / "eval_expectations.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_mod = _load_eval_expectations()


def _make_v9_assessment(mfq_ids=None):
    if mfq_ids is None:
        mfq_ids = _V12_ONLY_FIELDS
    return {
        "template_version": "v9",
        "language": "nl",
        "missing_field_questions": [
            {"id": fid, "question": f"What is the {fid.replace('_', ' ')}?"}
            for fid in mfq_ids
        ],
        "fields": [
            {"id": fid, "rating": "sufficient", "quote": f"Q {fid}.", "reason": f"R {fid}.", "question": None}
            for fid in _V9_BODY_FIELDS
        ],
    }


def _make_v12_assessment():
    return {
        "template_version": "v12",
        "language": "en",
        "missing_field_questions": [],
        "fields": [
            {"id": fid, "rating": "sufficient", "quote": f"Q {fid}.", "reason": f"R {fid}.", "question": None}
            for fid in _V12_BODY_FIELDS
        ],
    }


def test_correct_v9_version_passes():
    """Correct v9 assessment with all missing field questions → V8 passes."""
    exp = {"template_version": "v9", "fields": {}}
    result = _mod.check_run(_make_v9_assessment(), exp)
    assert result["version_ok"] is True
    assert result["missing_covered"] == 3
    assert result["missing_total"] == 3
    assert result["v8_mismatches"] == []


def test_wrong_version_fails():
    """Assessment reporting v12 when v9 expected → version_ok False."""
    exp = {"template_version": "v9", "fields": {}}
    assessment = _make_v9_assessment()
    assessment["template_version"] = "v12"
    result = _mod.check_run(assessment, exp)
    assert result["version_ok"] is False
    assert any("template_version" in m for m in result["v8_mismatches"])


def test_v9_missing_question_fails():
    """v9 assessment missing one v12-only field in missing_field_questions → V8 fails."""
    exp = {"template_version": "v9", "fields": {}}
    result = _mod.check_run(
        _make_v9_assessment(mfq_ids=["strategic_contribution", "departments_involved"]),
        exp,
    )
    assert result["version_ok"] is True
    assert result["missing_covered"] == 2
    assert result["missing_total"] == 3
    assert any("complexity" in m for m in result["v8_mismatches"])


def test_no_expected_version_no_v8_check():
    """Expectations without template_version → no V8 check performed."""
    exp = {"template_version": None, "fields": {}}
    result = _mod.check_run(_make_v9_assessment(), exp)
    assert result["version_ok"] is None
    assert result["missing_covered"] is None
    assert result["missing_total"] is None
    assert result["v8_mismatches"] == []


def test_v12_no_missing_questions_check():
    """v12 expected → version checked but no missing_field_questions check."""
    exp = {"template_version": "v12", "fields": {}}
    result = _mod.check_run(_make_v12_assessment(), exp)
    assert result["version_ok"] is True
    assert result["missing_total"] is None
    assert result["v8_mismatches"] == []


def test_summarize_v8_no_v8_runs():
    """Results with no version expectations → summarize_v8 returns None, ok."""
    results = [{"fixture": "a.docx", "run": 1, "passed": True, "violations": [], "expectations": None}]
    line, ok = _mod.summarize_v8(results)
    assert line is None
    assert ok is True


def test_summarize_v8_all_correct():
    """Single run with correct v9 version and all missing questions → V8 100%."""
    exp_result = {
        "version_ok": True, "missing_covered": 3, "missing_total": 3,
        "ratings_matched": 0, "ratings_total": 0,
        "questions_ok": 0, "questions_total": 0,
        "mismatches": [], "v8_mismatches": [],
    }
    results = [{"fixture": "a.docx", "run": 1, "passed": True, "violations": [], "expectations": exp_result}]
    line, ok = _mod.summarize_v8(results)
    assert line == "V8: 1/1 versions correct, 3/3 missing fields questioned"
    assert ok is True


def test_summarize_v8_wrong_version():
    """Single run with wrong version → V8 fails and ok is False."""
    exp_result = {
        "version_ok": False, "missing_covered": 0, "missing_total": 3,
        "ratings_matched": 0, "ratings_total": 0,
        "questions_ok": 0, "questions_total": 0,
        "mismatches": [], "v8_mismatches": ["template_version: expected 'v9', got 'v12'"],
    }
    results = [{"fixture": "a.docx", "run": 1, "passed": True, "violations": [], "expectations": exp_result}]
    line, ok = _mod.summarize_v8(results)
    assert "0/1 versions correct" in line
    assert ok is False


def test_summarize_v8_v12_no_mfq_check():
    """v12 run with no missing_total → counted in versions, not in mfq totals."""
    exp_result = {
        "version_ok": True, "missing_covered": None, "missing_total": None,
        "ratings_matched": 0, "ratings_total": 0,
        "questions_ok": 0, "questions_total": 0,
        "mismatches": [], "v8_mismatches": [],
    }
    results = [{"fixture": "a.docx", "run": 1, "passed": True, "violations": [], "expectations": exp_result}]
    line, ok = _mod.summarize_v8(results)
    assert "V8: 1/1 versions correct, 0/0 missing fields questioned" == line
    assert ok is True


def test_v8_check_uses_dict_format_for_mfq():
    """missing_field_questions entries must be dicts with 'id' key; plain strings are ignored."""
    exp = {"template_version": "v9", "fields": {}}
    assessment = _make_v9_assessment()
    assessment["missing_field_questions"] = [
        "strategic_contribution",
        {"id": "departments_involved", "question": "Which departments?"},
        {"id": "complexity", "question": "How complex?"},
    ]
    result = _mod.check_run(assessment, exp)
    assert result["missing_covered"] == 2
    assert result["missing_total"] == 3
    assert any("strategic_contribution" in m for m in result["v8_mismatches"])
