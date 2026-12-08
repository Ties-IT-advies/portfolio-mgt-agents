"""Tests for V5 (no new facts) and V6 (reject-all identity) eval checks (no model calls)."""
import importlib.util
import shutil
import sys
from pathlib import Path

from docx import Document

SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"
FIXTURES = Path(__file__).parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))


def _load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_v5_v6 = _load_mod("eval_v5_v6", SCRIPTS / "eval_v5_v6.py")


# ---------------------------------------------------------------------------
# V5: check_run_v5
# ---------------------------------------------------------------------------

def test_v5_missing_proposals_fails():
    result = _v5_v6.check_run_v5(None, {"fields": {}})
    assert result["ok"] is False
    assert "proposals.json missing" in result["errors"][0]
    assert result["clean"] == 0
    assert result["total"] == 0


def test_v5_empty_proposals_list_passes():
    proposals = {"language": "en", "proposals": [], "questions": []}
    answers = {"fields": {"background": "Some background text."}}
    result = _v5_v6.check_run_v5(proposals, answers)
    assert result["ok"] is True
    assert result["clean"] == 0
    assert result["total"] == 0
    assert result["errors"] == []


def test_v5_summarize_all_clean():
    results = [
        {"v5": {"ok": True, "clean": 2, "total": 2, "errors": []}},
        {"v5": {"ok": True, "clean": 1, "total": 1, "errors": []}},
    ]
    line, ok = _v5_v6.summarize_v5(results)
    assert line == "V5: 3/3 proposals clean"
    assert ok is True


def test_v5_summarize_some_flagged():
    results = [
        {"v5": {"ok": True, "clean": 2, "total": 2, "errors": []}},
        {"v5": {"ok": False, "clean": 0, "total": 1, "errors": ["flagged: p1"]}},
    ]
    line, ok = _v5_v6.summarize_v5(results)
    assert line == "V5: 2/3 proposals clean"
    assert ok is False


def test_v5_summarize_no_v5_results():
    results = [{"fixture": "a.docx", "run": 1, "error": "timeout"}]
    line, ok = _v5_v6.summarize_v5(results)
    assert line is None
    assert ok is True


def test_v5_summarize_counts_missing_as_failure():
    """Missing proposals (None result) is counted in the summary and fails."""
    results = [{"v5": {"ok": False, "clean": 0, "total": 0, "errors": ["proposals.json missing"]}}]
    line, ok = _v5_v6.summarize_v5(results)
    assert line == "V5: 0/0 proposals clean"
    assert ok is False


# ---------------------------------------------------------------------------
# V6: check_run_v6
# ---------------------------------------------------------------------------

def test_v6_missing_reviewed_docx_fails():
    result = _v5_v6.check_run_v6(FIXTURES / "idea-v12-sample.docx", None)
    assert result["ok"] is False
    assert "reviewed.docx missing" in result["errors"][0]


def test_v6_nonexistent_reviewed_path_fails(tmp_path):
    result = _v5_v6.check_run_v6(
        FIXTURES / "idea-v12-sample.docx",
        tmp_path / "nonexistent.reviewed.docx",
    )
    assert result["ok"] is False
    assert "reviewed.docx missing" in result["errors"][0]


def test_v6_unmodified_copy_passes(tmp_path):
    """reviewed.docx is an unchanged copy of original — reject_all no-op — passes."""
    fixture = FIXTURES / "idea-v12-sample.docx"
    reviewed = tmp_path / "reviewed.docx"
    shutil.copy(str(fixture), str(reviewed))
    result = _v5_v6.check_run_v6(fixture, reviewed)
    assert result["ok"] is True
    assert result["errors"] == []


def test_v6_different_content_fails(tmp_path):
    """reviewed.docx with different table content — texts differ after reject_all — fails."""
    fixture = FIXTURES / "idea-v12-sample.docx"
    different_doc = Document()
    different_doc.add_paragraph("Completely different document content.")
    reviewed = tmp_path / "different.docx"
    different_doc.save(str(reviewed))
    result = _v5_v6.check_run_v6(fixture, reviewed)
    assert result["ok"] is False
    assert result["errors"]


def test_v6_body_paragraph_mismatch_fails(tmp_path):
    """Body paragraph differs but table content is the same — V6 must fail."""
    orig = Document()
    orig.add_paragraph("Original title paragraph")
    orig.add_table(1, 1).cell(0, 0).paragraphs[0].text = "Same cell"
    orig_path = tmp_path / "orig.docx"
    orig.save(str(orig_path))

    reviewed = Document()
    reviewed.add_paragraph("Different title paragraph")
    reviewed.add_table(1, 1).cell(0, 0).paragraphs[0].text = "Same cell"
    rev_path = tmp_path / "reviewed.docx"
    reviewed.save(str(rev_path))

    result = _v5_v6.check_run_v6(orig_path, rev_path)
    assert result["ok"] is False, "body paragraph mismatch must fail V6"
    assert result["errors"]


