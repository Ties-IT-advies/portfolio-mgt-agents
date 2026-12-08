"""V5 (no new facts) and V6 (reject-all identity) eval checks."""
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from check_no_new_facts import _run as _check_facts_run  # noqa: E402


def _collect_doc_texts(doc) -> list[str]:
    texts = []
    for para in doc.paragraphs:
        texts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    texts.append(para.text)
    return texts


def check_run_v5(proposals: dict | None, answers: dict) -> dict:
    """Check proposals for invented facts. Returns {ok, clean, total, errors}."""
    if proposals is None:
        return {"ok": False, "clean": 0, "total": 0, "errors": ["proposals.json missing"]}
    results = _check_facts_run(proposals, answers)
    total = len(results)
    clean = sum(1 for r in results if r["status"] == "pass")
    flagged_ids = [r["id"] for r in results if r["flagged"]]
    errors = [f"flagged: {', '.join(flagged_ids)}"] if flagged_ids else []
    return {"ok": clean == total, "clean": clean, "total": total, "errors": errors}


def check_run_v6(fixture_path: Path, reviewed_docx_path: Path | None) -> dict:
    """Check reject-all restores original text. Returns {ok, errors}."""
    if reviewed_docx_path is None or not Path(reviewed_docx_path).exists():
        return {"ok": False, "errors": ["reviewed.docx missing"]}
    from docx import Document
    from tracked_changes import reject_all
    original_doc = Document(str(fixture_path))
    reviewed_doc = Document(str(reviewed_docx_path))
    reject_all(reviewed_doc)
    if _collect_doc_texts(original_doc) == _collect_doc_texts(reviewed_doc):
        return {"ok": True, "errors": []}
    return {"ok": False, "errors": ["reject-all text mismatch"]}


def format_run_v5(v5: dict | None) -> str:
    if v5 is None:
        return ""
    label = f"V5: {v5['clean']}/{v5['total']} proposals clean"
    if v5["ok"]:
        return f"  {label}"
    return f"  {label} — {'; '.join(v5['errors'])}"


def format_run_v6(v6: dict | None) -> str:
    if v6 is None:
        return ""
    if v6["ok"]:
        return "  V6: reject-all identical"
    return f"  V6: FAIL — {'; '.join(v6['errors'])}"


def summarize_v5(results: list[dict]) -> tuple[str | None, bool]:
    checked = [r for r in results if r.get("v5") is not None]
    if not checked:
        return None, True
    total_clean = sum(r["v5"]["clean"] for r in checked)
    total_proposals = sum(r["v5"]["total"] for r in checked)
    ok = all(r["v5"]["ok"] for r in checked)
    return f"V5: {total_clean}/{total_proposals} proposals clean", ok


def summarize_v6(results: list[dict]) -> tuple[str | None, bool]:
    checked = [r for r in results if r.get("v6") is not None]
    if not checked:
        return None, True
    valid = sum(1 for r in checked if r["v6"]["ok"])
    total = len(checked)
    return f"V6: {valid}/{total} reject-all identical", valid == total
