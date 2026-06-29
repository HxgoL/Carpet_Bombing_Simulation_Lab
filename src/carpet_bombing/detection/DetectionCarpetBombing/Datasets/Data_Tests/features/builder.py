"""Window orchestration for descriptive carpet-bombing feature calculation."""

from collections.abc import Sequence

import pandas as pd

from ..domain.errors import MissingTimestampColumnError
from ..domain.schema import DetectedSchema
from .result import CarpetFeatureResult
from .window_metrics import calculate_window_metrics


def _unavailable_metrics(detected_schema: DetectedSchema) -> dict[str, str]:
    """Return reasons for every metric family unsupported by the schema."""
    fields = {
        "source_metrics": (detected_schema.source_ip, "source IP column was not detected"),
        "destination_metrics": (
            detected_schema.destination_ip,
            "destination IP column was not detected",
        ),
        "source_port_metrics": (
            detected_schema.source_port,
            "source port column was not detected",
        ),
        "destination_port_metrics": (
            detected_schema.destination_port,
            "destination port column was not detected",
        ),
        "packet_metrics": (detected_schema.packet_columns(), "packet counters were not detected"),
        "byte_metrics": (detected_schema.byte_columns(), "byte counters were not detected"),
        "label_proportions": (detected_schema.label, "label column was not detected"),
    }
    return {name: reason for name, (available, reason) in fields.items() if not available}


def _add_total_columns(
    dataframe: pd.DataFrame, detected_schema: DetectedSchema
) -> pd.DataFrame:
    """Return a copy containing row-level total packet/byte inputs when possible."""
    enriched = dataframe.copy()
    if detected_schema.packet_columns():
        enriched["__total_packets"] = enriched[
            list(detected_schema.packet_columns())
        ].sum(axis=1, min_count=1)
    if detected_schema.byte_columns():
        enriched["__total_bytes"] = enriched[list(detected_schema.byte_columns())].sum(
            axis=1, min_count=1
        )
    return enriched


def build_carpet_bombing_features(
    time_series: pd.DataFrame,
    detected_schema: DetectedSchema,
    window_sizes: Sequence[str],
) -> CarpetFeatureResult:
    """Return available descriptive feature rows for all configured windows."""
    timestamp_column = detected_schema.timestamp
    if timestamp_column is None or timestamp_column not in time_series:
        raise MissingTimestampColumnError(
            "Carpet-bombing features require a detected timestamp"
        )
    indexed_flows = _add_total_columns(time_series, detected_schema).set_index(
        timestamp_column, drop=False
    )
    records = [
        calculate_window_metrics(window_start, flows, frequency, detected_schema)
        for frequency in window_sizes
        for window_start, flows in indexed_flows.groupby(pd.Grouper(freq=frequency))
        if not flows.empty and not pd.isna(window_start)
    ]
    return CarpetFeatureResult(
        dataframe=pd.DataFrame.from_records(records),
        unavailable_metrics=_unavailable_metrics(detected_schema),
    )