def test_v6_summarize_all_pass():
    results = [
        {"v6": {"ok": True, "errors": []}},
        {"v6": {"ok": True, "errors": []}},
    ]
    line, ok = _v5_v6.summarize_v6(results)
    assert line == "V6: 2/2 reject-all identical"
    assert ok is True


def test_v6_summarize_some_fail():
    results = [
        {"v6": {"ok": True, "errors": []}},
        {"v6": {"ok": False, "errors": ["reject-all text mismatch"]}},
    ]
    line, ok = _v5_v6.summarize_v6(results)
    assert line == "V6: 1/2 reject-all identical"
    assert ok is False


def test_v6_summarize_no_v6_results():
    results = [{"fixture": "a.docx", "run": 1, "error": "timeout"}]
    line, ok = _v5_v6.summarize_v6(results)
    assert line is None
    assert ok is True


# ---------------------------------------------------------------------------
# Stale-file scenario
# ---------------------------------------------------------------------------

def test_v5_v6_stale_file_runner_returns_none():
    """When runner returns None for proposals/reviewed_docx (run skipped steps 9-10),
    V5 and V6 fail — not silently pass using stale on-disk data from a prior run."""
    answers = {"fields": {"background": "Some background text."}}
    v5 = _v5_v6.check_run_v5(None, answers)
    v6 = _v5_v6.check_run_v6(FIXTURES / "idea-v12-sample.docx", None)
    assert v5["ok"] is False
    assert v6["ok"] is False


# ---------------------------------------------------------------------------
# Format functions
# ---------------------------------------------------------------------------

def test_format_v5_ok():
    v5 = {"ok": True, "clean": 3, "total": 3, "errors": []}
    assert "V5: 3/3 proposals clean" in _v5_v6.format_run_v5(v5)


def test_format_v5_fail():
    v5 = {"ok": False, "clean": 1, "total": 2, "errors": ["flagged: p2"]}
    out = _v5_v6.format_run_v5(v5)
    assert "V5: 1/2" in out
    assert "flagged: p2" in out


def test_format_v6_ok():
    assert "V6: reject-all identical" in _v5_v6.format_run_v6({"ok": True, "errors": []})


def test_format_v6_fail():
    out = _v5_v6.format_run_v6({"ok": False, "errors": ["reviewed.docx missing"]})
    assert "V6: FAIL" in out
    assert "reviewed.docx missing" in out


def test_format_v5_none_returns_empty():
    assert _v5_v6.format_run_v5(None) == ""


def test_format_v6_none_returns_empty():
    assert _v5_v6.format_run_v6(None) == ""


# ---------------------------------------------------------------------------
# Integration: _report includes V5/V6 output and correct exit codes
# ---------------------------------------------------------------------------

def _load_run_eval():
    spec = importlib.util.spec_from_file_location("run_eval", SCRIPTS / "run_eval.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_report_includes_v5_v6_lines(capsys):
    _run_eval = _load_run_eval()
    results = [
        {
            "fixture": "a.docx", "run": 1, "passed": True, "violations": [],
            "v5": {"ok": True, "clean": 2, "total": 2, "errors": []},
            "v6": {"ok": True, "errors": []},
        },
    ]
    code = _run_eval._report(results)
    out = capsys.readouterr().out
    assert "V5:" in out
    assert "V6:" in out
    assert code == 0


def test_report_fails_on_v5_flag(capsys):
    _run_eval = _load_run_eval()
    results = [
        {
            "fixture": "a.docx", "run": 1, "passed": True, "violations": [],
            "v5": {"ok": False, "clean": 0, "total": 1, "errors": ["flagged: p1"]},
            "v6": {"ok": True, "errors": []},
        },
    ]
    code = _run_eval._report(results)
    assert code == 1


def test_report_fails_on_v6_mismatch(capsys):
    _run_eval = _load_run_eval()
    results = [
        {
            "fixture": "a.docx", "run": 1, "passed": True, "violations": [],
            "v5": {"ok": True, "clean": 0, "total": 0, "errors": []},
            "v6": {"ok": False, "errors": ["reject-all text mismatch"]},
        },
    ]
    code = _run_eval._report(results)
    assert code == 1
