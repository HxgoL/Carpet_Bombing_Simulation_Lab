"""Endpoint, port, protocol, duration, volume, and rate statistics."""

import pandas as pd

from ..domain.schema import DetectedSchema
from .primitives import describe_numeric, top_counts


def network_statistics(
    cleaned_flows: pd.DataFrame, detected_schema: DetectedSchema, top_n: int
) -> dict[str, object]:
    """Return only network metrics supported by the detected schema."""
    statistics: dict[str, object] = {
        "available_metrics": [],
        "unavailable_metrics": [],
    }
    for role in ("source_ip", "destination_ip", "source_port", "destination_port"):
        column = getattr(detected_schema, role)
        if column:
            statistics[f"unique_{role}"] = int(cleaned_flows[column].nunique(dropna=True))
            statistics[f"top_{role}"] = top_counts(cleaned_flows[column], top_n)
            statistics["available_metrics"].append(role)
        else:
            statistics["unavailable_metrics"].append(role)
    if detected_schema.source_ip and detected_schema.destination_ip:
        pair_columns = [detected_schema.source_ip, detected_schema.destination_ip]
        statistics["unique_source_destination_pairs"] = int(
            cleaned_flows[pair_columns].drop_duplicates().shape[0]
        )
        fanout = cleaned_flows.groupby(detected_schema.source_ip)[detected_schema.destination_ip].nunique()
        fanin = cleaned_flows.groupby(detected_schema.destination_ip)[detected_schema.source_ip].nunique()
        statistics["destinations_per_source"] = describe_numeric(fanout)
        statistics["sources_per_destination"] = describe_numeric(fanin)
    if detected_schema.protocol:
        statistics["protocol_distribution"] = top_counts(
            cleaned_flows[detected_schema.protocol], top_n
        )
    families = {
        "flow_duration": [detected_schema.flow_duration],
        "packet_counts": list(detected_schema.packet_columns()),
        "byte_counts": list(detected_schema.byte_columns()),
        "flow_rates": [detected_schema.flow_bytes_per_second, detected_schema.flow_packets_per_second],
    }
    for family, columns in families.items():
        statistics[family] = {
            column: describe_numeric(cleaned_flows[column])
            for column in columns
            if column
        }
    return statistics
