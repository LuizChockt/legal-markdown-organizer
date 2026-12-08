"""Deterministic classification using metadata, then filename keywords."""

import re
import unicodedata
from pathlib import Path

from .frontmatter import read_frontmatter
from .rules import CATEGORY_PRIORITY, KEYWORDS, TYPE_ALIASES


def normalize_text(text: str) -> str:
    """Normalize a comparison string without changing any original filename."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    unaccented = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(unaccented.replace("_", " ").replace("-", " ").split())


def _build_type_lookup() -> dict[str, str]:
    lookup = {}
    for category in CATEGORY_PRIORITY:
        for alias in (category, *KEYWORDS[category], *TYPE_ALIASES.get(category, ())):
            # If two rules normalize to the same alias, the first category wins.
            lookup.setdefault(normalize_text(alias), category)
    return lookup


_TYPE_LOOKUP = _build_type_lookup()
_FILENAME_RULES = tuple(
    (f" {normalize_text(keyword)} ", category)
    for category in CATEGORY_PRIORITY
    for keyword in KEYWORDS[category]
)


def classify_type(document_type: str) -> str | None:
    """Resolve a category, exact keyword phrase or explicit metadata alias."""
    return _TYPE_LOOKUP.get(normalize_text(document_type))


def classify_filename(filename: str) -> str:
    """Match complete words and phrases in priority order, excluding the suffix."""
    words = re.findall(r"[a-z0-9]+", normalize_text(Path(filename).stem))
    searchable = f" {' '.join(words)} "
    for phrase, category in _FILENAME_RULES:
        if phrase in searchable:
            return category
    return "Outros"


def classify_file(file_path: Path) -> str:
    """Prefer a recognized Markdown type; otherwise fall back to the filename.

    Optional .txt documents are classified only by their filenames.
    The document body is never used for classification.
    """
    if file_path.suffix.lower() == ".md":
        metadata = read_frontmatter(file_path)
        category = classify_type(metadata.get("type", ""))
        if category is not None:
            return category
    return classify_filename(file_path.name)
