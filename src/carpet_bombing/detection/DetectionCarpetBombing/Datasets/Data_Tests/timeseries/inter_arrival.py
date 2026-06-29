"""Group-safe inter-arrival calculations on chronologically sorted flows."""

from collections.abc import Sequence

import pandas as pd

from ..domain.schema import DetectedSchema


def _groupings(detected_schema: DetectedSchema) -> list[tuple[str, list[str]]]:
    """Return supported names and actual columns for temporal grouping."""
    groups: list[tuple[str, list[str]]] = [("global", [])]
    if detected_schema.source_ip:
        groups.append(("source", [detected_schema.source_ip]))
    if detected_schema.destination_ip:
        groups.append(("destination", [detected_schema.destination_ip]))
    if detected_schema.source_ip and detected_schema.destination_ip:
        groups.append(
            (
                "source_destination",
                [detected_schema.source_ip, detected_schema.destination_ip],
            )
        )
    if detected_schema.label:
        groups.append(("label", [detected_schema.label]))
    return groups


def _delta_seconds(
    dataframe: pd.DataFrame,
    timestamp_column: str,
    group_columns: Sequence[str],
) -> pd.Series:
    """Return global or within-group chronological delta seconds."""
    if group_columns:
        deltas = dataframe.groupby(
            list(group_columns), dropna=False, sort=False
        )[timestamp_column].diff()
    else:
        deltas = dataframe[timestamp_column].diff()
    return deltas.dt.total_seconds()


def add_inter_arrival_columns(
    dataframe: pd.DataFrame, detected_schema: DetectedSchema
) -> tuple[pd.DataFrame, dict[str, str]]:
    """Return a copy with one explicitly named delta per supported grouping."""
    timestamp_column = detected_schema.timestamp
    if timestamp_column is None:
        raise ValueError("Inter-arrival calculation requires a timestamp")
    enriched = dataframe.copy()
    delta_columns: dict[str, str] = {}
    for group_name, group_columns in _groupings(detected_schema):
        output_column = f"inter_arrival_seconds__{group_name}"
        enriched[output_column] = _delta_seconds(
            enriched, timestamp_column, group_columns
        )
        delta_columns[group_name] = output_column
    return enriched, delta_columns
