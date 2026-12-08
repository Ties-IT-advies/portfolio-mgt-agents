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
_calibrate_compare = _load_module("calibrate_compare", "calibrate_compare.py")
_calibrate_report = _load_module("calibrate_report", "calibrate_report.py")

_compare = _calibrate_compare._compare
_error_category = _calibrate_report._error_category
_report = _calibrate_report._report


def _body_field_ids(version: str) -> list[str]:
    return _validate_mod._load_body_fields(version)


def _detect_version(extractor, docx_path: Path) -> str:
    answers = extractor(docx_path)
    v12_only = _detect_version_mod._load_v12_only_ids(_FIELDS_PATH)
    return _detect_version_mod.detect_version(answers, v12_only)


def _load_cases(calibration_dir: Path) -> list[Path]:
    if not calibration_dir.exists():
        return []
    return sorted(
        p for p in calibration_dir.iterdir()
        if p.is_dir() and (p / "idea.docx").exists() and (p / "verdict.yaml").exists()
    )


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
        proposals_src = case_dir / "idea.proposals.json"
        if proposals_src.exists():
            (case_out / "idea.proposals.json").write_bytes(proposals_src.read_bytes())
        if r.get("error"):
            return {"case": case_name, "error": r["error"]}
        cmp = _compare(r["assessment"], verdict, field_ids)
        return {"case": case_name, "version": version, "error": None, **cmp}
    except Exception as exc:
        return {"case": case_name, "error": str(exc)}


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
    runs_dir = _local_config.calibration_runs_dir()

    if "--acceptance" in sys.argv[1:]:
        _acceptance = _load_module("calibrate_acceptance", "calibrate_acceptance.py")
        _acceptance_report = _load_module("calibrate_acceptance_report", "calibrate_acceptance_report.py")
        try:
            results = _acceptance.run_acceptance(calibration_dir, runs_dir)
        except Exception as exc:
            print(str(exc), file=sys.stderr)
            return 1
        return _acceptance_report.report_acceptance(results)

    out_dir = runs_dir / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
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
