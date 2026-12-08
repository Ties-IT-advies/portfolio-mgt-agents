"""Report eval results to stdout: V1, V4, V5, V6, V7, V8, V9 summaries and per-run lines."""
import importlib.util
from pathlib import Path

_SCRIPTS = Path(__file__).parent


def _load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_eval_expectations = _load_module("eval_expectations", "eval_expectations.py")
_eval_v4 = _load_module("eval_v4", "eval_v4.py")
_eval_v5_v6 = _load_module("eval_v5_v6", "eval_v5_v6.py")
_eval_v9 = _load_module("eval_v9", "eval_v9.py")
_eval_runner = _load_module("eval_runner", "eval_runner.py")


def report(results: list[dict]) -> int:
    """Print per-run result lines and V1/V5/V6/V7/V8/V9/V4 summaries; return exit code."""
    passed = 0
    for r in results:
        if r.get("error"):
            line = f"ERROR: {r['error']}"
        elif r["passed"]:
            line = "PASS"
            passed += 1
        else:
            n = len(r["violations"])
            line = f"FAIL {n} violation{'s' if n != 1 else ''}"
        print(f"{r['fixture']} (run {r['run']}): {line}")
        if not r.get("error"):
            print(f"  {_eval_runner.format_usage(r.get('usage')) or 'usage unavailable'}")
        if r.get("expectations") is not None:
            print(_eval_expectations.format_run_v7(r["expectations"]))
            v8_line = _eval_expectations.format_run_v8(r["expectations"])
            if v8_line:
                print(v8_line)
        v5_line = _eval_v5_v6.format_run_v5(r.get("v5"))
        if v5_line:
            print(v5_line)
        v6_line = _eval_v5_v6.format_run_v6(r.get("v6"))
        if v6_line:
            print(v6_line)
        v9_line = _eval_v9.format_run_v9(r.get("v9"))
        if v9_line:
            print(v9_line)
    print(f"\nV1: {passed}/{len(results)} runs valid")
    v7_line, v7_ok = _eval_expectations.summarize(results)
    if v7_line:
        print(v7_line)
    v8_line, v8_ok = _eval_expectations.summarize_v8(results)
    if v8_line:
        print(v8_line)
    v5_line, v5_ok = _eval_v5_v6.summarize_v5(results)
    if v5_line:
        print(v5_line)
    v6_line, v6_ok = _eval_v5_v6.summarize_v6(results)
    if v6_line:
        print(v6_line)
    v9_line, v9_ok = _eval_v9.summarize_v9(results)
    if v9_line:
        print(v9_line)
    comparisons = _eval_v4.check_v4(results)
    if comparisons is not None:
        for c in comparisons:
            diff_text = _eval_v4.format_v4(c)
            if diff_text:
                print(f"{c['fixture']} V4 differences:")
                print(diff_text)
        v4_line, v4_ok = _eval_v4.summarize_v4(comparisons)
        print(v4_line)
    else:
        v4_ok = True
    print(
        f"\nUsage: "
        f"{_eval_runner.format_usage(_eval_runner.total_usage([r.get('usage') for r in results])) or 'unavailable'}"
    )
    return 0 if passed == len(results) and v7_ok and v8_ok and v5_ok and v6_ok and v9_ok and v4_ok else 1
