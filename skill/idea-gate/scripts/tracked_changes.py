"""reject_all / accept_all helpers for Word tracked changes."""
import copy
from lxml import etree

_W_ = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_XML_ = "{http://www.w3.org/XML/1998/namespace}"
_COMMENT_MARKUP = {
    _W_ + "commentRangeStart",
    _W_ + "commentRangeEnd",
}


def _all_p(doc):
    for el in doc.element.body.iter(_W_ + "p"):
        yield el


def _plain_run(rpr_el, text):
    r = etree.Element(_W_ + "r")
    if rpr_el is not None:
        r.append(copy.deepcopy(rpr_el))
    t = etree.SubElement(r, _W_ + "t")
    t.set(_XML_ + "space", "preserve")
    t.text = text
    return r


def _extract_runs(change_el, text_tag):
    result = []
    for r in change_el.findall(_W_ + "r"):
        rpr = r.find(_W_ + "rPr")
        t_el = r.find(_W_ + text_tag)
        result.append((rpr, (t_el.text or "") if t_el is not None else ""))
    return result


def _is_comment_ref_run(r_el):
    return r_el.find(_W_ + "commentReference") is not None


def reject_all(doc):
    """Restore deleted text, discard insertions, strip comment markup."""
    for p_el in list(_all_p(doc)):
        for child in list(p_el):
            tag = child.tag
            if tag == _W_ + "del":
                for rpr, text in _extract_runs(child, "delText"):
                    child.addprevious(_plain_run(rpr, text))
                p_el.remove(child)
            elif tag == _W_ + "ins":
                p_el.remove(child)
            elif tag in _COMMENT_MARKUP:
                p_el.remove(child)
            elif tag == _W_ + "r" and _is_comment_ref_run(child):
                p_el.remove(child)


def accept_all(doc):
    """Keep insertions, discard deletions, strip comment markup."""
    for p_el in list(_all_p(doc)):
        for child in list(p_el):
            tag = child.tag
            if tag == _W_ + "ins":
                for rpr, text in _extract_runs(child, "t"):
                    child.addprevious(_plain_run(rpr, text))
                p_el.remove(child)
            elif tag == _W_ + "del":
                p_el.remove(child)
            elif tag in _COMMENT_MARKUP:
                p_el.remove(child)
            elif tag == _W_ + "r" and _is_comment_ref_run(child):
                p_el.remove(child)
