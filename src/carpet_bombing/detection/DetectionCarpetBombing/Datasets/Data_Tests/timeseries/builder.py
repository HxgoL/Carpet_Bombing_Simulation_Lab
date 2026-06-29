"""Readable orchestration of chronological sorting, deltas, and windows."""

from collections.abc import Sequence
import logging

import pandas as pd

from ..domain.errors import MissingTimestampColumnError
from ..domain.schema import DetectedSchema
from .inter_arrival import add_inter_arrival_columns
from .result import TimeSeriesResult
from .window_aggregator import aggregate_flow_windows

LOGGER = logging.getLogger(__name__)


def _chronological_copy(
    dataframe: pd.DataFrame, timestamp_column: str
) -> pd.DataFrame:
    """Return a stable globally sorted copy preserving source provenance order."""
    sort_columns = [timestamp_column]
    sort_columns.extend(
        column
        for column in ("__source_file", "__source_row")
        if column in dataframe
    )
    return dataframe.sort_values(sort_columns, kind="mergesort").reset_index(drop=True)


def build_time_series(
    cleaned_flows: pd.DataFrame,
    detected_schema: DetectedSchema,
    window_sizes: Sequence[str],
) -> TimeSeriesResult:
    """Return sorted flows, group-safe deltas, and configured window statistics."""
    timestamp_column = detected_schema.timestamp
    if timestamp_column is None or timestamp_column not in cleaned_flows:
        raise MissingTimestampColumnError(
            "No detected timestamp is available for time-series analysis"
        )
    if cleaned_flows.empty:
        raise ValueError("No cleaned rows are available for time-series analysis")
    if not pd.api.types.is_datetime64_any_dtype(cleaned_flows[timestamp_column]):
        raise ValueError(f"Timestamp column '{timestamp_column}' is not datetime typed")
    ordered_flows = _chronological_copy(cleaned_flows, timestamp_column)
    ordered_flows["timestamp_duplicated"] = ordered_flows.duplicated(
        timestamp_column, keep=False
    )
    duplicate_count = int(ordered_flows["timestamp_duplicated"].sum())
    enriched_flows, delta_columns = add_inter_arrival_columns(
        ordered_flows, detected_schema
    )
    window_frames = [
        aggregate_flow_windows(enriched_flows, detected_schema, frequency)
        for frequency in window_sizes
    ]
    indexed_flows = enriched_flows.set_index(timestamp_column, drop=False)
    window_statistics = pd.concat(window_frames, ignore_index=True, sort=False)
    LOGGER.info(
        "Built time series with %d rows, %d duplicate timestamp rows and %d windows",
        len(indexed_flows),
        duplicate_count,
        len(window_statistics),
    )
    return TimeSeriesResult(
        dataframe=indexed_flows,
        window_statistics=window_statistics,
        duplicate_timestamp_rows=duplicate_count,
        delta_columns=delta_columns,
    )
