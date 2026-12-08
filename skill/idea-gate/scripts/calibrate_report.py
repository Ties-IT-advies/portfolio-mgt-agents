"""Report rendering for ./calibrate runs."""

_AGREEMENT_THRESHOLD = 0.80


def _error_category(error_str: str) -> str:
    if "file(s) not written" in error_str:
        return "files not written"
    if "timed out" in error_str:
        return "run timed out"
    return "run failed"


def _report(case_results: list[dict]) -> int:
    """Print the calibration report; return exit code (0=pass, 1=fail)."""
    if not case_results:
        print("No calibration cases found.")
        return 1

    total_fields = total_matches = total_insuff_to_suff = 0
    cls_matches = cls_total = total_missing_evidence = 0

    for r in case_results:
        if r.get("error"):
            print(f"{r['case']}: ERROR — {_error_category(r['error'])}")
            continue

        pct = r["field_agreement"] * 100
        i2s = r["insufficient_to_sufficient"]
        cls_flag = "✓" if r.get("classification_match") else "✗"
        missing_ev = r.get("criteria_missing_evidence", [])
        ev_flag = "✓" if not missing_ev else f"✗ missing: {', '.join(missing_ev)}"
        print(
            f"\n{r['case']} (v{r.get('version', '?')}):  "
            f"field agreement {pct:.0f}%  |  "
            f"insufficient→sufficient {i2s}  |  "
            f"classification {cls_flag} ({r['verdict_classification']} vs {r['system_classification']})  |  "
            f"evidence {ev_flag}"
        )
        for f in r["field_results"]:
            if not f["match"]:
                print(f"  {f['id']:25s}  verdict={f['verdict']:22s}  system={f['system']}")

        total_fields += len(r["field_results"])
        total_matches += sum(1 for f in r["field_results"] if f["match"])
        total_insuff_to_suff += i2s
        cls_total += 1
        if r.get("classification_match"):
            cls_matches += 1
        total_missing_evidence += len(missing_ev)

    if total_fields == 0:
        print("\nAll cases errored; cannot compute agreement.")
        return 1

    overall_field_pct = total_matches / total_fields * 100
    cls_pct = cls_matches / cls_total * 100 if cls_total > 0 else 0.0
    print(
        f"\nTotal:  field agreement {overall_field_pct:.0f}%"
        f" ({total_matches}/{total_fields})"
        f"  |  insufficient→sufficient {total_insuff_to_suff}"
        f"  |  classification {cls_pct:.0f}% ({cls_matches}/{cls_total})"
        f"  |  criteria missing evidence {total_missing_evidence}"
    )

    exit_code = 0
    if overall_field_pct < _AGREEMENT_THRESHOLD * 100:
        print(f"FAIL: field agreement {overall_field_pct:.0f}% < {_AGREEMENT_THRESHOLD * 100:.0f}% threshold")
        exit_code = 1
    if total_insuff_to_suff > 0:
        print(f"FAIL: {total_insuff_to_suff} field(s) rated insufficient by PM but sufficient by system")
        exit_code = 1
    if cls_pct < _AGREEMENT_THRESHOLD * 100:
        print(f"FAIL: classification agreement {cls_pct:.0f}% < {_AGREEMENT_THRESHOLD * 100:.0f}% threshold")
        exit_code = 1
    if total_missing_evidence > 0:
        print(f"FAIL: {total_missing_evidence} criterion(a) missing evidence across all cases")
        exit_code = 1

    return exit_code
