"""Explicit coercion of the detected timestamp column."""

from dataclasses import dataclass

import pandas as pd

from ..domain.errors import MissingTimestampColumnError


@dataclass(slots=True)
class TimestampConversion:
    """Copied frame and count of non-null timestamps that failed parsing."""

    dataframe: pd.DataFrame
    invalid_conversion_count: int


def convert_timestamp(
    dataframe: pd.DataFrame, timestamp_column: str | None
) -> TimestampConversion:
    """Convert one detected timestamp using mixed-format coercion."""
    if timestamp_column is None or timestamp_column not in dataframe:
        raise MissingTimestampColumnError("No exploitable timestamp column detected")
    converted_frame = dataframe.copy()
    source = converted_frame[timestamp_column]
    converted = pd.to_datetime(source, errors="coerce", format="mixed")
    invalid_count = int((source.notna() & converted.isna()).sum())
    converted_frame[timestamp_column] = converted
    return TimestampConversion(converted_frame, invalid_count)
