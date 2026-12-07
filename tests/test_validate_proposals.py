"""Tests for the proposals validator: fixture correctness and top-level schema."""
import importlib.util
import json
from pathlib import Path

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"
_FIXTURES = Path(__file__).parent / "fixtures"


def _load_module(name):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


validate = _load_module("validate_proposals").validate
extract = _load_module("extract_idea").extract

_FIELD = "background"
_FIELD2 = "objective"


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


def test_weak_fixture_is_valid():
    with (_FIXTURES / "idea-v12-weak.proposals.json").open(encoding="utf-8") as f:
        proposals = json.load(f)
    answers = extract(_FIXTURES / "idea-v12-weak.docx")
    assert validate(proposals, answers) == []


def test_sample_fixture_is_valid():
    with (_FIXTURES / "idea-v12-sample.proposals.json").open(encoding="utf-8") as f:
        proposals = json.load(f)
    answers = extract(_FIXTURES / "idea-v12-sample.docx")
    assert validate(proposals, answers) == []


def test_valid_passes():
    assert validate(_proposals(), _answers()) == []


def test_missing_source():
    p = _proposals()
    del p["source"]
    assert any("source" in v for v in validate(p, _answers()))


def test_missing_language():
    p = _proposals()
    del p["language"]
    assert any("language" in v for v in validate(p, _answers()))


def test_missing_proposals_key():
    p = _proposals()
    del p["proposals"]
    assert any("proposals" in v for v in validate(p, _answers()))


def test_missing_questions_key():
    p = _proposals()
    del p["questions"]
    assert any("questions" in v for v in validate(p, _answers()))


def test_invalid_language():
    assert any("fr" in v for v in validate(_proposals(language="fr"), _answers()))


def test_valid_nl():
    assert validate(_proposals(language="nl"), _answers()) == []


def test_question_valid_passes():
    questions = [{"field": _FIELD, "question": "What is the business context?"}]
    assert validate(_proposals(question_overrides=questions), _answers()) == []


def test_question_unknown_field():
    questions = [{"field": "ghost_field", "question": "Something?"}]
    assert any("ghost_field" in v for v in validate(_proposals(question_overrides=questions), _answers()))


def test_question_empty_string():
    questions = [{"field": _FIELD, "question": ""}]
    assert any("'question'" in v for v in validate(_proposals(question_overrides=questions), _answers()))


def test_question_missing_field_key():
    questions = [{"question": "What is the context?"}]
    assert any("'field'" in v for v in validate(_proposals(question_overrides=questions), _answers()))
