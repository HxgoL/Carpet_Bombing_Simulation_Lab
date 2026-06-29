"""Audited removal of exported, empty, constant, and duplicate columns."""

from dataclasses import dataclass

import pandas as pd

from ..domain.cleaning import RemovedColumn


@dataclass(slots=True)
class ColumnPruning:
    """Pruned frame and typed evidence for every removed column."""

    dataframe: pd.DataFrame
    removed_columns: list[RemovedColumn]


def _removal_record(
    series: pd.Series, reason: str, original_name: str
) -> RemovedColumn:
    """Capture stable evidence before removing one column."""
    missing_count = int(series.isna().sum())
    return RemovedColumn(
        name=original_name,
        reason=reason,
        dtype=str(series.dtype),
        unique_count=int(series.nunique(dropna=True)),
        missing_count=missing_count,
        missing_percentage=round(100.0 * missing_count / max(len(series), 1), 4),
    )


def _drop_with_reason(
    dataframe: pd.DataFrame,
    column: str,
    reason: str,
    original_names: dict[str, str],
    removed_columns: list[RemovedColumn],
) -> pd.DataFrame:
    """Record and remove one column from a copied working frame."""
    removed_columns.append(
        _removal_record(dataframe[column], reason, original_names.get(column, column))
    )
    return dataframe.drop(columns=column)


def prune_columns(
    dataframe: pd.DataFrame,
    protected_columns: frozenset[str],
    original_names: dict[str, str],
) -> ColumnPruning:
    """Remove only allowed sample-useless columns while protecting business fields."""
    pruned = dataframe.copy()
    removed: list[RemovedColumn] = []
    for column in list(pruned.columns):
        if column.casefold().startswith("unnamed:"):
            pruned = _drop_with_reason(
                pruned, column, "exported_index", original_names, removed
            )
    for column in list(pruned.columns):
        if column in protected_columns:
            continue
        if pruned[column].isna().all():
            pruned = _drop_with_reason(
                pruned, column, "entirely_empty", original_names, removed
            )
        elif pruned[column].nunique(dropna=False) <= 1:
            pruned = _drop_with_reason(
                pruned, column, "constant_in_sample", original_names, removed
            )
    retained: list[str] = []
    for column in list(pruned.columns):
        if column in protected_columns:
            retained.append(column)
            continue
        duplicate_of = next(
            (other for other in retained if pruned[column].equals(pruned[other])), None
        )
        if duplicate_of:
            pruned = _drop_with_reason(
                pruned,
                column,
                f"strict_duplicate_of:{duplicate_of}",
                original_names,
                removed,
            )
        else:
            retained.append(column)
    return ColumnPruning(pruned, removed)
