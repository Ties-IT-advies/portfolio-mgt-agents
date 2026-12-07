"""Raw OXML builders for Word tracked-change and comment-range elements."""
import copy
from lxml import etree

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_XML = "http://www.w3.org/XML/1998/namespace"
_W_ = "{" + _W + "}"
_XML_ = "{" + _XML + "}"
CHANGE_DATE = "2026-12-07T00:00:00Z"


def _qn(tag):
    return _W_ + tag


def make_del(change_id, text, rpr_el=None, author="Idea Gate"):
    el = etree.Element(_qn("del"))
    el.set(_qn("id"), str(change_id))
    el.set(_qn("author"), author)
    el.set(_qn("date"), CHANGE_DATE)
    r = etree.SubElement(el, _qn("r"))
    if rpr_el is not None:
        r.append(copy.deepcopy(rpr_el))
    t = etree.SubElement(r, _qn("delText"))
    t.set(_XML_ + "space", "preserve")
    t.text = text
    return el


def make_ins(change_id, text, rpr_el=None, author="Idea Gate"):
    el = etree.Element(_qn("ins"))
    el.set(_qn("id"), str(change_id))
    el.set(_qn("author"), author)
    el.set(_qn("date"), CHANGE_DATE)
    r = etree.SubElement(el, _qn("r"))
    if rpr_el is not None:
        r.append(copy.deepcopy(rpr_el))
    t = etree.SubElement(r, _qn("t"))
    t.set(_XML_ + "space", "preserve")
    t.text = text
    return el


def comment_range_start(cid):
    el = etree.Element(_qn("commentRangeStart"))
    el.set(_qn("id"), str(cid))
    return el


def comment_range_end(cid):
    el = etree.Element(_qn("commentRangeEnd"))
    el.set(_qn("id"), str(cid))
    return el


def comment_reference_run(cid):
    r = etree.Element(_qn("r"))
    ref = etree.SubElement(r, _qn("commentReference"))
    ref.set(_qn("id"), str(cid))
    return r
