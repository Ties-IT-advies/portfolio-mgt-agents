"""Check board advice output for V9 (length, sections, readiness line)."""
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from board_advice_checks import count_words, missing_sections  # noqa: E402
from render_board_advice import required_headings, WORD_LIMIT, _open_questions  # noqa: E402
from i18n import text as t  # noqa: E402


def _expected_readiness_line(assessment: dict) -> str:
    lang = assessment["language"]
    open_qs = _open_questions(assessment)
    if open_qs:
        readiness = t("board_advice.readiness.not_ready", lang).format(count=len(open_qs))
    else:
        readiness = t("board_advice.readiness.ready", lang)
    return f"**{readiness}**"


def check_board_advice(text: str, assessment: dict) -> dict:
    """Check a board advice document. Return {ok, errors, word_count}."""
    errors = []
    lang = assessment["language"]

    word_count = count_words(text)
    if word_count > WORD_LIMIT:
        errors.append(f"word count {word_count} exceeds {WORD_LIMIT}")

    missing = missing_sections(text, required_headings(lang))
    if missing:
        errors.append(f"missing sections: {', '.join(missing)}")

    expected_readiness = _expected_readiness_line(assessment)
    if expected_readiness not in text:
        errors.append(f"readiness line mismatch: expected '{expected_readiness}'")

    return {"ok": len(errors) == 0, "errors": errors, "word_count": word_count}


def check_run_v9(result: dict, advice_path: Path) -> dict:
    """Check the board advice for one eval run. Return {ok, errors, word_count}."""
    if result.get("error"):
        return {"ok": False, "errors": ["run errored; no advice to check"], "word_count": None}
    if not advice_path.exists():
        return {"ok": False, "errors": ["board-advice.md not found"], "word_count": None}
    assessment = result.get("assessment")
    if not assessment:
        return {"ok": False, "errors": ["assessment missing from result"], "word_count": None}
    text = advice_path.read_text(encoding="utf-8")
    return check_board_advice(text, assessment)


def format_run_v9(v9: dict | None) -> str:
    """Return a one-line V9 status string for a run; empty if not checked."""
    if v9 is None:
        return ""
    if v9["ok"]:
        return f"  V9: OK ({v9['word_count']} words)"
    return f"  V9: FAIL — {'; '.join(v9['errors'])}"


def summarize_v9(results: list[dict]) -> tuple[str | None, bool]:
    """Return (V9 summary line, ok); None line if no runs had a V9 check."""
    v9_results = [r for r in results if r.get("v9") is not None]
    if not v9_results:
        return None, True
    valid = sum(1 for r in v9_results if r["v9"]["ok"])
    total = len(v9_results)
    return f"V9: {valid}/{total} advices valid", valid == total
