"""Tests for write_tracked_docx: reject_all / accept_all / tracked-change markup."""
import json
import sys
from io import BytesIO
from pathlib import Path

import pytest
from docx import Document
from lxml import etree

SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"
FIXTURES = Path(__file__).parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))

from tracked_changes import accept_all, reject_all
from write_tracked_docx import apply_all

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_simple_doc(para_text: str) -> Document:
    """Minimal docx: single two-column table with Background / answer."""
    doc = Document()
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Background"
    table.rows[0].cells[1].paragraphs[0].add_run(para_text)
    return doc


def _doc_round_trip(doc: Document) -> Document:
    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return Document(buf)


def _collect_cell_texts(doc: Document) -> list[str]:
    result = []
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    result.append(para.text)
    return result


def _run_writer_on_fixture(stem: str):
    docx_path = FIXTURES / f"{stem}.docx"
    with (FIXTURES / f"{stem}.proposals.json").open(encoding="utf-8") as fh:
        proposals = json.load(fh)
    with (FIXTURES / f"{stem}.assessment.json").open(encoding="utf-8") as fh:
        assessment = json.load(fh)
    lang = proposals.get("language", "nl")
    original_doc = Document(str(docx_path))
    reviewed_doc = _doc_round_trip(original_doc)
    apply_all(reviewed_doc, proposals, assessment, lang)
    return original_doc, reviewed_doc


# ---------------------------------------------------------------------------
# Unit tests: reject_all on a hand-built document
# ---------------------------------------------------------------------------

def test_reject_all_restores_simple():
    original_text = "Handmatig voorraadbeheer via Excel leidt tot structurele problemen."
    replacement = "Handmatig voorraadbeheer veroorzaakt structurele problemen."
    proposals = {
        "proposals": [{"id": "p1", "field": "background", "original": original_text,
                        "replacement": replacement, "reason": "directere formulering"}],
        "questions": [],
    }
    assessment = {"fields": [], "missing_field_questions": []}
    doc = _make_simple_doc(original_text)
    apply_all(doc, proposals, assessment, "nl")
    reject_all(doc)
    doc = _doc_round_trip(doc)
    texts = _collect_cell_texts(doc)
    assert any(original_text in t for t in texts), f"Original text not found after reject_all. Got: {texts}"


def test_accept_all_applies_replacement():
    original_text = "Handmatig voorraadbeheer via Excel leidt tot structurele problemen."
    replacement = "Handmatig voorraadbeheer veroorzaakt structurele problemen."
    proposals = {
        "proposals": [{"id": "p1", "field": "background", "original": original_text,
                        "replacement": replacement, "reason": "directere formulering"}],
        "questions": [],
    }
    assessment = {"fields": [], "missing_field_questions": []}
    doc = _make_simple_doc(original_text)
    apply_all(doc, proposals, assessment, "nl")
    accept_all(doc)
    doc = _doc_round_trip(doc)
    texts = _collect_cell_texts(doc)
    assert any(replacement in t for t in texts), f"Replacement not found after accept_all. Got: {texts}"
    assert not any(original_text in t for t in texts), "Original text still present after accept_all."


# ---------------------------------------------------------------------------
# Fixture-based tests: weak (v12)
# ---------------------------------------------------------------------------

def test_fixture_weak_reject_all_restores_original():
    original_doc, reviewed_doc = _run_writer_on_fixture("idea-v12-weak")
    reject_all(reviewed_doc)
    reviewed_doc = _doc_round_trip(reviewed_doc)
    orig_texts = _collect_cell_texts(original_doc)
    reviewed_texts = _collect_cell_texts(reviewed_doc)
    assert orig_texts == reviewed_texts, "reject_all did not restore original cell texts for weak fixture."


def test_fixture_weak_accept_all_applies():
    with (FIXTURES / "idea-v12-weak.proposals.json").open(encoding="utf-8") as fh:
        proposals = json.load(fh)
    replacements = [p["replacement"] for p in proposals["proposals"]]
    _, reviewed_doc = _run_writer_on_fixture("idea-v12-weak")
    accept_all(reviewed_doc)
    reviewed_doc = _doc_round_trip(reviewed_doc)
    texts = _collect_cell_texts(reviewed_doc)
    full = " ".join(texts)
    for r in replacements:
        assert r in full, f"Replacement '{r[:40]}…' not found after accept_all."


# ---------------------------------------------------------------------------
# Fixture-based tests: sample (v12)
# ---------------------------------------------------------------------------

def test_fixture_sample_reject_all_restores_original():
    original_doc, reviewed_doc = _run_writer_on_fixture("idea-v12-sample")
    reject_all(reviewed_doc)
    reviewed_doc = _doc_round_trip(reviewed_doc)
    orig_texts = _collect_cell_texts(original_doc)
    reviewed_texts = _collect_cell_texts(reviewed_doc)
    assert orig_texts == reviewed_texts, "reject_all did not restore original cell texts for sample fixture."


