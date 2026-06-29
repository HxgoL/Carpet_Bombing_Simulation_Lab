"""Explicit whitespace normalization for CSV column names."""

import pandas as pd


def strip_column_names(
    dataframe: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, str]]:
    """Return a renamed copy and source names keyed by stripped names.

    Raises:
        ValueError: If stripping would create ambiguous duplicate names.
    """
    original_names = [str(column) for column in dataframe.columns]
    stripped_names = [column.strip() for column in original_names]
    if len(stripped_names) != len(set(stripped_names)):
        raise ValueError("Column whitespace normalization creates duplicate names")
    normalized = dataframe.copy()
    normalized.columns = stripped_names
    return normalized, dict(zip(stripped_names, original_names, strict=True))
