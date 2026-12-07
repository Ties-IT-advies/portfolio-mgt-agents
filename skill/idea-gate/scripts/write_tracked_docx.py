"""Write proposals and assessment as tracked changes and comments into a .docx copy.

CLI: python write_tracked_docx.py <docx> <dir>/<stem>
Reads: <stem>.proposals.json and <stem>.assessment.json
Writes: <stem>.reviewed.docx  (original .docx is never modified)
"""
import argparse
import copy
import json
import sys
from pathlib import Path

import yaml
from docx import Document

_SCRIPTS = Path(__file__).parent
sys.path.insert(0, str(_SCRIPTS))

from i18n import text as _i18n
from layout_readers import is_single_column, normalize_label
from oxml_helpers import (
    comment_range_end,
    comment_range_start,
    comment_reference_run,
    make_del,
    make_ins,
)
from run_splitter import replace_span

_LOCALES = _SCRIPTS.parent / "locales"
_W_ = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _all_label_maps():
    result = {}
    for lang in ("en", "nl"):
        with (_LOCALES / f"{lang}.yaml").open(encoding="utf-8") as fh:
            for fid, entry in yaml.safe_load(fh).get("fields", {}).items():
                label = entry.get("label", "")
                if label:
                    result[normalize_label(label)] = fid
    return result


def _field_paragraphs(doc):
    label_map = _all_label_maps()
    result = {}
    for table in doc.tables:
        rows = list(table.rows)
        if is_single_column(table):
            i = 0
            while i < len(rows):
                fid = label_map.get(normalize_label(rows[i].cells[0].text.strip()))
                if fid and i + 1 < len(rows):
                    result[fid] = list(rows[i + 1].cells[0].paragraphs)
                    i += 2
                else:
                    i += 1
        else:
            for row in rows:
                if len(row.cells) >= 2:
                    fid = label_map.get(normalize_label(row.cells[0].text.strip()))
                    if fid:
                        result[fid] = list(row.cells[1].paragraphs)
    return result


def _title_para(doc):
    for para in doc.paragraphs:
        if para.style and "Heading 1" in (para.style.name or ""):
            return para
    return None


def _author(lang):
    try:
        return _i18n("tracked_changes.author", lang)
    except (KeyError, ValueError):
        return "Idea Gate"


def _add_comment(doc, para, text, author):
    r_els = [c for c in para._p if c.tag == _W_ + "r"]
    if not r_els:
        return
    comment = doc.part.comments.add_comment(text=text, author=author)
    cid = comment.comment_id
    r_els[0].addprevious(comment_range_start(cid))
    r_els[-1].addnext(comment_reference_run(cid))
    r_els[-1].addnext(comment_range_end(cid))


def _apply_proposal(doc, proposal, field_paras, change_id, lang):
    fid = proposal["field"]
    original = proposal["original"]
    replacement = proposal["replacement"]
    reason = proposal["reason"]
    au = _author(lang)

    for para in field_paras.get(fid, []):
        r_els = [c for c in para._p if c.tag == _W_ + "r"]
        rpr_el = r_els[0].find(_W_ + "rPr") if r_els else None
        rpr = copy.deepcopy(rpr_el) if rpr_el is not None else None
        del_el = make_del(change_id, au)
        ins_el = make_ins(change_id + 1, replacement, rpr, au)
        if replace_span(para, original, del_el, ins_el):
            comment = doc.part.comments.add_comment(text=reason, author=au)
            cid = comment.comment_id
            del_el.addprevious(comment_range_start(cid))
            ins_el.addnext(comment_reference_run(cid))
            ins_el.addnext(comment_range_end(cid))
            change_id += 2
            return change_id, True
    return change_id, False


def _field_comment(doc, fid, text, field_paras, title, lang):
    au = _author(lang)
    paras = field_paras.get(fid, [])
    target = paras[0] if paras else title
    if target:
        _add_comment(doc, target, text, au)


def apply_all(doc, proposals, assessment, lang):
    field_paras = _field_paragraphs(doc)
    title = _title_para(doc)
    change_id = 1
    unplaced = []

    for p in proposals.get("proposals", []):
        change_id, placed = _apply_proposal(doc, p, field_paras, change_id, lang)
        if not placed:
            unplaced.append(p["id"])

    for q in proposals.get("questions", []):
        _field_comment(doc, q["field"], q["question"], field_paras, title, lang)

    for entry in assessment.get("fields", []):
        rating = entry.get("rating", "")
        fid = entry.get("id", "")
        if rating == "insufficient" and entry.get("question"):
            _field_comment(doc, fid, entry["question"], field_paras, title, lang)
        elif rating == "point_of_attention" and entry.get("reason"):
            _field_comment(doc, fid, entry["reason"], field_paras, title, lang)

    for mfq in assessment.get("missing_field_questions", []):
        if mfq.get("question"):
            _field_comment(doc, mfq["id"], mfq["question"], field_paras, title, lang)

    return unplaced


def main():
    try:
        from cli_utils import configure_utf8_streams
        configure_utf8_streams()
    except ImportError:
        pass

    parser = argparse.ArgumentParser(
        description="Write proposals and assessment as Word tracked changes."
    )
    parser.add_argument("docx")
    parser.add_argument("stem", metavar="dir/stem")
    args = parser.parse_args()

    stem = Path(args.stem)
    with (stem.parent / (stem.name + ".proposals.json")).open(encoding="utf-8") as fh:
        proposals = json.load(fh)
    with (stem.parent / (stem.name + ".assessment.json")).open(encoding="utf-8") as fh:
        assessment = json.load(fh)

    lang = proposals.get("language", "nl")
    doc = Document(str(args.docx))
    unplaced = apply_all(doc, proposals, assessment, lang)

    out = stem.parent / (stem.name + ".reviewed.docx")
    doc.save(str(out))
    print(f"Written: {out}")

    if unplaced:
        print(f"Unplaced proposals: {', '.join(unplaced)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
