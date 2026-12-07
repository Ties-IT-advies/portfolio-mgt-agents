"""Tests for the proposals validator: content rules (3–9)."""
import importlib.util
from pathlib import Path

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"

_FIELD = "background"
_FIELD2 = "objective"


def _load_validator():
    spec = importlib.util.spec_from_file_location(
        "validate_proposals", _SCRIPTS / "validate_proposals.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


validate = _load_validator().validate


def _answers(overrides=None):
    base = {
        "fields": {
            _FIELD: "The project addresses a known gap in reporting. It will close the gap by Q3.",
            _FIELD2: "Deliver a working prototype by end of Q2.",
        }
    }
    if overrides:
        base["fields"].update(overrides)
    return base


def _proposals(proposal_overrides=None, question_overrides=None, **top):
    proposal = {
        "id": "bg-1",
        "field": _FIELD,
        "original": "The project addresses a known gap in reporting.",
        "replacement": "The project addresses a known reporting gap.",
        "reason": "Rewrites 'gap in reporting' as the compound noun 'reporting gap' for concision.",
    }
    if proposal_overrides:
        proposal.update(proposal_overrides)
    base = {
        "source": "test-stem",
        "language": "en",
        "proposals": [proposal],
        "questions": question_overrides if question_overrides is not None else [],
    }
    base.update(top)
    return base


# --- Rule 3: proposal structure ---

def test_missing_id():
    p = _proposals()
    del p["proposals"][0]["id"]
    assert any("'id'" in v for v in validate(p, _answers()))


def test_missing_original():
    p = _proposals()
    del p["proposals"][0]["original"]
    assert any("'original'" in v for v in validate(p, _answers()))


def test_empty_reason():
    assert any("'reason'" in v for v in validate(_proposals(proposal_overrides={"reason": ""}), _answers()))


def test_whitespace_reason():
    assert any("'reason'" in v for v in validate(_proposals(proposal_overrides={"reason": "   "}), _answers()))


def test_empty_original():
    assert any("'original'" in v for v in validate(_proposals(proposal_overrides={"original": ""}), _answers()))


def test_empty_replacement():
    assert any("'replacement'" in v for v in validate(_proposals(proposal_overrides={"replacement": ""}), _answers()))


def test_whitespace_replacement():
    assert any("'replacement'" in v for v in validate(_proposals(proposal_overrides={"replacement": "   "}), _answers()))


# --- Rule 4: known field ---

def test_unknown_field():
    assert any("ghost_field" in v for v in validate(_proposals(proposal_overrides={"field": "ghost_field"}), _answers()))


def test_header_field_rejected():
    assert any("prepared_by" in v for v in validate(_proposals(proposal_overrides={"field": "prepared_by"}), _answers()))


# --- Rule 5: verbatim occurrence ---

def test_original_not_in_answer():
    violations = validate(
        _proposals(proposal_overrides={"original": "This text does not appear anywhere."}),
        _answers(),
    )
    assert any("not found verbatim" in v for v in violations)


def test_original_in_wrong_field():
    violations = validate(
        _proposals(proposal_overrides={"field": _FIELD, "original": "Deliver a working prototype by end of Q2."}),
        _answers(),
    )
    assert any("not found verbatim" in v for v in violations)


def test_original_occurs_twice():
    a = _answers(overrides={_FIELD: "gap gap"})
    violations = validate(_proposals(proposal_overrides={"original": "gap"}), a)
    assert any("occurs" in v for v in violations)


# --- Rule 6: non-overlap ---

def test_overlapping_proposals():
    p = _proposals()
    p["proposals"] = [
        {"id": "bg-1", "field": _FIELD,
         "original": "The project addresses a known gap in reporting.",
         "replacement": "Better text.", "reason": "Reason."},
        {"id": "bg-2", "field": _FIELD,
         "original": "a known gap in reporting.",
         "replacement": "a critical gap.", "reason": "More specific."},
    ]
    assert any("overlap" in v for v in validate(p, _answers()))


def test_non_overlapping_proposals_pass():
    p = _proposals()
    p["proposals"] = [
        {"id": "bg-1", "field": _FIELD,
         "original": "The project addresses a known gap in reporting.",
         "replacement": "The project addresses a known reporting gap.",
         "reason": "Rewrites 'gap in reporting' as the compound noun 'reporting gap' for concision."},
        {"id": "bg-2", "field": _FIELD,
         "original": "It will close the gap by Q3.",
         "replacement": "The gap will be closed by Q3.",
         "reason": "Passive construction is more consistent with formal project language."},
    ]
    assert validate(p, _answers()) == []


# --- Rule 7: replacement differs ---

def test_replacement_same_as_original():
    original = "The project addresses a known gap in reporting."
    violations = validate(
        _proposals(proposal_overrides={"original": original, "replacement": original}),
        _answers(),
    )
    assert any("differ" in v or ("replacement" in v and "original" in v) for v in violations)


# --- Rule 9: unique ids ---

def test_duplicate_id():
    p = _proposals()
    p["proposals"] = [
        {"id": "dup", "field": _FIELD,
         "original": "The project addresses a known gap in reporting.",
         "replacement": "Better text.", "reason": "Reason."},
        {"id": "dup", "field": _FIELD2,
         "original": "Deliver a working prototype by end of Q2.",
         "replacement": "Deliver a prototype by Q2.", "reason": "Date explicit."},
    ]
    violations = validate(p, _answers())
    assert any("dup" in v and "duplicat" in v for v in violations)
