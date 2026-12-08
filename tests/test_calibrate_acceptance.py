"""Tests for calibrate_acceptance.py — no model calls; synthetic reviewed-final docs."""
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pytest
from docx import Document

SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from tracked_changes import accept_all, reject_all
from write_tracked_docx import apply_all


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_acceptance = _load("calibrate_acceptance", "calibrate_acceptance.py")
_acceptance_report = _load("calibrate_acceptance_report", "calibrate_acceptance_report.py")

classify_proposal = _acceptance.classify_proposal
run_acceptance = _acceptance.run_acceptance
report_acceptance = _acceptance_report.report_acceptance


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_doc(field_text: str) -> Document:
    doc = Document()
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Background"
    table.rows[0].cells[1].paragraphs[0].add_run(field_text)
    return doc


def _round_trip(doc: Document) -> Document:
    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return Document(buf)


def _save_docx(doc: Document, path: Path) -> None:
    buf = BytesIO()
    doc.save(buf)
    path.write_bytes(buf.getvalue())


def _fake_extractor(field_text: dict):
    return lambda _path: {"fields": field_text}


def _make_proposals_file(tmp_dir: Path, proposals: list[dict]) -> None:
    tmp_dir.mkdir(parents=True, exist_ok=True)
    path = tmp_dir / "idea.proposals.json"
    path.write_text(
        json.dumps({"proposals": proposals, "questions": [], "source": "test", "language": "en"}),
        encoding="utf-8",
    )


def _set_mtime(path: Path, dt: datetime) -> None:
    ts = dt.timestamp()
    os.utime(path, (ts, ts))


# ---------------------------------------------------------------------------
# Unit tests: classify_proposal
# ---------------------------------------------------------------------------

def test_classify_accepted_when_replacement_present_original_absent():
    proposal = {"field": "background", "original": "old text", "replacement": "new text"}
    assert classify_proposal(proposal, {"background": "new text"}) == "accepted"


def test_classify_rejected_when_original_present():
    proposal = {"field": "background", "original": "old text", "replacement": "new text"}
    assert classify_proposal(proposal, {"background": "old text"}) == "rejected"


def test_classify_edited_when_neither_present():
    proposal = {"field": "background", "original": "old text", "replacement": "new text"}
    assert classify_proposal(proposal, {"background": "completely different"}) == "edited"


def test_classify_rejected_when_both_present():
    # Both present means original survived (rejected, not fully accepted)
    proposal = {"field": "background", "original": "old", "replacement": "new"}
    assert classify_proposal(proposal, {"background": "old and new text"}) == "rejected"


def test_classify_accepted_extension():
    # Extended rewrite: replacement contains the original as a prefix.
    # After PM accepts in Word, text = replacement; original is a substring of replacement,
    # so the old containment check would wrongly return 'rejected'.
    proposal = {"field": "background", "original": "A", "replacement": "A, measured by B"}
    assert classify_proposal(proposal, {"background": "A, measured by B"}) == "accepted"


def test_classify_rejected_shortening():
    # Shortened rewrite: replacement is a prefix of original.
    # After PM rejects in Word, text = original; replacement is a substring of original,
    # but original is present so the result must be 'rejected'.
    proposal = {"field": "background", "original": "A because B", "replacement": "A"}
    assert classify_proposal(proposal, {"background": "A because B"}) == "rejected"


# ---------------------------------------------------------------------------
# Integration: build real reviewed-final.docx with accept_all / reject_all
# ---------------------------------------------------------------------------

def _make_simple_proposal():
    return {
        "id": "bg-1", "field": "background",
        "original": "Old background text.",
        "replacement": "New background text.",
        "reason": "clearer",
    }


