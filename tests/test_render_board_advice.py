"""Tests for the Board advice renderer."""
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"
_SCRIPTS_STR = str(_SCRIPTS)


def _load_renderer():
    if _SCRIPTS_STR not in sys.path:
        sys.path.insert(0, _SCRIPTS_STR)
    spec = importlib.util.spec_from_file_location(
        "render_board_advice", _SCRIPTS / "render_board_advice.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


renderer = _load_renderer()
render = renderer.render

_V12_BODY_FIELDS = [
    "background", "objective", "sponsor", "people_involved",
    "costs", "budget", "benefits", "timelines", "risks",
    "strategic_contribution", "departments_involved", "complexity",
]
_V9_BODY_FIELDS = [
    "background", "objective", "sponsor", "people_involved",
    "costs", "budget", "benefits", "timelines", "risks",
]
_V9_MISSING_FIELDS = ["strategic_contribution", "departments_involved", "complexity"]
_STRATEGIC_GROUPS = ["strategic_performance", "revenue_growth", "operational_excellence"]
_CRITERIA_ORDER = [
    "change", "departments", "strategic_contribution", "complexity", "risk", "investment",
]


def _answers(version="v12", project_name="Test Project"):
    if version == "v12":
        fields = {fid: f"Answer for {fid}." for fid in _V12_BODY_FIELDS}
    else:
        fields = {fid: f"Answer for {fid}." for fid in _V9_BODY_FIELDS}
    return {"project_name": project_name, "fields": fields}


def _assessment(lang="en", version="v12", field_ratings=None, missing_field_questions=None):
    if version == "v12":
        body_fields = _V12_BODY_FIELDS
        default_mfq = []
    else:
        body_fields = _V9_BODY_FIELDS
        default_mfq = [
            {"id": fid, "question": f"Please provide {fid} information."}
            for fid in _V9_MISSING_FIELDS
        ]

    mfq = missing_field_questions if missing_field_questions is not None else default_mfq

    if field_ratings is None:
        field_ratings = {fid: "sufficient" for fid in body_fields}

    fields = []
    for fid in body_fields:
        rating = field_ratings.get(fid, "sufficient")
        fields.append({
            "id": fid,
            "rating": rating,
            "quote": f"Answer for {fid}.",
            "reason": f"The field {fid} is well addressed.",
            "question": f"What is missing for {fid}?" if rating == "insufficient" else None,
        })

    if version == "v9":
        strategic = [
            {"group": g, "contribution": "not_stated", "explanation": None}
            for g in _STRATEGIC_GROUPS
        ]
    else:
        strategic = [
            {
                "group": g,
                "contribution": "contributes",
                "explanation": f"Contributes to {g}.",
            }
            for g in _STRATEGIC_GROUPS
        ]

    return {
        "template_version": version,
        "language": lang,
        "summary": "This project aims to improve efficiency by automating manual processes.",
        "classification": {
            "level": "normal_project",
            "criteria": [
                {"criterion": c, "finding": f"Finding for {c}.", "fields": []}
                for c in _CRITERIA_ORDER
            ],
        },
        "strategic_contribution": strategic,
        "missing_field_questions": mfq,
        "fields": fields,
    }


def test_v12_complete_ready_for_decision():
    advice = render(_assessment(), _answers())
    assert "Ready for decision" in advice


def test_v12_insufficient_fields_correct_count():
    ratings = {fid: "sufficient" for fid in _V12_BODY_FIELDS}
    ratings["background"] = "insufficient"
    ratings["objective"] = "insufficient"
    advice = render(_assessment(field_ratings=ratings), _answers())
    assert "Not ready for decision" in advice
    assert "2" in advice


def test_v9_not_stated_contribution_and_missing_field_count():
    advice = render(_assessment(version="v9"), _answers(version="v9"))
    assert "Not stated" in advice
    assert "Not ready for decision" in advice
    assert "3" in advice


def test_nl_headings():
    advice = render(_assessment(lang="nl"), _answers())
    assert "Samenvatting" in advice
    assert "Classificatie" in advice
    assert "Aandachtspunten" in advice


def test_overlength_exits_1_no_file():
    assessment = _assessment()
    assessment["summary"] = " ".join(["word"] * 100)
    for criterion in assessment["classification"]["criteria"]:
        criterion["finding"] = " ".join(["evidence"] * 50)

    with tempfile.TemporaryDirectory() as tmp:
        afile = Path(tmp) / "test.assessment.json"
        bfile = Path(tmp) / "test.answers.json"
        outfile = Path(tmp) / "test.board-advice.md"

        afile.write_text(json.dumps(assessment), encoding="utf-8")
        bfile.write_text(json.dumps(_answers()), encoding="utf-8")

        result = subprocess.run(
            [
                sys.executable,
                str(_SCRIPTS / "render_board_advice.py"),
                str(afile),
                str(bfile),
                "--out",
                str(outfile),
            ],
            capture_output=True,
        )

        assert result.returncode == 1
        assert not outfile.exists()


def test_point_of_attention_includes_field_label_en():
    ratings = {fid: "sufficient" for fid in _V12_BODY_FIELDS}
    ratings["background"] = "point_of_attention"
    advice = render(_assessment(field_ratings=ratings), _answers())
    assert "**Background:**" in advice
    assert "The field background is well addressed." in advice


def test_point_of_attention_includes_field_label_nl():
    ratings = {fid: "sufficient" for fid in _V12_BODY_FIELDS}
    ratings["background"] = "point_of_attention"
    advice = render(_assessment(lang="nl", field_ratings=ratings), _answers())
    assert "**Achtergrond:**" in advice
    assert "The field background is well addressed." in advice


def test_all_required_sections_present_in_rendered_advice():
    from board_advice_checks import missing_sections as _missing_sections
    advice = render(_assessment(), _answers())
    headings = renderer.required_headings("en")
    assert _missing_sections(advice, headings) == []


def test_missing_sections_detects_removed_heading():
    from board_advice_checks import missing_sections as _missing_sections
    advice = render(_assessment(), _answers())
    headings = renderer.required_headings("en")
    mangled = advice.replace("## Summary", "## Removed")
    missing = _missing_sections(mangled, headings)
    assert "## Summary" in missing
    assert len(missing) == 1
