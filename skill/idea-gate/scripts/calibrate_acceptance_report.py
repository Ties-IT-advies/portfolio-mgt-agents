"""Report rendering for ./calibrate --acceptance."""

_THRESHOLD = 0.70


def report_acceptance(case_results: list[dict]) -> int:
    """Print the acceptance report; return exit code (0=pass, 1=fail)."""
    if not case_results:
        print("No calibration cases found.")
        return 1

    total_accepted = total_rejected = total_edited = 0
    has_ok = False

    for r in case_results:
        status = r.get("status", "ok")
        if status == "pending":
            print(f"{r['case']}: pending (no reviewed-final.docx)")
        elif status == "no_proposals":
            print(f"{r['case']}: pending (no proposals.json in calibration-runs)")
        elif status == "no_matching_run":
            print(
                f"{r['case']}: pending"
                " (no matching run — all runs are newer than reviewed-final.docx)"
            )
        else:
            accepted = r["accepted"]
            rejected = r["rejected"]
            edited = r["edited"]
            total = accepted + rejected + edited
            pct = r["acceptance_rate"] * 100
            print(
                f"{r['case']}: accepted={accepted}/{total} ({pct:.0f}%)"
                f"  rejected={rejected}  edited={edited}"
            )
            total_accepted += accepted
            total_rejected += rejected
            total_edited += edited
            has_ok = True

    if not has_ok:
        print("No cases with reviewed-final.docx found — nothing to check.")
        return 0

    grand_total = total_accepted + total_rejected + total_edited
    overall_pct = total_accepted / grand_total * 100 if grand_total > 0 else 0.0
    print(
        f"\nTotal:  accepted={total_accepted}/{grand_total} ({overall_pct:.0f}%)"
        f"  rejected={total_rejected}  edited={total_edited}"
    )

    if grand_total > 0 and total_accepted / grand_total < _THRESHOLD:
        print(f"FAIL: acceptance {overall_pct:.0f}% < {_THRESHOLD * 100:.0f}% threshold")
        return 1

    return 0
