"""Comparison logic for a single calibration case."""

_EVIDENCE_CRITERIA_ALWAYS = frozenset({"strategic_contribution", "complexity", "risk"})
_INVESTMENT_CRITERION = "investment"


def _criteria_missing_evidence(assessment: dict) -> list[str]:
    """Return criterion ids whose finding is empty or whitespace.

    investment is only checked when the system classification is portfolio_project.
    """
    criteria_map = {
        c["criterion"]: c.get("finding", "")
        for c in assessment.get("classification", {}).get("criteria", [])
    }
    sys_level = assessment.get("classification", {}).get("level", "")

    missing = []
    for criterion in sorted(_EVIDENCE_CRITERIA_ALWAYS):
        if not criteria_map.get(criterion, "").strip():
            missing.append(criterion)

    if sys_level == "portfolio_project":
        if not criteria_map.get(_INVESTMENT_CRITERION, "").strip():
            missing.append(_INVESTMENT_CRITERION)

    return missing


def _compare(assessment: dict, verdict: dict, field_ids: list[str]) -> dict:
    """Return per-field and classification comparison metrics for one case."""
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
        "criteria_missing_evidence": _criteria_missing_evidence(assessment),
    }
