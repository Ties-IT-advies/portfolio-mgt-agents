"""Generate Project Idea .docx fixtures from the field registry and locale files."""

import datetime
import io
import pathlib
import zipfile

import yaml
from docx import Document
from docx.shared import Pt

REPO_ROOT = pathlib.Path(__file__).parent.parent.parent
FIELDS_PATH = REPO_ROOT / "skill" / "idea-gate" / "fields.yaml"
_LOCALE_DIR = REPO_ROOT / "skill" / "idea-gate" / "locales"
OUT_DIR = pathlib.Path(__file__).parent
SAMPLES_DIR = pathlib.Path(__file__).parent / "samples"

FIXED_AUTHOR = "hall-of-automata"
FIXED_DATE = datetime.datetime(2024, 1, 1, tzinfo=datetime.timezone.utc)
FIXED_ZIP_TIME = (2024, 1, 1, 0, 0, 0)

_TITLE_PREFIXES = {"nl": "Project IDEE:", "en": "Project IDEA:"}


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)

def get_fields_for_version(registry, section, version):
    return [f for f in registry if f["section"] == section and version in f["versions"]]

def set_core_properties(doc):
    props = doc.core_properties
    props.author = FIXED_AUTHOR
    props.last_modified_by = FIXED_AUTHOR
    props.created = FIXED_DATE
    props.modified = FIXED_DATE

def add_title(doc, project_name, title_prefix="Project IDEE:"):
    p = doc.add_paragraph()
    run = p.add_run(f"{title_prefix} {project_name}")
    run.bold = True
    run.font.size = Pt(16)

def add_heading_title(doc, project_name, title_prefix="Project IDEE:"):
    doc.add_heading(f"{title_prefix} {project_name}", level=1)

def add_table(doc, rows):
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    for i, (label, value) in enumerate(rows):
        table.cell(i, 0).text = label
        table.cell(i, 1).text = value

def add_header_paragraph(doc, header_values, locale):
    parts = [f"{locale.get(fid, {}).get('label', fid)}: {value}" for fid, value in header_values.items()]
    p = doc.add_paragraph()
    run = p.add_run("   ".join(parts))
    run.bold = True

def add_single_column_body(doc, body_rows):
    flat_rows = []
    for label, value in body_rows:
        flat_rows.append(label)
        flat_rows.append(value)
    table = doc.add_table(rows=len(flat_rows), cols=1)
    table.style = "Table Grid"
    for i, text in enumerate(flat_rows):
        table.cell(i, 0).text = text


def build_strategic_contribution(locale_fields, picks):
    obj = locale_fields["strategic_contribution"]["objectives"]
    lines = []
    for key, idx, explanation in picks:
        label = obj[key]["label"]
        item = obj[key]["items"][idx]
        line = f"[✓] {label}: {item}"
        if explanation:
            line += f" — {explanation}"
        lines.append(line)
    return "\n".join(lines)


def build_document(
    registry,
    locale,
    project_name,
    header_values,
    body_values,
    title_prefix="Project IDEE:",
    version="v12",
    layout="two_column",
    deleted_fields=None,
):
    deleted_fields = set(deleted_fields or [])
    header_fields = get_fields_for_version(registry, "header", version)
    body_fields = [
        f for f in get_fields_for_version(registry, "body", version)
        if f["id"] not in deleted_fields
    ]
    doc = Document()
    set_core_properties(doc)
    if layout == "single_column":
        add_heading_title(doc, project_name, title_prefix)
        hdr = {f["id"]: header_values.get(f["id"], "") for f in header_fields}
        add_header_paragraph(doc, hdr, locale)
        p = doc.add_paragraph()
        run = p.add_run("Project Definitie")
        run.bold = True
        body_rows = [
            (locale[f["id"]]["label"], body_values.get(f["id"], locale[f["id"]].get("guidance", "")))
            for f in body_fields
        ]
        add_single_column_body(doc, body_rows)
    else:
        add_title(doc, project_name, title_prefix)
        header_rows = [
            (locale[f["id"]]["label"], header_values.get(f["id"], ""))
            for f in header_fields
        ]
        add_table(doc, header_rows)
        doc.add_paragraph()
        body_rows = [
            (locale[f["id"]]["label"], body_values.get(f["id"], locale[f["id"]].get("guidance", "")))
            for f in body_fields
        ]
        add_table(doc, body_rows)

    return doc


def normalize_zip_timestamps(path):
    buf = io.BytesIO()
    with zipfile.ZipFile(path, "r") as src:
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as dst:
            for info in src.infolist():
                info.date_time = FIXED_ZIP_TIME
                info.create_system = 3  # Unix — fixed regardless of host OS
                info.external_attr = 0o644 << 16
                dst.writestr(info, src.read(info.filename))
    path.write_bytes(buf.getvalue())


def save_deterministic(doc, path):
    doc.save(path)
    normalize_zip_timestamps(path)


def build_sample_document(registry, locale, sample, title_prefix="Project IDEE:"):
    version = sample.get("version", "v12")
    layout = sample.get("layout", "two_column")
    deleted_fields = sample.get("deleted_fields", [])
    picks = [
        (p["objective"], p["index"], p.get("explanation", ""))
        for p in sample.get("strategic_picks", [])
    ]
    strategic_text = build_strategic_contribution(locale, picks) if picks else ""
    body = dict(sample.get("body", {}))
    if strategic_text:
        body["strategic_contribution"] = strategic_text
    return build_document(
        registry, locale,
        sample.get("project_name", ""),
        sample.get("header", {}),
        body,
        title_prefix,
        version=version,
        layout=layout,
        deleted_fields=deleted_fields,
    )


def main():
    registry = load_yaml(FIELDS_PATH)["fields"]
    nl_locale = load_yaml(_LOCALE_DIR / "nl.yaml")["fields"]

    blank = build_document(registry, nl_locale, "", {}, {})
    save_deterministic(blank, OUT_DIR / "idea-v12-blank.docx")

    generated = ["idea-v12-blank.docx"]
    for sample_path in sorted(SAMPLES_DIR.glob("*.yaml")):
        sample = load_yaml(sample_path)
        locale_code = sample.get("locale", "nl")
        locale = load_yaml(_LOCALE_DIR / f"{locale_code}.yaml")["fields"]
        title_prefix = _TITLE_PREFIXES.get(locale_code, "Project IDEE:")
        doc = build_sample_document(registry, locale, sample, title_prefix)
        version = sample.get("version", "v12")
        out_stem = sample.get("name", sample_path.stem)
        out_name = f"idea-{version}-{out_stem}.docx"
        save_deterministic(doc, OUT_DIR / out_name)
        generated.append(out_name)

    print(f"Generated {', '.join(generated)}")


if __name__ == "__main__":
    main()
