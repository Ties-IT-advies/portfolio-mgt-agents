"""Layout-specific table and paragraph readers for Project Idea .docx."""
import re


def normalize_label(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text.rstrip(":")


def cell_text(cell) -> str:
    return "\n".join(p.text for p in cell.paragraphs).strip()


def is_single_column(table) -> bool:
    """Return True when every row in the table has exactly one unique cell."""
    for row in table.rows:
        if row.cells:
            unique = len(set(c._tc for c in row.cells))
            return unique == 1
    return True


def build_prefix_map(label_map: dict[str, str]) -> dict[str, str]:
    """Map normalized label-prefix (before first parenthesis) → field_id.

    Allows matching 'Opgemaakt door' in an inline header paragraph against
    the full locale label 'Opgemaakt door (Naam en functie)'.
    """
    prefix_map: dict[str, str] = {}
    for norm_label, fid in label_map.items():
        prefix = re.sub(r"\s*\(.*\)\s*$", "", norm_label).strip()
        if prefix and prefix != norm_label:
            prefix_map[prefix] = fid
    return prefix_map


def extract_two_column_table(
    table,
    label_map: dict[str, str],
    guidance_set: dict[str, set],
) -> tuple[dict[str, str], list[str]]:
    """Extract fields from a two-column (label | answer) table."""
    fields: dict[str, str] = {}
    unmatched: list[str] = []
    for row in table.rows:
        if len(row.cells) < 2:
            continue
        raw_label = row.cells[0].text.strip()
        raw_answer = cell_text(row.cells[1])
        norm = normalize_label(raw_label)
        field_id = label_map.get(norm)
        if field_id is None:
            if raw_label:
                unmatched.append(raw_label)
            continue
        guidances = guidance_set.get(field_id, set())
        fields[field_id] = "" if raw_answer in guidances else raw_answer
    return fields, unmatched


def extract_single_column_table(
    table,
    label_map: dict[str, str],
    guidance_set: dict[str, set],
) -> tuple[dict[str, str], list[str]]:
    """Extract fields from a single-column (label row → answer row) table.

    Label rows are identified by their text matching a known label; answer
    rows are never matched by position alone.
    """
    fields: dict[str, str] = {}
    unmatched: list[str] = []
    rows = list(table.rows)
    i = 0
    while i < len(rows):
        raw_label = cell_text(rows[i].cells[0])
        norm = normalize_label(raw_label)
        field_id = label_map.get(norm)
        if field_id is not None:
            if i + 1 < len(rows):
                raw_answer = cell_text(rows[i + 1].cells[0])
                guidances = guidance_set.get(field_id, set())
                fields[field_id] = "" if raw_answer in guidances else raw_answer
                i += 2
            else:
                fields[field_id] = ""
                i += 1
        else:
            if raw_label:
                unmatched.append(raw_label)
            i += 1
    return fields, unmatched


def _parse_inline_header(text: str, label_map: dict, prefix_map: dict) -> dict[str, str]:
    """Parse 'Key: value   Key: value' into {field_id: value}."""
    result: dict[str, str] = {}
    segments = re.split(r"[ \t]{2,}|\t", text)
    for seg in segments:
        if ":" not in seg:
            continue
        key, _, value = seg.partition(":")
        norm_key = normalize_label(key.strip())
        fid = label_map.get(norm_key) or prefix_map.get(norm_key)
        if fid:
            result[fid] = value.strip()
    return result


def extract_header_paragraph(doc, label_map: dict) -> dict[str, str]:
    """Find and parse an inline header paragraph (Key: val   Key: val …).

    Returns {field_id: value} for any header fields found; empty dict if none.
    """
    prefix_map = build_prefix_map(label_map)
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text or ":" not in text:
            continue
        fields = _parse_inline_header(text, label_map, prefix_map)
        if len(fields) >= 2:
            return fields
    return {}
