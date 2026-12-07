"""Check that proposal replacements introduce no facts absent from the source document.

CLI: python check_no_new_facts.py <dir>/<stem> [--json]
     Exits non-zero when any proposal is flagged.
Source text: all field answers (including header) from <stem>.answers.json.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fact_extraction import check_facts  # noqa: E402


def _source_text(answers: dict) -> str:
    parts = [answers.get("project_name", "")]
    parts.extend(v for v in answers.get("fields", {}).values() if v)
    return "\n".join(filter(None, parts))


def _run(proposals: dict, answers: dict) -> list[dict]:
    lang = proposals.get("language", "en")
    source = _source_text(answers)
    results = []
    for p in proposals.get("proposals", []):
        flags = check_facts(p.get("replacement", ""), source, lang)
        results.append({
            "id": p.get("id", "?"),
            "field": p.get("field", "?"),
            "status": "flagged" if flags else "pass",
            "flagged": flags,
        })
    return results


def _print_text(results: list[dict]) -> None:
    for r in results:
        if r["flagged"]:
            print(f"{r['id']} ({r['field']}): FLAGGED")
            for item in r["flagged"]:
                print(f"  - {item}")
        else:
            print(f"{r['id']} ({r['field']}): pass")


def main() -> int:
    from cli_utils import configure_utf8_streams
    configure_utf8_streams()

    parser = argparse.ArgumentParser(
        description="Check that no proposal replacement introduces new facts."
    )
    parser.add_argument("stem", help="<dir>/<stem> path prefix")
    parser.add_argument(
        "--json", action="store_true", dest="json_out",
        help="Machine-readable JSON output",
    )
    args = parser.parse_args()

    stem = Path(args.stem)
    proposals_path = stem.parent / (stem.name + ".proposals.json")
    answers_path = stem.parent / (stem.name + ".answers.json")

    with proposals_path.open(encoding="utf-8") as f:
        proposals = json.load(f)
    with answers_path.open(encoding="utf-8") as f:
        answers = json.load(f)

    results = _run(proposals, answers)
    has_flags = any(r["flagged"] for r in results)

    if args.json_out:
        print(json.dumps({"results": results, "ok": not has_flags}, ensure_ascii=False, indent=2))
    else:
        _print_text(results)

    return 1 if has_flags else 0


if __name__ == "__main__":
    sys.exit(main())
