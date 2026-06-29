"""Explicit non-interpolating network-flow aggregation by configured windows."""

import pandas as pd

from ..domain.schema import DetectedSchema


def _add_unique_counts(
    window_statistics: pd.DataFrame,
    grouped: pd.core.groupby.DataFrameGroupBy,
    detected_schema: DetectedSchema,
) -> None:
    """Add endpoint, port, and protocol cardinalities to the output frame."""
    fields = {
        "unique_source_ips": detected_schema.source_ip,
        "unique_destination_ips": detected_schema.destination_ip,
        "unique_source_ports": detected_schema.source_port,
        "unique_destination_ports": detected_schema.destination_port,
        "unique_protocols": detected_schema.protocol,
    }
    for output_column, source_column in fields.items():
        if source_column:
            window_statistics[output_column] = grouped[source_column].nunique(
                dropna=True
            )


def _add_volume_statistics(
    window_statistics: pd.DataFrame,
    grouped: pd.core.groupby.DataFrameGroupBy,
    detected_schema: DetectedSchema,
) -> None:
    """Add packet, byte, duration, and rate aggregations when available."""
    if detected_schema.packet_columns():
        packet_sums = grouped[list(detected_schema.packet_columns())].sum(min_count=1)
        window_statistics["aggregate_packets"] = packet_sums.sum(axis=1, min_count=1)
    if detected_schema.byte_columns():
        byte_sums = grouped[list(detected_schema.byte_columns())].sum(min_count=1)
        window_statistics["aggregate_bytes"] = byte_sums.sum(axis=1, min_count=1)
    if detected_schema.flow_duration:
        window_statistics["flow_duration_mean"] = grouped[
            detected_schema.flow_duration
        ].mean()
    for metric in (
        detected_schema.flow_bytes_per_second,
        detected_schema.flow_packets_per_second,
    ):
        if metric:
            key = "flow_bytes_per_second" if "Bytes" in metric else "flow_packets_per_second"
            window_statistics[f"{key}_mean"] = grouped[metric].mean()
            window_statistics[f"{key}_max"] = grouped[metric].max()


def _label_counts(
    indexed_flows: pd.DataFrame,
    label_column: str,
    frequency: str,
) -> pd.DataFrame:
    """Return a wide label-count frame aligned on temporal windows."""
    counts = (
        indexed_flows.groupby([pd.Grouper(freq=frequency), label_column])
        .size()
        .unstack(fill_value=0)
    )
    counts.columns = [f"label_count__{str(label).strip()}" for label in counts.columns]
    return counts


def aggregate_flow_windows(
    dataframe: pd.DataFrame,
    detected_schema: DetectedSchema,
    frequency: str,
) -> pd.DataFrame:
    """Return statistics for non-empty windows without filling missing periods."""
    timestamp_column = detected_schema.timestamp
    if timestamp_column is None:
        raise ValueError("Window aggregation requires a timestamp")
    indexed_flows = dataframe.set_index(timestamp_column, drop=False)
    grouped = indexed_flows.groupby(pd.Grouper(freq=frequency))
    window_statistics = grouped.size().rename("flow_count").to_frame()
    _add_unique_counts(window_statistics, grouped, detected_schema)
    _add_volume_statistics(window_statistics, grouped, detected_schema)
    if detected_schema.label:
        window_statistics = window_statistics.join(
            _label_counts(indexed_flows, detected_schema.label, frequency), how="left"
        )
    non_empty = window_statistics.loc[window_statistics["flow_count"] > 0].reset_index()
    non_empty.insert(0, "window_size", frequency)
    return non_empty
