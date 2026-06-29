"""Pandas-bearing result returned by the cleaning application service."""

from dataclasses import dataclass, field

import pandas as pd

from ..domain.cleaning import FilteredRowsSummary, RemovedColumn
from ..domain.schema import DetectedSchema


@dataclass(slots=True)
class CleaningResult:
    """Cleaned flows plus typed row and column audit evidence."""

    dataframe: pd.DataFrame
    detected_schema: DetectedSchema
    removed_columns: list[RemovedColumn]
    filtered_rows: FilteredRowsSummary
    warnings: list[str] = field(default_factory=list)
    non_blocking_errors: list[str] = field(default_factory=list)