def test_accept_all_classifies_as_accepted(tmp_path):
    proposal = _make_simple_proposal()
    proposals_data = {"proposals": [proposal], "questions": []}
    assessment = {"fields": [], "missing_field_questions": []}

    doc = _make_doc(proposal["original"])
    apply_all(doc, proposals_data, assessment, "en")
    accept_all(doc)
    doc = _round_trip(doc)

    reviewed_path = tmp_path / "reviewed-final.docx"
    _save_docx(doc, reviewed_path)

    from extract_idea import extract
    answers = extract(reviewed_path)
    result = classify_proposal(proposal, answers.get("fields", {}))
    assert result == "accepted"


def test_reject_all_classifies_as_rejected(tmp_path):
    proposal = _make_simple_proposal()
    proposals_data = {"proposals": [proposal], "questions": []}
    assessment = {"fields": [], "missing_field_questions": []}

    doc = _make_doc(proposal["original"])
    apply_all(doc, proposals_data, assessment, "en")
    reject_all(doc)
    doc = _round_trip(doc)

    reviewed_path = tmp_path / "reviewed-final.docx"
    _save_docx(doc, reviewed_path)

    from extract_idea import extract
    answers = extract(reviewed_path)
    result = classify_proposal(proposal, answers.get("fields", {}))
    assert result == "rejected"


# ---------------------------------------------------------------------------
# run_acceptance: pending, no_proposals, ok
# ---------------------------------------------------------------------------

def test_pending_when_no_reviewed_final(tmp_path):
    cal_dir = tmp_path / "calibration"
    (cal_dir / "case-01").mkdir(parents=True)
    (cal_dir / "case-01" / "idea.docx").touch()
    runs_dir = tmp_path / "calibration-runs"
    runs_dir.mkdir()

    results = run_acceptance(cal_dir, runs_dir, extractor=lambda p: {"fields": {}})

    assert len(results) == 1
    assert results[0]["status"] == "pending"


def test_no_proposals_when_runs_dir_empty(tmp_path):
    cal_dir = tmp_path / "calibration"
    (cal_dir / "case-01").mkdir(parents=True)
    (cal_dir / "case-01" / "idea.docx").touch()
    (cal_dir / "case-01" / "reviewed-final.docx").touch()
    runs_dir = tmp_path / "calibration-runs"
    runs_dir.mkdir()

    results = run_acceptance(cal_dir, runs_dir, extractor=lambda p: {"fields": {}})

    assert results[0]["status"] == "no_proposals"


def test_counts_all_accepted(tmp_path):
    proposal = {"id": "bg-1", "field": "background", "original": "old", "replacement": "new"}
    cal_dir = tmp_path / "calibration"
    (cal_dir / "case-01" / "idea.docx").parent.mkdir(parents=True)
    (cal_dir / "case-01" / "idea.docx").touch()
    (cal_dir / "case-01" / "reviewed-final.docx").touch()
    _make_proposals_file(tmp_path / "calibration-runs" / "20261201T000000Z" / "case-01", [proposal])
    runs_dir = tmp_path / "calibration-runs"

    results = run_acceptance(
        cal_dir, runs_dir,
        extractor=_fake_extractor({"background": "new text with new in it"}),
    )

    assert results[0]["accepted"] == 1
    assert results[0]["rejected"] == 0
    assert results[0]["acceptance_rate"] == pytest.approx(1.0)


def test_counts_all_rejected(tmp_path):
    proposal = {"id": "bg-1", "field": "background", "original": "old text", "replacement": "new"}
    cal_dir = tmp_path / "calibration"
    (cal_dir / "case-01" / "idea.docx").parent.mkdir(parents=True)
    (cal_dir / "case-01" / "idea.docx").touch()
    (cal_dir / "case-01" / "reviewed-final.docx").touch()
    _make_proposals_file(tmp_path / "calibration-runs" / "20261201T000000Z" / "case-01", [proposal])
    runs_dir = tmp_path / "calibration-runs"

    results = run_acceptance(
        cal_dir, runs_dir,
        extractor=_fake_extractor({"background": "old text unchanged"}),
    )

    assert results[0]["rejected"] == 1
    assert results[0]["accepted"] == 0


