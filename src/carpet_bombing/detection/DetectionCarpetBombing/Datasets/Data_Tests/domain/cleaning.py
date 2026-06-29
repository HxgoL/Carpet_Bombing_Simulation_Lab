"""Typed cleaning audit models independent from pandas and file output."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class RemovedColumn:
    """Evidence supporting one sample-column removal."""

    name: str
    reason: str
    dtype: str
    unique_count: int
    missing_count: int
    missing_percentage: float


@dataclass(frozen=True, slots=True)
class FilteredRowsSummary:
    """Non-overlapping row filters and non-destructive conversion diagnostics."""

    initial_rows: int
    final_rows: int
    by_reason: dict[str, int]
    invalid_type_conversions: dict[str, int] = field(default_factory=dict)
    mixed_numeric_columns: dict[str, object] = field(default_factory=dict)
    infinite_values_replaced: int = 0

    @property
    def total_filtered_rows(self) -> int:
        """Return the number of rows removed by the cleaning pipeline."""
        return self.initial_rows - self.final_rows
