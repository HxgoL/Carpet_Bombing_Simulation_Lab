"""Loss-aware numeric conversion driven by the detected network schema."""

from dataclasses import dataclass

import pandas as pd

from ..domain.schema import DetectedSchema


@dataclass(slots=True)
class NumericConversion:
    """Copied frame and diagnostics for forced or mixed numeric fields."""

    dataframe: pd.DataFrame
    invalid_conversions: dict[str, int]
    mixed_numeric_columns: dict[str, object]


def _text_columns(detected_schema: DetectedSchema) -> frozenset[str]:
    """Return semantic fields that must never be coerced to numeric values."""
    return frozenset(
        value
        for value in (
            detected_schema.timestamp,
            detected_schema.flow_id,
            detected_schema.source_ip,
            detected_schema.destination_ip,
            detected_schema.label,
            "__source_file",
        )
        if value
    )


def _forced_numeric_columns(detected_schema: DetectedSchema) -> frozenset[str]:
    """Return detected metrics whose semantic contract is numeric."""
    return frozenset(
        value
        for value in (
            detected_schema.source_port,
            detected_schema.destination_port,
            detected_schema.protocol,
            detected_schema.flow_duration,
            detected_schema.total_fwd_packets,
            detected_schema.total_bwd_packets,
            detected_schema.total_fwd_bytes,
            detected_schema.total_bwd_bytes,
            detected_schema.flow_bytes_per_second,
            detected_schema.flow_packets_per_second,
        )
        if value
    )


def convert_numeric_columns(
    dataframe: pd.DataFrame,
    detected_schema: DetectedSchema,
    mixed_numeric_threshold: float,
) -> NumericConversion:
    """Convert semantic/all-numeric fields and preserve lossy mixed text fields."""
    converted_frame = dataframe.copy()
    invalid_conversions: dict[str, int] = {}
    mixed_columns: dict[str, object] = {}
    excluded = _text_columns(detected_schema)
    forced = _forced_numeric_columns(detected_schema)
    for column in converted_frame.columns:
        series = converted_frame[column]
        if column in excluded or pd.api.types.is_numeric_dtype(series):
            continue
        numeric = pd.to_numeric(series, errors="coerce")
        non_missing_count = int(series.notna().sum())
        ratio = float(numeric.notna().sum()) / non_missing_count if non_missing_count else 0.0
        invalid_count = int((series.notna() & numeric.isna()).sum())
        if column in forced or ratio == 1.0:
            converted_frame[column] = numeric
            if invalid_count:
                invalid_conversions[column] = invalid_count
        elif ratio >= mixed_numeric_threshold:
            mixed_columns[column] = {
                "numeric_values": int(numeric.notna().sum()),
                "non_numeric_values": invalid_count,
                "numeric_ratio": round(ratio, 6),
                "action": "preserved_as_text_to_avoid_data_loss",
            }
    return NumericConversion(converted_frame, invalid_conversions, mixed_columns)