# ---------------------------------------------------------------------------
# Markup presence tests
# ---------------------------------------------------------------------------

def test_output_has_del_ins_markup():
    _, reviewed_doc = _run_writer_on_fixture("idea-v12-weak")
    body = reviewed_doc.element.body
    del_els = body.findall(f".//{{{_W}}}del")
    ins_els = body.findall(f".//{{{_W}}}ins")
    assert del_els, "No w:del elements found in reviewed document."
    assert ins_els, "No w:ins elements found in reviewed document."


def test_output_differs_only_in_markup():
    """After reject_all the reviewed doc must match the original exactly."""
    original_doc, reviewed_doc = _run_writer_on_fixture("idea-v12-weak")
    reject_all(reviewed_doc)
    orig_texts = _collect_cell_texts(original_doc)
    reviewed_texts = _collect_cell_texts(reviewed_doc)
    assert orig_texts == reviewed_texts


# ---------------------------------------------------------------------------
# v9 real-layout fixture
# ---------------------------------------------------------------------------

def test_real_layout_reject_all():
    original_doc, reviewed_doc = _run_writer_on_fixture("idea-v9-real-layout")
    reject_all(reviewed_doc)
    reviewed_doc = _doc_round_trip(reviewed_doc)
    orig_texts = _collect_cell_texts(original_doc)
    reviewed_texts = _collect_cell_texts(reviewed_doc)
    assert orig_texts == reviewed_texts, "reject_all did not restore original cell texts for v9-real-layout."


# ---------------------------------------------------------------------------
# Review feedback tests
# ---------------------------------------------------------------------------

def test_reject_all_preserves_bold_run_formatting():
    """After reject_all, a span in a bold run must restore with bold."""
    original_text = "Bold text here."
    replacement = "Plain text here."
    proposals = {
        "proposals": [{"id": "p1", "field": "background", "original": original_text,
                        "replacement": replacement, "reason": "test"}],
        "questions": [],
    }
    assessment = {"fields": [], "missing_field_questions": []}

    doc = Document()
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Background"
    cell = table.rows[0].cells[1]
    run = cell.paragraphs[0].add_run(original_text)
    run.bold = True

    apply_all(doc, proposals, assessment, "nl")
    reject_all(doc)
    doc = _doc_round_trip(doc)

    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    for r in para.runs:
                        if original_text in r.text:
                            assert r.bold, "Bold formatting lost after reject_all."
                            return
    texts = _collect_cell_texts(doc)
    assert any(original_text in t for t in texts), f"Original text missing after reject_all. Got: {texts}"


def test_unplaced_proposal_returns_id():
    """apply_all returns the id of a proposal whose original text is absent from the doc."""
    proposals = {
        "proposals": [{"id": "p-unplaced", "field": "background",
                        "original": "Text that is not in the document.",
                        "replacement": "Some replacement.",
                        "reason": "test"}],
        "questions": [],
    }
    assessment = {"fields": [], "missing_field_questions": []}
    doc = _make_simple_doc("Completely different content.")
    unplaced = apply_all(doc, proposals, assessment, "nl")
    assert "p-unplaced" in unplaced


def test_comment_count_matches_expected_weak():
    """For idea-v12-weak, comment count equals proposals + questions + insufficient + point_of_attention + missing_field_questions."""
    with (FIXTURES / "idea-v12-weak.proposals.json").open(encoding="utf-8") as fh:
        proposals = json.load(fh)
    with (FIXTURES / "idea-v12-weak.assessment.json").open(encoding="utf-8") as fh:
        assessment = json.load(fh)

    n_proposals = len(proposals.get("proposals", []))
    n_questions = len(proposals.get("questions", []))
    n_insufficient = sum(
        1 for f in assessment.get("fields", [])
        if f.get("rating") == "insufficient" and f.get("question")
    )
    n_poi = sum(
        1 for f in assessment.get("fields", [])
        if f.get("rating") == "point_of_attention" and f.get("reason")
    )
    n_mfq = sum(1 for mfq in assessment.get("missing_field_questions", []) if mfq.get("question"))
    expected = n_proposals + n_questions + n_insufficient + n_poi + n_mfq

    lang = proposals.get("language", "nl")
    original_doc = Document(str(FIXTURES / "idea-v12-weak.docx"))
    reviewed_doc = _doc_round_trip(original_doc)
    apply_all(reviewed_doc, proposals, assessment, lang)

    actual = len(
        reviewed_doc.part.comments._element.findall(f"{{{_W}}}comment")
    )
    assert actual == expected, (
        f"Expected {expected} comments, got {actual}. "
        f"Breakdown: proposals={n_proposals}, questions={n_questions}, "
        f"insufficient={n_insufficient}, poi={n_poi}, mfq={n_mfq}"
    )
