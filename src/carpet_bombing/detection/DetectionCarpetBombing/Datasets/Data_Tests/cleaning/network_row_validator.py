"""Ordered validation of duplicates, timestamps, ports, counters, and IPs."""

from dataclasses import dataclass
import ipaddress

import pandas as pd

from ..domain.schema import DetectedSchema


FILTER_REASONS = (
    "csv_parsing_error",
    "invalid_timestamp",
    "invalid_port",
    "negative_duration",
    "negative_counter",
    "invalid_source_ip",
    "invalid_destination_ip",
    "exact_duplicate",
)


@dataclass(slots=True)
class RowValidation:
    """Filtered frame and non-overlapping removal counts by reason."""

    dataframe: pd.DataFrame
    counts: dict[str, int]


def _is_valid_ip(value: object) -> bool:
    """Return whether a non-null value is a syntactically valid IPv4/IPv6 address."""
    if pd.isna(value) or not str(value).strip():
        return False
    try:
        ipaddress.ip_address(str(value).strip())
        return True
    except ValueError:
        return False


def _remove_masked_rows(
    dataframe: pd.DataFrame,
    invalid_mask: pd.Series,
    reason: str,
    counts: dict[str, int],
) -> pd.DataFrame:
    """Return a filtered copy and increment one non-overlapping reason count."""
    aligned_mask = invalid_mask.reindex(dataframe.index, fill_value=False).fillna(True)
    counts[reason] += int(aligned_mask.sum())
    return dataframe.loc[~aligned_mask].copy()


def _invalid_ports(
    dataframe: pd.DataFrame, detected_schema: DetectedSchema
) -> pd.Series:
    """Return rows containing a missing or out-of-range detected port."""
    mask = pd.Series(False, index=dataframe.index)
    for column in (detected_schema.source_port, detected_schema.destination_port):
        if column:
            mask |= dataframe[column].isna() | ~dataframe[column].between(0, 65535)
    return mask


def _negative_counters(
    dataframe: pd.DataFrame, detected_schema: DetectedSchema
) -> pd.Series:
    """Return rows containing negative detected packet or byte counters."""
    mask = pd.Series(False, index=dataframe.index)
    for column in (*detected_schema.packet_columns(), *detected_schema.byte_columns()):
        mask |= dataframe[column].notna() & (dataframe[column] < 0)
    return mask


def validate_network_rows(
    dataframe: pd.DataFrame, detected_schema: DetectedSchema
) -> RowValidation:
    """Apply ordered validity rules so each removed row has exactly one reason."""
    validated = dataframe.copy()
    counts = {reason: 0 for reason in FILTER_REASONS}
    business_columns = [
        column
        for column in validated.columns
        if column not in {"__source_file", "__source_row"}
    ]
    checks: list[tuple[str, pd.Series]] = [
        ("exact_duplicate", validated.duplicated(business_columns, keep="first")),
        ("invalid_timestamp", validated[detected_schema.timestamp].isna()),
        ("invalid_port", _invalid_ports(validated, detected_schema)),
    ]
    for reason, mask in checks:
        validated = _remove_masked_rows(validated, mask, reason, counts)
    if detected_schema.flow_duration:
        duration = validated[detected_schema.flow_duration]
        validated = _remove_masked_rows(
            validated,
            duration.notna() & (duration < 0),
            "negative_duration",
            counts,
        )
    validated = _remove_masked_rows(
        validated,
        _negative_counters(validated, detected_schema),
        "negative_counter",
        counts,
    )
    for reason, column in (
        ("invalid_source_ip", detected_schema.source_ip),
        ("invalid_destination_ip", detected_schema.destination_ip),
    ):
        if column:
            validated = _remove_masked_rows(
                validated, ~validated[column].map(_is_valid_ip), reason, counts
            )
    return RowValidation(validated, counts)
