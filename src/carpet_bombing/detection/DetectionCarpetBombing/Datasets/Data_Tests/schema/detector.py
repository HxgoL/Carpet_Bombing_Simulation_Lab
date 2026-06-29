"""Semantic matching of actual CSV headers against supplied aliases."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from ..configuration.column_candidates import SEMANTIC_COLUMN_CANDIDATES
from ..domain.schema import DetectedSchema
from .normalizer import normalize_column_key


def detect_schema(
    columns: Iterable[str],
    candidates: Mapping[str, Sequence[str]] = SEMANTIC_COLUMN_CANDIDATES,
) -> DetectedSchema:
    """Return semantic roles mapped to real stripped source header names."""
    stripped = tuple(str(column).strip() for column in columns)
    lookup: dict[str, str] = {}
    for column in stripped:
        lookup.setdefault(normalize_column_key(column), column)
    detected = {
        role: next(
            (
                lookup[normalize_column_key(alias)]
                for alias in aliases
                if normalize_column_key(alias) in lookup
            ),
            None,
        )
        for role, aliases in candidates.items()
    }
    return DetectedSchema(original_columns=stripped, **detected)
