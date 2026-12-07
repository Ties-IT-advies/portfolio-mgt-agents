"""Locate a text span in paragraph runs and replace with del+ins elements."""
import copy
from lxml import etree

_W_ = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_XML_ = "{http://www.w3.org/XML/1998/namespace}"


def _run_els(p_el):
    return [c for c in p_el if c.tag == _W_ + "r"]


def _run_text(r_el):
    t = r_el.find(_W_ + "t")
    return (t.text or "") if t is not None else ""


def _set_text(r_el, text):
    t = r_el.find(_W_ + "t")
    if t is not None:
        t.text = text


def _split(r_el, offset):
    """Split r_el at offset; return new right-hand run."""
    full = _run_text(r_el)
    _set_text(r_el, full[:offset])
    new_r = copy.deepcopy(r_el)
    _set_text(new_r, full[offset:])
    r_el.addnext(new_r)
    return new_r


def _build_offsets(p_el):
    """Return list of (run_el, start_pos) for all runs in p_el."""
    offsets = []
    pos = 0
    for r in _run_els(p_el):
        offsets.append((r, pos))
        pos += len(_run_text(r))
    return offsets


def replace_span(para, original, del_el, ins_el):
    """Replace first occurrence of *original* in *para* with del_el + ins_el.

    Inserts del_el (pre-populated with original text) and ins_el where the
    matched runs were, then discards the original runs. Returns True on
    success, False when *original* is not found.
    """
    p_el = para._p

    offsets = _build_offsets(p_el)
    full_text = "".join(_run_text(r) for r, _ in offsets)
    idx = full_text.find(original)
    if idx < 0:
        return False
    span_end = idx + len(original)

    # Split at start boundary
    for r, o in offsets:
        rlen = len(_run_text(r))
        if o <= idx < o + rlen:
            if idx - o > 0:
                _split(r, idx - o)
            break
    offsets = _build_offsets(p_el)

    # Split at end boundary
    for r, o in reversed(offsets):
        rlen = len(_run_text(r))
        if o < span_end <= o + rlen:
            if span_end - o < rlen:
                _split(r, span_end - o)
            break
    offsets = _build_offsets(p_el)

    # Collect matched runs
    matched = [r for r, o in offsets if idx <= o < span_end]
    if not matched:
        return False

    matched[0].addprevious(del_el)
    del_el.addnext(ins_el)
    for r in matched:
        p_el.remove(r)  # del_el is pre-populated; discard the original runs
    return True
