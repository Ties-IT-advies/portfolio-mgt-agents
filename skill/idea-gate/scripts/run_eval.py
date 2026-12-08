"""Evaluate the idea-gate skill on fixture .docx files.
CLI: python run_eval.py [--fixture GLOB] [--runs N] [--pairs] [--model NAME]
Library: from run_eval import run_eval
"""
import importlib.util
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).parent.parent.parent.parent
_DEFAULT_FIXTURE_GLOB = "tests/fixtures/*.docx"
_EVAL_OUT_DIR = _REPO_ROOT / ".eval-out"

def _load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).parent / filename
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

_validate = _load_module("validate_assessment", "validate_assessment.py").validate
_eval_helpers = _load_module("eval_helpers", "eval_helpers.py")
_eval_expectations = _load_module("eval_expectations", "eval_expectations.py")
_cli_utils = _load_module("cli_utils", "cli_utils.py")
_eval_runner = _load_module("eval_runner", "eval_runner.py")
_eval_reporter = _load_module("eval_reporter", "eval_reporter.py")
_eval_v9 = _load_module("eval_v9", "eval_v9.py")
_eval_v5_v6 = _load_module("eval_v5_v6", "eval_v5_v6.py")

def _run_claude(fixture_path: Path, model: str, extra_dirs: list[Path] | None = None, env: dict | None = None) -> tuple:
    """Call claude headless on fixture_path; return (assessment, answers, usage, advice_text, proposals, reviewed_docx_path)."""
    stem = fixture_path.stem
    assessment_path = fixture_path.parent / f"{stem}.assessment.json"
    answers_path = fixture_path.parent / f"{stem}.answers.json"
    advice_path = fixture_path.parent / f"{stem}.board-advice.md"
    proposals_path = fixture_path.parent / f"{stem}.proposals.json"
    reviewed_path = fixture_path.parent / f"{stem}.reviewed.docx"
    assessment_path.unlink(missing_ok=True)
    answers_path.unlink(missing_ok=True)
    advice_path.unlink(missing_ok=True)
    proposals_path.unlink(missing_ok=True)
    reviewed_path.unlink(missing_ok=True)
    timeout = _eval_runner.get_run_timeout()
    try:
        result = subprocess.run(
            _eval_runner.build_claude_command(fixture_path, model, extra_dirs),
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            cwd=_REPO_ROOT,
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"claude timed out after {timeout}s")
    if result.returncode != 0:
        raise RuntimeError(
            f"claude exited {result.returncode}: {result.stderr.strip()}"
        )
    if not assessment_path.exists() or not answers_path.exists():
        missing = ", ".join(p.name for p in (assessment_path, answers_path) if not p.exists())
        detail = _eval_helpers.format_missing_file_error(result.stdout)
        raise RuntimeError(f"file(s) not written: {missing} — {detail}")
    with assessment_path.open(encoding="utf-8") as f:
        assessment = json.load(f)
    with answers_path.open(encoding="utf-8") as f:
        answers = json.load(f)
    try:
        usage = _eval_runner.parse_usage(json.loads(result.stdout))
    except (json.JSONDecodeError, ValueError):
        usage = None
    advice_text = advice_path.read_text(encoding="utf-8") if advice_path.exists() else None
    proposals = None
    if proposals_path.exists():
        with proposals_path.open(encoding="utf-8") as f:
            proposals = json.load(f)
    reviewed_docx_path = reviewed_path if reviewed_path.exists() else None
    return assessment, answers, usage, advice_text, proposals, reviewed_docx_path

def default_runner(fixture_path: Path) -> tuple:
    return _run_claude(fixture_path, _eval_runner.DEFAULT_MODEL)

def make_calibrate_runner(case_dir: Path, model: str | None = None):
    """Return a runner that adds --add-dir case_dir so claude can write there."""
    if model is None:
        model = _eval_runner.DEFAULT_MODEL
    env = _eval_runner.make_calibrate_env(case_dir)
    return lambda path: _run_claude(path, model, extra_dirs=[case_dir], env=env)

