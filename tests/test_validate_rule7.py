"""Tests for rule 7: missing_field_questions."""
import importlib.util
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"


def _load_validator():
    scripts_str = str(_SCRIPTS)
    if scripts_str not in sys.path:
        sys.path.insert(0, scripts_str)
    spec = importlib.util.spec_from_file_location(
        "validate_assessment", _SCRIPTS / "validate_assessment.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


validate = _load_validator().validate

_V9_BODY_FIELDS = [
    "background", "objective", "sponsor", "people_involved",
    "costs", "budget", "benefits", "timelines", "risks",
]
_V12_BODY_FIELDS = _V9_BODY_FIELDS + [
    "strategic_contribution", "departments_involved", "complexity",
]
_V9_MISSING_FIELDS = ["strategic_contribution", "departments_involved", "complexity"]
_CRITERIA_ORDER = [
    "change", "departments", "strategic_contribution",
    "complexity", "risk", "investment",
]
_STRATEGIC_GROUPS = ["strategic_performance", "revenue_growth", "operational_excellence"]


def _ext_keys() -> dict:
    """Return summary, classification and strategic_contribution for valid assessments."""
    return {
        "summary": "A concise summary of the submitted project idea.",
        "classification": {
            "level": "normal_project",
            "criteria": [
                {"criterion": c, "finding": f"Finding for {c}.", "fields": []}
                for c in _CRITERIA_ORDER
            ],
        },
        "strategic_contribution": [
            {"group": g, "contribution": "not_stated", "explanation": None}
            for g in _STRATEGIC_GROUPS
        ],
    }


def _v9_answers():
    return {"fields": {fid: f"Answer text for {fid}." for fid in _V9_BODY_FIELDS}}


def _v12_answers():
    return {"fields": {fid: f"Answer text for {fid}." for fid in _V12_BODY_FIELDS}}


def _make_field_entry(fid: str) -> dict:
    return {
        "id": fid,
        "rating": "sufficient",
        "quote": f"Answer text for {fid}.",
        "reason": f"The field {fid} is adequately addressed.",
        "question": None,
    }


def _v9_assessment(missing_field_questions=None) -> dict:
    questions = missing_field_questions if missing_field_questions is not None else [
        {"id": fid, "question": f"What is the {fid.replace('_', ' ')} for this project?"}
        for fid in _V9_MISSING_FIELDS
    ]
    return {
        "template_version": "v9",
        "language": "en",
        **_ext_keys(),
        "missing_field_questions": questions,
        "fields": [_make_field_entry(fid) for fid in _V9_BODY_FIELDS],
    }


def _v12_assessment(missing_field_questions=None) -> dict:
    questions = missing_field_questions if missing_field_questions is not None else []
    return {
        "template_version": "v12",
        "language": "en",
        **_ext_keys(),
        "missing_field_questions": questions,
        "fields": [_make_field_entry(fid) for fid in _V12_BODY_FIELDS],
    }


def test_valid_v9_with_three_questions_passes():
    assert validate(_v9_assessment(), _v9_answers()) == []


def test_v9_missing_question_fails():
    questions = [
        {"id": fid, "question": f"Question about {fid}?"}
        for fid in _V9_MISSING_FIELDS[:-1]
    ]
    violations = validate(_v9_assessment(missing_field_questions=questions), _v9_answers())
    assert any("rule 7" in v and "complexity" in v and "missing" in v for v in violations)


def test_v9_extra_question_fails():
    questions = [
        {"id": fid, "question": f"Question about {fid}?"} for fid in _V9_MISSING_FIELDS
    ] + [{"id": "background", "question": "What is the background?"}]
    violations = validate(_v9_assessment(missing_field_questions=questions), _v9_answers())
    assert any("rule 7" in v and "background" in v for v in violations)


def test_v9_empty_question_fails():
    questions = [
        {"id": fid, "question": ""}
        if fid == "departments_involved"
        else {"id": fid, "question": f"Question about {fid}?"}
        for fid in _V9_MISSING_FIELDS
    ]
    violations = validate(_v9_assessment(missing_field_questions=questions), _v9_answers())
    assert any("rule 7" in v and "departments_involved" in v for v in violations)


def test_v9_out_of_order_question_fails():
    questions = [
        {"id": _V9_MISSING_FIELDS[1], "question": "Q1"},
        {"id": _V9_MISSING_FIELDS[0], "question": "Q2"},
        {"id": _V9_MISSING_FIELDS[2], "question": "Q3"},
    ]
    violations = validate(_v9_assessment(missing_field_questions=questions), _v9_answers())
    assert any("rule 7" in v and "order" in v for v in violations)


def test_v12_non_empty_list_fails():
    a = _v12_assessment(
        missing_field_questions=[
            {"id": "strategic_contribution", "question": "What is the strategic fit?"}
        ]
    )
    violations = validate(a, _v12_answers())
    assert any("rule 7" in v for v in violations)


def test_key_absent_fails():
    a = _v9_assessment()
    del a["missing_field_questions"]
    violations = validate(a, _v9_answers())
    assert any("rule 7" in v and "absent" in v for v in violations)


def test_v9_duplicate_question_fails():
    questions = [
        {"id": "strategic_contribution", "question": "What is the strategic contribution?"},
        {"id": "strategic_contribution", "question": "What is the strategic contribution?"},
        {"id": "departments_involved", "question": "Which departments are involved?"},
        {"id": "complexity", "question": "What is the complexity?"},
    ]
    violations = validate(_v9_assessment(missing_field_questions=questions), _v9_answers())
    assert any(
        "rule 7" in v and "duplicate" in v and "strategic_contribution" in v
        for v in violations
    )
