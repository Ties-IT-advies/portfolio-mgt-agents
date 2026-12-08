"""Run calibration: compare skill output against Portfolio Manager verdicts.

CLI: ./calibrate
Library: from calibrate import run_calibration
"""
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_SCRIPTS = Path(__file__).parent
_FIELDS_PATH = _SCRIPTS.parent / "fields.yaml"
_AGREEMENT_THRESHOLD = 0.80

if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))


def _load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_local_config = _load_module("local_config", "local_config.py")
_verdict_loader = _load_module("verdict_loader", "verdict_loader.py")
_detect_version_mod = _load_module("detect_version", "detect_version.py")
_validate_mod = _load_module("validate_assessment", "validate_assessment.py")
_run_eval_mod = _load_module("run_eval", "run_eval.py")
_extract_idea = _load_module("extract_idea", "extract_idea.py")


def _body_field_ids(version: str) -> list[str]:
    return _validate_mod._load_body_fields(version)


def _detect_version(extractor, docx_path: Path) -> str:
    answers = extractor(docx_path)
    v12_only = _detect_version_mod._load_v12_only_ids(_FIELDS_PATH)
    return _detect_version_mod.detect_version(answers, v12_only)


def _compare(assessment: dict, verdict: dict, field_ids: list[str]) -> dict:
    """Return per-field comparison metrics for one case."""
    system = {f["id"]: f["rating"] for f in assessment.get("fields", [])}
    field_results = []
    for fid in field_ids:
        v_rating = verdict["fields"].get(fid, "")
        s_rating = system.get(fid, "")
        field_results.append({
            "id": fid,
            "verdict": v_rating,
            "system": s_rating,
            "match": v_rating == s_rating,
        })
    matches = sum(1 for f in field_results if f["match"])
    insuff_to_suff = sum(
        1 for f in field_results
        if f["verdict"] == "insufficient" and f["system"] == "sufficient"
    )
    sys_cls = assessment.get("classification", {}).get("level", "")
    return {
        "field_results": field_results,
        "field_agreement": matches / len(field_results) if field_results else 0.0,
        "insufficient_to_sufficient": insuff_to_suff,
        "verdict_classification": verdict["classification"],
        "system_classification": sys_cls,
        "classification_match": verdict["classification"] == sys_cls,
    }


def _error_category(error_str: str) -> str:
    if "file(s) not written" in error_str:
        return "files not written"
    if "timed out" in error_str:
        return "run timed out"
    return "run failed"


def _run_case(
    case_dir: Path, version: str, field_ids: list[str], verdict: dict,
    out_dir: Path, runner,
) -> dict:
    case_name = case_dir.name
    case_out = out_dir / case_name
    case_out.mkdir(parents=True, exist_ok=True)
    try:
        effective_runner = runner if runner is not None else _run_eval_mod.make_calibrate_runner(case_dir)
        results = _run_eval_mod.run_eval(
            [case_dir / "idea.docx"], 1, runner=effective_runner, out_dir=case_out
        )
        r = results[0]
        if r.get("error"):
            return {"case": case_name, "error": r["error"]}
        cmp = _compare(r["assessment"], verdict, field_ids)
        return {"case": case_name, "version": version, "error": None, **cmp}
    except Exception as exc:
        return {"case": case_name, "error": str(exc)}


def _load_cases(calibration_dir: Path) -> list[Path]:
    if not calibration_dir.exists():
        return []
    return sorted(
        p for p in calibration_dir.iterdir()
        if p.is_dir() and (p / "idea.docx").exists() and (p / "verdict.yaml").exists()
    )


def _report(case_results: list[dict]) -> int:
    """Print the calibration report; return exit code (0=pass, 1=fail)."""
    if not case_results:
        print("No calibration cases found.")
        return 1

    total_fields = total_matches = total_insuff_to_suff = 0

    for r in case_results:
        if r.get("error"):
            print(f"{r['case']}: ERROR — {_error_category(r['error'])}")
            continue

        pct = r["field_agreement"] * 100
        i2s = r["insufficient_to_sufficient"]
        cls_flag = "✓" if r.get("classification_match") else "✗"
        print(
            f"\n{r['case']} (v{r.get('version', '?')}):  "
            f"field agreement {pct:.0f}%  |  "
            f"insufficient→sufficient {i2s}  |  "
            f"classification {cls_flag} ({r['verdict_classification']} vs {r['system_classification']})"
        )
        for f in r["field_results"]:
            if not f["match"]:
                print(f"  {f['id']:25s}  verdict={f['verdict']:22s}  system={f['system']}")

        total_fields += len(r["field_results"])
        total_matches += sum(1 for f in r["field_results"] if f["match"])
        total_insuff_to_suff += i2s

    if total_fields == 0:
        print("\nAll cases errored; cannot compute agreement.")
        return 1

    overall_pct = total_matches / total_fields * 100
    print(
        f"\nTotal:  field agreement {overall_pct:.0f}%"
        f" ({total_matches}/{total_fields})"
        f"  |  insufficient→sufficient {total_insuff_to_suff}"
    )

    exit_code = 0
    if overall_pct < _AGREEMENT_THRESHOLD * 100:
        print(f"FAIL: agreement {overall_pct:.0f}% < {_AGREEMENT_THRESHOLD * 100:.0f}% threshold")
        exit_code = 1
    if total_insuff_to_suff > 0:
        print(f"FAIL: {total_insuff_to_suff} field(s) rated insufficient by PM but sufficient by system")
        exit_code = 1

    return exit_code


def run_calibration(
    calibration_dir: Path,
    out_dir: Path,
    runner=None,
    extractor=None,
) -> list[dict]:
    """Run calibration on all cases; return case result dicts.

    Raises ValueError (before any model run) if any verdict.yaml fails validation.
    """
    if extractor is None:
        extractor = _extract_idea.extract
    cases = _load_cases(calibration_dir)

    verdict_errors = []
    case_data = []
    for case_dir in cases:
        try:
            version = _detect_version(extractor, case_dir / "idea.docx")
            field_ids = _body_field_ids(version)
            verdict = _verdict_loader.load_verdict(case_dir / "verdict.yaml", field_ids)
            case_data.append((case_dir, version, field_ids, verdict))
        except Exception as exc:
            verdict_errors.append(f"{case_dir.name}: {exc}")

    if verdict_errors:
        raise ValueError("\n".join(verdict_errors))

    return [_run_case(c, v, f, verdict, out_dir, runner) for c, v, f, verdict in case_data]


def main() -> int:
    from cli_utils import configure_utf8_streams
    configure_utf8_streams()

    calibration_dir = _local_config.calibration_dir()
    out_dir = (
        _local_config.calibration_runs_dir()
        / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        case_results = run_calibration(calibration_dir, out_dir)
    except ValueError as exc:
        for line in str(exc).splitlines():
            print(line, file=sys.stderr)
        return 1
    (out_dir / "calibration-report.json").write_text(
        json.dumps(case_results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return _report(case_results)


if __name__ == "__main__":
    sys.exit(main())
