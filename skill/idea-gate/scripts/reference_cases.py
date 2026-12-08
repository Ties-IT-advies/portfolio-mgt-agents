"""Print reference calibration cases for the skill's in-context learning."""
from __future__ import annotations

import argparse
import importlib.util
import os
import sys
from pathlib import Path

import yaml

_SCRIPTS = Path(__file__).parent
_FIELDS_PATH = _SCRIPTS.parent / "fields.yaml"
DEFAULT_MAX = 5


def _load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_detect_version_mod = _load_module("detect_version", "detect_version.py")


def _body_field_ids(version: str) -> list[str]:
    with _FIELDS_PATH.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return [
        e["id"] for e in data["fields"]
        if e.get("section") == "body" and version in e.get("versions", [])
    ]


def _case_dirs(calibration_dir: Path, exclude_doc: Path | None, exclude_case: str | None = None) -> list[Path]:
    if not calibration_dir.exists():
        return []
    cases = [
        p for p in calibration_dir.iterdir()
        if p.is_dir() and (p / "idea.docx").exists() and (p / "verdict.yaml").exists()
    ]
    if exclude_case is not None:
        cases = [c for c in cases if c.name != exclude_case]
    if exclude_doc is not None:
        exclude_resolved = exclude_doc.resolve()
        def _matches(c: Path) -> bool:
            if (c / "idea.docx").resolve() == exclude_resolved:
                return True
            return exclude_doc.name == "idea.docx" and c.name == exclude_doc.parent.name
        cases = [c for c in cases if not _matches(c)]
    return sorted(cases, key=lambda p: p.stat().st_mtime, reverse=True)


def _format_case(case_dir: Path, answers: dict, version: str, verdict: dict) -> str:
    lines = [f"== Reference case: {case_dir.name} ({version}) ==", ""]
    lines.append("Field answers:")
    for fid, text in answers.get("fields", {}).items():
        snippet = (text or "").strip()
        lines.append(f"  {fid}: {snippet}")
    lines.append("")
    lines.append("Portfolio Manager's ratings:")
    for fid, rating in verdict["fields"].items():
        lines.append(f"  {fid}: {rating}")
    lines.append(f"  classification: {verdict['classification']}")
    if verdict.get("notes"):
        lines.append(f"  notes: {verdict['notes']}")
    return "\n".join(lines)


def list_reference_cases(
    calibration_dir: Path,
    exclude_doc: Path | None = None,
    max_cases: int = DEFAULT_MAX,
    extractor=None,
) -> str | None:
    """Return formatted reference case text, or None when no cases are available."""
    exclude_case = os.environ.get("PMA_EXCLUDE_CASE")
    cases = _case_dirs(calibration_dir, exclude_doc, exclude_case)[:max_cases]
    if not cases:
        return None

    if extractor is None:
        extractor = _load_module("extract_idea", "extract_idea.py").extract

    _verdict_loader = _load_module("verdict_loader", "verdict_loader.py")
    v12_only = _detect_version_mod._load_v12_only_ids(_FIELDS_PATH)

    blocks = []
    for case_dir in cases:
        try:
            answers = extractor(case_dir / "idea.docx")
            version = _detect_version_mod.detect_version(answers, v12_only)
            field_ids = _body_field_ids(version)
            verdict = _verdict_loader.load_verdict(case_dir / "verdict.yaml", field_ids)
            blocks.append(_format_case(case_dir, answers, version, verdict))
        except Exception as exc:
            blocks.append(f"[Skipped {case_dir.name}: {exc}]")

    return "\n\n".join(blocks)


def main() -> int:
    if str(_SCRIPTS) not in sys.path:
        sys.path.insert(0, str(_SCRIPTS))
    from cli_utils import configure_utf8_streams
    configure_utf8_streams()

    parser = argparse.ArgumentParser(description="Print reference calibration cases.")
    parser.add_argument(
        "--exclude-doc", metavar="PATH",
        help="Skip the calibration case that contains this document.",
    )
    parser.add_argument(
        "--max", type=int, default=DEFAULT_MAX, metavar="N",
        help=f"Maximum number of cases to print (default: {DEFAULT_MAX}).",
    )
    args = parser.parse_args()

    _local_config = _load_module("local_config", "local_config.py")
    calibration_dir = _local_config.calibration_dir()
    exclude_doc = Path(args.exclude_doc).resolve() if args.exclude_doc else None

    result = list_reference_cases(calibration_dir, exclude_doc, args.max)
    if result is None:
        print("No reference cases available.")
        return 0
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
