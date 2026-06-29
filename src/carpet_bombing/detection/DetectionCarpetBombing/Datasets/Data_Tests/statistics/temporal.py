"""Timestamp validity, coverage, intervals, and busiest-period statistics."""

import pandas as pd

from ..cleaning.result import CleaningResult
from ..domain.schema import DetectedSchema
from ..timeseries.result import TimeSeriesResult
from .primitives import describe_numeric


def temporal_statistics(
    time_series: TimeSeriesResult,
    detected_schema: DetectedSchema,
    cleaning: CleaningResult,
    top_n: int,
) -> dict[str, object]:
    """Return timestamp coverage and activity summaries at second/minute scale."""
    timestamp_column = detected_schema.timestamp
    if timestamp_column is None:
        return {"available": False, "reason": "timestamp not detected"}
    timestamps = time_series.dataframe[timestamp_column].dropna().sort_values()
    deltas = timestamps.diff().dt.total_seconds().dropna()
    per_second = timestamps.dt.floor("s").value_counts().sort_index()
    per_minute = timestamps.dt.floor("min").value_counts().sort_index()
    return {
        "available": True,
        "valid_timestamps": int(timestamps.size),
        "invalid_timestamps": cleaning.filtered_rows.by_reason["invalid_timestamp"],
        "duplicate_timestamp_rows": time_series.duplicate_timestamp_rows,
        "minimum_timestamp": timestamps.min(),
        "maximum_timestamp": timestamps.max(),
        "coverage_seconds": float((timestamps.max() - timestamps.min()).total_seconds()),
        "interval_seconds": {
            "median": float(deltas.median()) if not deltas.empty else None,
            "mean": float(deltas.mean()) if not deltas.empty else None,
            "maximum": float(deltas.max()) if not deltas.empty else None,
        },
        "flows_per_second": describe_numeric(per_second),
        "flows_per_minute": describe_numeric(per_minute),
        "busiest_seconds": {str(key): int(value) for key, value in per_second.nlargest(top_n).items()},
        "busiest_minutes": {str(key): int(value) for key, value in per_minute.nlargest(top_n).items()},
    }
