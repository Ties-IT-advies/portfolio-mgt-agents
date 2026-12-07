"""Tests for V9 (board advice check) in eval_v9 (no model calls)."""
import importlib.util
import sys
import tempfile
from pathlib import Path

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))


def _load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_v9 = _load_mod("eval_v9", _SCRIPTS / "eval_v9.py")
_renderer = _load_mod("render_board_advice", _SCRIPTS / "render_board_advice.py")

_V12_BODY_FIELDS = [
    "background", "objective", "sponsor", "people_involved",
    "costs", "budget", "benefits", "timelines", "risks",
    "strategic_contribution", "departments_involved", "complexity",
]
_STRATEGIC_GROUPS = ["strategic_performance", "revenue_growth", "operational_excellence"]
_CRITERIA = [
    "change", "departments", "strategic_contribution", "complexity", "risk", "investment",
]


def _assessment(lang="en", insufficient_fields=None):
    insufficient_fields = set(insufficient_fields or [])
    fields = []
    for fid in _V12_BODY_FIELDS:
        is_insuf = fid in insufficient_fields
        fields.append({
            "id": fid,
            "rating": "insufficient" if is_insuf else "sufficient",
            "quote": f"Quote for {fid}.",
            "reason": f"Reason for {fid}.",
            "question": f"What about {fid}?" if is_insuf else None,
        })
    return {
        "template_version": "v12",
        "language": lang,
        "summary": "This project improves efficiency by automating manual processes.",
        "classification": {
            "level": "normal_project",
            "criteria": [
                {"criterion": c, "finding": f"Finding for {c}.", "fields": []}
                for c in _CRITERIA
            ],
        },
        "strategic_contribution": [
            {"group": g, "contribution": "contributes", "explanation": f"Contributes to {g}."}
            for g in _STRATEGIC_GROUPS
        ],
        "missing_field_questions": [],
        "fields": fields,
    }


def _answers():
    return {
        "project_name": "Test Project",
        "fields": {fid: f"Answer for {fid}." for fid in _V12_BODY_FIELDS},
    }


def test_valid_advice_passes():
    assessment = _assessment()
    text = _renderer.render(assessment, _answers())
    result = _v9.check_board_advice(text, assessment)
    assert result["ok"] is True
    assert result["errors"] == []
    assert isinstance(result["word_count"], int)


def test_over_400_words_fails():
    assessment = _assessment()
    text = _renderer.render(assessment, _answers()) + (" extra" * 500)
    result = _v9.check_board_advice(text, assessment)
    assert result["ok"] is False
    assert any("word count" in e for e in result["errors"])


def test_missing_section_fails():
    assessment = _assessment()
    text = _renderer.render(assessment, _answers()).replace("## Summary", "## Removed")
    result = _v9.check_board_advice(text, assessment)
    assert result["ok"] is False
    assert any("missing sections" in e for e in result["errors"])


def test_missing_file_fails():
    assessment = _assessment()
    record = {"fixture": "test.docx", "run": 1, "assessment": assessment}
    with tempfile.TemporaryDirectory() as tmp:
        advice_path = Path(tmp) / "nonexistent.board-advice.md"
        result = _v9.check_run_v9(record, advice_path)
    assert result["ok"] is False
    assert any("not found" in e for e in result["errors"])


def test_wrong_readiness_count_fails():
    assessment_1q = _assessment(insufficient_fields=["background"])
    text = _renderer.render(assessment_1q, _answers())
    assessment_2q = _assessment(insufficient_fields=["background", "objective"])
    result = _v9.check_board_advice(text, assessment_2q)
    assert result["ok"] is False
    assert any("readiness" in e for e in result["errors"])


def test_summarize_v9_all_valid():
    results = [
        {"fixture": "a.docx", "run": 1, "v9": {"ok": True, "errors": [], "word_count": 100}},
        {"fixture": "b.docx", "run": 1, "v9": {"ok": True, "errors": [], "word_count": 150}},
    ]
    line, ok = _v9.summarize_v9(results)
    assert line == "V9: 2/2 advices valid"
    assert ok is True


def test_summarize_v9_some_fail():
    results = [
        {"fixture": "a.docx", "run": 1, "v9": {"ok": True, "errors": [], "word_count": 100}},
        {"fixture": "b.docx", "run": 1, "v9": {"ok": False, "errors": ["word count 500 exceeds 400"], "word_count": 500}},
    ]
    line, ok = _v9.summarize_v9(results)
    assert line == "V9: 1/2 advices valid"
    assert ok is False


def test_summarize_v9_no_v9_results():
    results = [{"fixture": "a.docx", "run": 1, "error": "claude timed out"}]
    line, ok = _v9.summarize_v9(results)
    assert line is None
    assert ok is True
