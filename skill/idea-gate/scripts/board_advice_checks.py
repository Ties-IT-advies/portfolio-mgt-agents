"""Reusable checks for board advice documents."""


def count_words(text: str) -> int:
    """Count whitespace-separated words."""
    return len(text.split())


def missing_sections(text: str, required_headings: list) -> list:
    """Return headings from required_headings that are absent from text."""
    return [h for h in required_headings if h not in text]