def _run_one(fixture_path: Path, run_index: int, out_dir: Path, runner) -> dict:
    result = {
        "fixture": fixture_path.name,
        "run": run_index,
        "passed": False,
        "violations": [],
        "expectations": None,
        "v5": None,
        "v6": None,
        "v9": None,
    }
    try:
        assessment, answers, *rest = runner(fixture_path)
        result["usage"] = rest[0] if rest else None
        advice_text = rest[1] if len(rest) > 1 else None
        proposals = rest[2] if len(rest) > 2 else None
        reviewed_docx_path = rest[3] if len(rest) > 3 else None
        violations = _validate(assessment, answers)
        result["passed"] = len(violations) == 0
        result["violations"] = violations
        result["assessment"] = assessment
        exp = _eval_expectations.load_expectations(fixture_path)
        if exp is not None:
            result["expectations"] = _eval_expectations.check_run(assessment, exp)
        tag = f"{fixture_path.stem}_run{run_index}"
        (out_dir / f"{tag}.assessment.json").write_text(
            json.dumps(assessment, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        (out_dir / f"{tag}.answers.json").write_text(
            json.dumps(answers, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        advice_path = out_dir / f"{tag}.board-advice.md"
        if advice_text is not None:
            advice_path.write_text(advice_text, encoding="utf-8")
        if proposals is not None:
            (out_dir / f"{tag}.proposals.json").write_text(
                json.dumps(proposals, indent=2, ensure_ascii=False), encoding="utf-8"
            )
        if reviewed_docx_path is not None:
            shutil.copy(str(reviewed_docx_path), str(out_dir / f"{tag}.reviewed.docx"))
        result["v5"] = _eval_v5_v6.check_run_v5(proposals, answers)
        result["v6"] = _eval_v5_v6.check_run_v6(fixture_path, reviewed_docx_path)
        result["v9"] = _eval_v9.check_run_v9(result, advice_path)
    except Exception as exc:
        result["error"] = str(exc)
    return result

def run_eval(
    fixture_paths: list[Path],
    runs: int,
    runner=None,
    out_dir: Path = None,
) -> list[dict]:
    """Run evaluation on fixture_paths; return list of result records."""
    if runner is None:
        runner = default_runner
    if out_dir is None:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out_dir = _EVAL_OUT_DIR / timestamp
        out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for fixture_path in fixture_paths:
        for run_index in range(1, runs + 1):
            results.append(_run_one(fixture_path, run_index, out_dir, runner))
    return results

def _report(results: list[dict]) -> int:
    return _eval_reporter.report(results)

def main() -> int:
    _cli_utils.configure_utf8_streams()
    args = _cli_utils.build_eval_parser(_DEFAULT_FIXTURE_GLOB, _eval_runner.DEFAULT_MODEL).parse_args()

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = _EVAL_OUT_DIR / timestamp
    out_dir.mkdir(parents=True, exist_ok=True)

    runner = lambda path: _run_claude(path, args.model)
    print(f"Model: {args.model}")

    if args.pairs:
        rp = _eval_helpers.load_run_pairs()
        pairs_path = _REPO_ROOT / "tests" / "fixtures" / "pairs.yaml"
        pairs = rp.load_pairs(pairs_path)
        results = rp.run_pairs(pairs, runner, out_dir)
        (out_dir / "pairs-report.json").write_text(
            json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return rp.report_pairs(results)

    fixture_paths = sorted(_REPO_ROOT.glob(args.fixture))
    if not fixture_paths:
        print(f"No fixtures found for: {args.fixture}", file=sys.stderr)
        return 1
    results = run_eval(
        fixture_paths, args.runs,
        runner=runner,
        out_dir=out_dir,
    )
    (out_dir / "report.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return _report(results)

if __name__ == "__main__":
    sys.exit(main())
