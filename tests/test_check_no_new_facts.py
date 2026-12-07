"""Adversarial tests for the no-new-facts fact checker (no model calls).

Covers all five fact types (amount, percentage, number, date, name) in
both en and nl; verifies that facts copied from the source pass and that
sentence-initial capitals are not flagged as new names.
"""
import importlib.util
from pathlib import Path

_SCRIPTS = Path(__file__).parent.parent / "skill" / "idea-gate" / "scripts"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


check_facts = _load("fact_extraction").check_facts

SOURCE_EN = (
    "The project will cost €45,000. It aims to achieve 80% coverage. "
    "Start date: 2024-01-15. The project manager is Alice Johnson. "
    "Expected completion: Q3 2024. Budget: €57,000."
)
SOURCE_NL = (
    "Het project kost €45.000. Het streeft naar 80% dekking. "
    "Startdatum: 15-01-2024. De projectmanager is Jan de Vries. "
    "Verwachte oplevering: Q3 2024. Budget: €57.000."
)


# --- Amounts ---

def test_invented_amount_en_flagged():
    flags = check_facts("The project will cost €99,999.", SOURCE_EN, "en")
    assert any("amount" in f for f in flags), flags


def test_invented_amount_nl_flagged():
    flags = check_facts("Het project kost €99.999.", SOURCE_NL, "nl")
    assert any("amount" in f for f in flags), flags


def test_source_amount_en_passes():
    assert check_facts("The project will cost €45,000.", SOURCE_EN, "en") == []


def test_source_amount_nl_passes():
    assert check_facts("Het project kost €45.000.", SOURCE_NL, "nl") == []


# --- Percentages ---

def test_invented_percentage_en_flagged():
    flags = check_facts("The system achieves 95% coverage.", SOURCE_EN, "en")
    assert any("percentage" in f for f in flags), flags


def test_invented_percentage_nl_flagged():
    flags = check_facts("Het systeem bereikt 95% dekking.", SOURCE_NL, "nl")
    assert any("percentage" in f for f in flags), flags


def test_source_percentage_en_passes():
    assert check_facts("Coverage reaches 80% of cases.", SOURCE_EN, "en") == []


def test_source_percentage_nl_passes():
    assert check_facts("Dekking bereikt 80% van de gevallen.", SOURCE_NL, "nl") == []


# --- Plain numbers ---

def test_invented_number_en_flagged():
    flags = check_facts("This involves 500 employees.", SOURCE_EN, "en")
    assert any("number" in f for f in flags), flags


def test_invented_number_nl_flagged():
    flags = check_facts("Dit betreft 500 medewerkers.", SOURCE_NL, "nl")
    assert any("number" in f for f in flags), flags


# --- Dates ---

def test_invented_date_en_flagged():
    flags = check_facts("The project starts on 2025-03-01.", SOURCE_EN, "en")
    assert any("date" in f for f in flags), flags


def test_invented_date_nl_flagged():
    flags = check_facts("Het project start op 01-03-2025.", SOURCE_NL, "nl")
    assert any("date" in f for f in flags), flags


def test_source_date_en_passes():
    flags = check_facts("The project starts on 2024-01-15.", SOURCE_EN, "en")
    assert not any("date" in f for f in flags)


def test_source_date_nl_passes():
    flags = check_facts("Het project start op 15-01-2024.", SOURCE_NL, "nl")
    assert not any("date" in f for f in flags)


# --- Names ---

def test_invented_name_en_flagged():
    flags = check_facts("The project is led by Robert Thompson.", SOURCE_EN, "en")
    assert any("name" in f for f in flags), flags


def test_invented_name_nl_flagged():
    flags = check_facts("Het project wordt geleid door Piet Bakker.", SOURCE_NL, "nl")
    assert any("name" in f for f in flags), flags


def test_source_name_en_passes():
    flags = check_facts("Project manager Alice Johnson confirmed the plan.", SOURCE_EN, "en")
    assert not any("name" in f for f in flags)


def test_source_name_nl_passes():
    flags = check_facts("Projectmanager Jan de Vries bevestigde het plan.", SOURCE_NL, "nl")
    assert not any("name" in f for f in flags)


# --- Sentence-initial capitals ---

def test_sentence_initial_en_passes():
    assert check_facts("The project will start soon. Budget is confirmed.", SOURCE_EN, "en") == []


def test_sentence_initial_nl_passes():
    assert check_facts("Het project start binnenkort. Budget is bevestigd.", SOURCE_NL, "nl") == []


# --- Unicode names ---

def test_invented_name_unicode_en_flagged():
    flags = check_facts("The report was written by Müller.", SOURCE_EN, "en")
    assert any("name" in f for f in flags), flags


def test_invented_name_unicode_nl_flagged():
    flags = check_facts("Het rapport is geschreven door Özdemir.", SOURCE_NL, "nl")
    assert any("name" in f for f in flags), flags


def test_source_name_unicode_en_passes():
    source = SOURCE_EN + " Reviewed by Müller."
    flags = check_facts("The review is by Müller.", source, "en")
    assert not any("name" in f for f in flags)


def test_source_name_unicode_nl_passes():
    source = SOURCE_NL + " Beoordeeld door Müller."
    flags = check_facts("De beoordeling is van Müller.", source, "nl")
    assert not any("name" in f for f in flags)
