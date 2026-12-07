"""Tests for validate_assessment_ext — rules 8, 9, 10."""
import importlib.util
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"


def _load_ext():
    scripts_str = str(_SCRIPTS)
    if scripts_str not in sys.path:
        sys.path.insert(0, scripts_str)
    spec = importlib.util.spec_from_file_location(
        "validate_assessment_ext", _SCRIPTS / "validate_assessment_ext.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


validate_classification_section = _load_ext().validate_classification_section

_GROUPS = ["strategic_performance", "revenue_growth", "operational_excellence"]
_CRITERIA = [
    "change", "departments", "strategic_contribution",
    "complexity", "risk", "investment",
]


def _assessment(**overrides):
    base = {
        "template_version": "v12",
        "language": "en",
        "summary": "A concise summary of the submitted project idea.",
        "classification": {
            "level": "normal_project",
            "criteria": [
                {"criterion": c, "finding": f"Finding for {c}.", "fields": []}
                for c in _CRITERIA
            ],
        },
        "strategic_contribution": [
            {"group": g, "contribution": "not_stated", "explanation": None}
            for g in _GROUPS
        ],
    }
    base.update(overrides)
    return base


def test_valid_passes():
    assert validate_classification_section(_assessment()) == []


def test_valid_with_contributes_passes():
    sc = [
        {"group": "strategic_performance", "contribution": "contributes",
         "explanation": "Aligns with the core strategy."},
        {"group": "revenue_growth", "contribution": "no_contribution",
         "explanation": "No revenue impact expected."},
        {"group": "operational_excellence", "contribution": "not_stated", "explanation": None},
    ]
    assert validate_classification_section(_assessment(strategic_contribution=sc)) == []


def test_rule8_missing_summary():
    a = _assessment()
    del a["summary"]
    violations = validate_classification_section(a)
    assert any("rule 8" in v and "absent" in v for v in violations)


def test_rule8_empty_summary():
    violations = validate_classification_section(_assessment(summary=""))
    assert any("rule 8" in v for v in violations)


def test_rule8_too_long_summary():
    long_summary = " ".join(["word"] * 81)
    violations = validate_classification_section(_assessment(summary=long_summary))
    assert any("rule 8" in v and "81" in v for v in violations)


def test_rule8_exactly_80_words_passes():
    summary = " ".join(["word"] * 80)
    assert validate_classification_section(_assessment(summary=summary)) == []


def test_rule9_missing_classification():
    a = _assessment()
    del a["classification"]
    violations = validate_classification_section(a)
    assert any("rule 9" in v and "absent" in v for v in violations)


def test_rule9_invalid_level():
    a = _assessment()
    a["classification"]["level"] = "super_project"
    violations = validate_classification_section(a)
    assert any("rule 9" in v and "super_project" in v for v in violations)


def test_rule9_missing_criterion():
    a = _assessment()
    a["classification"]["criteria"] = [
        e for e in a["classification"]["criteria"] if e["criterion"] != "risk"
    ]
    violations = validate_classification_section(a)
    assert any("rule 9" in v and "risk" in v and "missing" in v for v in violations)


def test_rule9_duplicate_criterion():
    a = _assessment()
    a["classification"]["criteria"].append(
        {"criterion": "change", "finding": "Again.", "fields": []}
    )
    violations = validate_classification_section(a)
    assert any("rule 9" in v and "change" in v and "duplicate" in v for v in violations)


def test_rule9_empty_finding():
    a = _assessment()
    a["classification"]["criteria"][0]["finding"] = ""
    violations = validate_classification_section(a)
    assert any("rule 9" in v and "change" in v and "empty finding" in v for v in violations)


def test_rule9_wrong_order():
    a = _assessment()
    criteria = a["classification"]["criteria"]
    criteria[0], criteria[1] = criteria[1], criteria[0]
    violations = validate_classification_section(a)
    assert any("rule 9" in v and "order" in v for v in violations)


def test_rule10_missing_strategic_contribution():
    a = _assessment()
    del a["strategic_contribution"]
    violations = validate_classification_section(a)
    assert any("rule 10" in v and "absent" in v for v in violations)


def test_rule10_invalid_contribution_value():
    a = _assessment()
    a["strategic_contribution"][0]["contribution"] = "maybe"
    violations = validate_classification_section(a)
    assert any("rule 10" in v and "maybe" in v for v in violations)


def test_rule10_v9_forces_not_stated():
    a = _assessment(template_version="v9")
    a["strategic_contribution"][0] = {
        "group": "strategic_performance",
        "contribution": "contributes",
        "explanation": "Active contribution.",
    }
    violations = validate_classification_section(a)
    assert any("rule 10" in v and "v9" in v for v in violations)


def test_rule10_not_stated_with_non_null_explanation():
    a = _assessment()
    a["strategic_contribution"][0]["explanation"] = "Should be null."
    violations = validate_classification_section(a)
    assert any("rule 10" in v and "not_stated" in v and "null" in v for v in violations)


def test_rule10_contributes_with_null_explanation():
    a = _assessment()
    a["strategic_contribution"][0] = {
        "group": "strategic_performance",
        "contribution": "contributes",
        "explanation": None,
    }
    violations = validate_classification_section(a)
    assert any("rule 10" in v and "explanation must be non-empty" in v for v in violations)


def test_rule10_missing_group():
    a = _assessment()
    a["strategic_contribution"] = [
        e for e in a["strategic_contribution"] if e["group"] != "revenue_growth"
    ]
    violations = validate_classification_section(a)
    assert any("rule 10" in v and "revenue_growth" in v and "missing" in v for v in violations)


def test_rule10_wrong_group_order():
    a = _assessment()
    sc = a["strategic_contribution"]
    sc[0], sc[1] = sc[1], sc[0]
    violations = validate_classification_section(a)
    assert any("rule 10" in v and "order" in v for v in violations)