def test_selects_run_before_mtime_not_after(tmp_path):
    """Picks the newest run not newer than reviewed-final.docx; ignores runs after mtime."""
    proposal_old = {
        "id": "bg-1", "field": "background",
        "original": "before", "replacement": "after",
    }
    proposal_new = {
        "id": "bg-1", "field": "background",
        "original": "before", "replacement": "completely different",
    }
    cal_dir = tmp_path / "calibration"
    (cal_dir / "case-01").mkdir(parents=True)
    (cal_dir / "case-01" / "idea.docx").touch()
    reviewed = cal_dir / "case-01" / "reviewed-final.docx"
    reviewed.touch()
    # PM saved reviewed-final.docx on 2026-11-15
    _set_mtime(reviewed, datetime(2026, 11, 15, 0, 0, 0, tzinfo=timezone.utc))

    runs_dir = tmp_path / "calibration-runs"
    # Run the PM reviewed (2026-11-01, before mtime)
    _make_proposals_file(runs_dir / "20261101T000000Z" / "case-01", [proposal_old])
    # Run added after PM reviewed (2026-12-01, after mtime) — must be ignored
    _make_proposals_file(runs_dir / "20261201T000000Z" / "case-01", [proposal_new])

    results = run_acceptance(
        cal_dir, runs_dir,
        extractor=_fake_extractor({"background": "after text"}),
    )

    # Must use 20261101 run: original="before" absent, replacement="after" present → accepted
    assert results[0]["status"] == "ok"
    assert results[0]["accepted"] == 1


def test_no_matching_run_status_when_all_runs_newer(tmp_path):
    """When every run is newer than reviewed-final.docx, status is no_matching_run."""
    proposal = {"id": "bg-1", "field": "background", "original": "old", "replacement": "new"}
    cal_dir = tmp_path / "calibration"
    (cal_dir / "case-01").mkdir(parents=True)
    (cal_dir / "case-01" / "idea.docx").touch()
    reviewed = cal_dir / "case-01" / "reviewed-final.docx"
    reviewed.touch()
    # reviewed-final saved before the only run exists
    _set_mtime(reviewed, datetime(2026, 11, 1, 0, 0, 0, tzinfo=timezone.utc))

    runs_dir = tmp_path / "calibration-runs"
    _make_proposals_file(runs_dir / "20261201T000000Z" / "case-01", [proposal])

    results = run_acceptance(
        cal_dir, runs_dir,
        extractor=_fake_extractor({"background": "new"}),
    )

    assert results[0]["status"] == "no_matching_run"


# ---------------------------------------------------------------------------
# report_acceptance: exit codes
# ---------------------------------------------------------------------------

def test_report_exit_zero_above_threshold(capsys):
    results = [{"case": "case-01", "status": "ok", "accepted": 3, "rejected": 0, "edited": 0,
                "acceptance_rate": 1.0}]
    code = report_acceptance(results)
    assert code == 0


def test_report_exit_one_below_threshold(capsys):
    results = [{"case": "case-01", "status": "ok", "accepted": 1, "rejected": 2, "edited": 0,
                "acceptance_rate": 1 / 3}]
    code = report_acceptance(results)
    out = capsys.readouterr().out
    assert code == 1
    assert "FAIL" in out


def test_report_pending_does_not_affect_exit_code(capsys):
    results = [{"case": "case-01", "status": "pending"}]
    code = report_acceptance(results)
    assert code == 0


def test_report_edited_counts_as_not_accepted(capsys):
    results = [{"case": "case-01", "status": "ok", "accepted": 0, "rejected": 0, "edited": 2,
                "acceptance_rate": 0.0}]
    code = report_acceptance(results)
    out = capsys.readouterr().out
    assert code == 1
    assert "edited=2" in out


def test_report_no_matching_run_does_not_affect_exit_code(capsys):
    results = [{"case": "case-01", "status": "no_matching_run"}]
    code = report_acceptance(results)
    out = capsys.readouterr().out
    assert code == 0
    assert "pending" in out
