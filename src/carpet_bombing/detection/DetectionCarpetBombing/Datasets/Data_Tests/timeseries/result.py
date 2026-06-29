"""Pandas-bearing output of temporal flow preparation."""

from dataclasses import dataclass

import pandas as pd


@dataclass(slots=True)
class TimeSeriesResult:
    """Prepared flows, explicit windows, duplicate count, and delta mapping."""

    dataframe: pd.DataFrame
    window_statistics: pd.DataFrame
    duplicate_timestamp_rows: int
    delta_columns: dict[str, str]
