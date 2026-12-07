"""Extract and compare facts from proposal replacements against source text.

Public API: check_facts(replacement, source_text, lang) -> list[str]
Fact types: amounts (€/EUR), percentages, plain numbers, dates, names.
Numbers and amounts are compared by locale-aware value (en/nl notation).
"""
import re
import yaml
from decimal import Decimal, InvalidOperation
from pathlib import Path

_LOCALES_DIR = Path(__file__).parent.parent / "locales"
_AMOUNT_RE = re.compile(r'(?:€|EUR)\s*([\d.,]+)\s*(k|mln|m(?!\w))?', re.IGNORECASE)
_PERCENT_RE = re.compile(r'([\d.,]+)\s*%')
_RAW_NUM_RE = re.compile(r'\b[\d.,]+\b')
_NAME_RE = re.compile(r'\b[^\W\d_]{2,}\b')
_MULTIPLIERS = {"k": Decimal(1000), "mln": Decimal(1_000_000), "m": Decimal(1_000_000)}


def _load_locale(lang: str) -> dict:
    path = _LOCALES_DIR / f"{lang}.yaml"
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _locale_months(lang: str) -> list[str]:
    return _load_locale(lang).get("months", [])


def _all_strings(obj) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in _all_strings(v)]
    if isinstance(obj, list):
        return [s for item in obj for s in _all_strings(item)]
    return []


def _locale_vocab(lang: str) -> frozenset[str]:
    return frozenset(
        word
        for s in _all_strings(_load_locale(lang))
        for word in re.findall(r'\b[^\W\d_]{2,}\b', s)
        if word[0].isupper()
    )


def _parse_num(raw: str, lang: str) -> Decimal | None:
    s = raw.strip()
    if lang == "nl":
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", "")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def _strip_non_num(text: str) -> str:
    """Remove amounts and percentages so they aren't re-extracted as plain numbers."""
    return _PERCENT_RE.sub(" ", _AMOUNT_RE.sub(" ", text))


def _amount_values(text: str, lang: str) -> set[Decimal]:
    values: set[Decimal] = set()
    for m in _AMOUNT_RE.finditer(text):
        v = _parse_num(m.group(1), lang)
        if v is None:
            continue
        suffix = (m.group(2) or "").lower()
        values.add(v * _MULTIPLIERS.get(suffix, Decimal(1)))
    return values


def _percent_values(text: str, lang: str) -> set[Decimal]:
    values: set[Decimal] = set()
    for m in _PERCENT_RE.finditer(text):
        v = _parse_num(m.group(1), lang)
        if v is not None:
            values.add(v)
    return values


def _num_values(text: str, lang: str) -> set[Decimal]:
    values: set[Decimal] = set()
    for m in _RAW_NUM_RE.finditer(_strip_non_num(text)):
        v = _parse_num(m.group(0), lang)
        if v is not None:
            values.add(v)
    return values


def _build_date_re(lang: str) -> re.Pattern:
    months = _locale_months(lang)
    numeric = r'\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4}'
    if not months:
        return re.compile(rf'\b(?:{numeric})\b')
    alt = "|".join(re.escape(m) for m in months)
    named = (
        rf'\d{{1,2}}\s+(?:{alt})\s+\d{{4}}'
        rf'|(?:{alt})\s+\d{{1,2}}[,.]?\s+\d{{4}}'
    )
    return re.compile(rf'\b(?:{numeric}|{named})\b', re.IGNORECASE)


def _normalize_date(raw: str, months: list[str]) -> str | None:
    month_map = {m.lower(): i + 1 for i, m in enumerate(months)}
    if m := re.match(r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', raw):
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    if m := re.match(r'(\d{1,2})[-/](\d{1,2})[-/](\d{4})', raw):
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    for pat, (di, mi, yi) in [
        (r'(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', (1, 2, 3)),
        (r'([A-Za-z]+)\s+(\d{1,2})[,.]?\s+(\d{4})', (2, 1, 3)),
    ]:
        if m := re.match(pat, raw.strip(), re.IGNORECASE):
            day = int(m.group(di))
            mon_name = m.group(mi)
            year = m.group(yi)
            mon = month_map.get(mon_name.lower())
            if mon:
                return f"{year}-{mon:02d}-{day:02d}"
    return None


def _date_values(text: str, lang: str) -> set[str]:
    months = _locale_months(lang)
    dates: set[str] = set()
    for m in _build_date_re(lang).finditer(text):
        norm = _normalize_date(m.group(0), months)
        if norm:
            dates.add(norm)
    return dates


def _is_sentence_initial(text: str, pos: int) -> bool:
    before = text[:pos]
    return not before.strip() or bool(re.search(r'[.!?\n]\s*$', before))


def _new_names(replacement: str, source_text: str, lang: str) -> list[str]:
    vocab = _locale_vocab(lang)
    source_lower = {w.lower() for w in re.findall(r'\b\w+\b', source_text)}
    return [
        m.group(0)
        for m in _NAME_RE.finditer(replacement)
        if m.group(0)[0].isupper()
        and not _is_sentence_initial(replacement, m.start())
        and m.group(0).lower() not in source_lower
        and m.group(0) not in vocab
    ]


def check_facts(replacement: str, source_text: str, lang: str) -> list[str]:
    """Return fact strings in replacement that are absent from source_text."""
    flagged: list[str] = []

    src_amounts = _amount_values(source_text, lang)
    for m in _AMOUNT_RE.finditer(replacement):
        v = _parse_num(m.group(1), lang)
        if v is None:
            continue
        suffix = (m.group(2) or "").lower()
        if v * _MULTIPLIERS.get(suffix, Decimal(1)) not in src_amounts:
            flagged.append(f"new amount: {m.group(0).strip()}")

    src_pcts = _percent_values(source_text, lang)
    for m in _PERCENT_RE.finditer(replacement):
        v = _parse_num(m.group(1), lang)
        if v is not None and v not in src_pcts:
            flagged.append(f"new percentage: {m.group(0).strip()}")

    src_nums = _num_values(source_text, lang)
    for m in _RAW_NUM_RE.finditer(_strip_non_num(replacement)):
        v = _parse_num(m.group(0), lang)
        if v is not None and v not in src_nums:
            flagged.append(f"new number: {m.group(0).strip()}")

    src_dates = _date_values(source_text, lang)
    for d in _date_values(replacement, lang):
        if d not in src_dates:
            flagged.append(f"new date: {d}")

    for name in _new_names(replacement, source_text, lang):
        flagged.append(f"new name: {name}")

    return flagged
