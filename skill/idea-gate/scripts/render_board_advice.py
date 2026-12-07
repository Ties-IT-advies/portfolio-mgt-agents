"""Render Board advice Markdown from assessment and answers JSON.

CLI: python render_board_advice.py <assessment.json> <answers.json> --out <board-advice.md>
Library: from render_board_advice import render
"""
import argparse
import json
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from i18n import text as t  # noqa: E402
from board_advice_checks import count_words, missing_sections  # noqa: E402

WORD_LIMIT = 400

_SECTION_KEYS = [
    "board_advice.section.summary",
    "board_advice.section.classification",
    "board_advice.section.strategic_contribution",
    "board_advice.section.points_of_attention",
]


def required_headings(lang: str) -> list:
    """Resolve _SECTION_KEYS to their rendered heading strings for the given locale."""
    return [f"## {t(key, lang)}" for key in _SECTION_KEYS]


def _open_questions(assessment: dict) -> list:
    questions = []
    for field in assessment.get("fields", []):
        if field.get("rating") == "insufficient" and field.get("question"):
            questions.append(field["question"])
    for mfq in assessment.get("missing_field_questions", []):
        if mfq.get("question"):
            questions.append(mfq["question"])
    return questions


def render(assessment: dict, answers: dict) -> str:
    """Return the rendered Board advice as a Markdown string."""
    lang = assessment["language"]
    project_name = answers.get("project_name", "")
    lines = []

    lines.append(f"# {t('board_advice.title', lang)}: {project_name}")
    lines.append("")

    open_qs = _open_questions(assessment)
    if open_qs:
        readiness = t("board_advice.readiness.not_ready", lang).format(count=len(open_qs))
    else:
        readiness = t("board_advice.readiness.ready", lang)
    lines.append(f"**{readiness}**")
    lines.append("")

    lines.append(f"## {t('board_advice.section.summary', lang)}")
    lines.append("")
    lines.append(assessment["summary"])
    lines.append("")

    lines.append(f"## {t('board_advice.section.classification', lang)}")
    lines.append("")
    cls = assessment["classification"]
    level_label = t(f"classification.{cls['level']}", lang)
    lines.append(f"**{t('board_advice.classification.level', lang)}:** {level_label}")
    lines.append("")
    for criterion in cls["criteria"]:
        cid = criterion["criterion"]
        label = t(f"classification.criteria.{cid}", lang)
        lines.append(f"- **{label}:** {criterion['finding']}")
    lines.append("")

    lines.append(f"## {t('board_advice.section.strategic_contribution', lang)}")
    lines.append("")
    for group in assessment["strategic_contribution"]:
        gid = group["group"]
        glabel = t(f"fields.strategic_contribution.objectives.{gid}.label", lang)
        contrib = t(f"classification.contribution.{group['contribution']}", lang)
        explanation = group.get("explanation") or ""
        if explanation:
            lines.append(f"- **{glabel}:** {contrib} — {explanation}")
        else:
            lines.append(f"- **{glabel}:** {contrib}")
    lines.append("")

    lines.append(f"## {t('board_advice.section.points_of_attention', lang)}")
    lines.append("")
    poa_items = [
        (f["id"], f["reason"])
        for f in assessment.get("fields", [])
        if f.get("rating") == "point_of_attention"
    ]
    if poa_items:
        for fid, reason in poa_items:
            label = t(f"fields.{fid}.label", lang)
            lines.append(f"- **{label}:** {reason}")
    else:
        lines.append(t("board_advice.none", lang))

    return "\n".join(lines)


def main() -> None:
    from cli_utils import configure_utf8_streams
    configure_utf8_streams()

    parser = argparse.ArgumentParser(
        description="Render Board advice Markdown from an assessment JSON."
    )
    parser.add_argument("assessment", help="Path to .assessment.json")
    parser.add_argument("answers", help="Path to .answers.json")
    parser.add_argument("--out", required=True, help="Output .board-advice.md path")
    args = parser.parse_args()

    assessment = json.loads(Path(args.assessment).read_text(encoding="utf-8"))
    answers = json.loads(Path(args.answers).read_text(encoding="utf-8"))

    advice = render(assessment, answers)
    lang = assessment["language"]
    missing = missing_sections(advice, required_headings(lang))
    if missing:
        print(
            "Board advice is missing required sections: " + ", ".join(missing),
            file=sys.stderr,
        )
        sys.exit(1)

    word_count = count_words(advice)
    if word_count > WORD_LIMIT:
        print(
            f"Board advice exceeds {WORD_LIMIT} words ({word_count})",
            file=sys.stderr,
        )
        sys.exit(1)

    Path(args.out).write_text(advice, encoding="utf-8")


if __name__ == "__main__":
    main()
