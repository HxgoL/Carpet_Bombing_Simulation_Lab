"""Composition of endpoint, volume, timing, and label metrics for one window."""

import pandas as pd

from ..domain.schema import DetectedSchema
from .dispersion_metrics import (
    destination_concentration,
    destination_entropy,
    top_destination_shares,
)


def _destination_metrics(
    flows: pd.DataFrame, destination_column: str
) -> dict[str, object]:
    """Return flow distribution, entropy, and concentration by destination."""
    counts = flows[destination_column].value_counts()
    top_share, top_five_share = top_destination_shares(counts)
    metrics: dict[str, object] = {
        "unique_destination_ips": int(counts.size),
        "flows_per_destination_mean": float(counts.mean()),
        "flows_per_destination_median": float(counts.median()),
        "flows_per_destination_max": int(counts.max()),
        "destination_distribution_entropy": destination_entropy(counts),
        "destination_concentration_ratio": destination_concentration(counts),
        "top_destination_share": top_share,
        "top_5_destinations_share": top_five_share,
    }
    for source_column, output_column in (
        ("__total_packets", "packets_per_destination_mean"),
        ("__total_bytes", "bytes_per_destination_mean"),
    ):
        if source_column in flows:
            totals = flows.groupby(destination_column)[source_column].sum(min_count=1)
            metrics[output_column] = float(totals.mean())
    return metrics


def _endpoint_metrics(
    flows: pd.DataFrame, detected_schema: DetectedSchema
) -> dict[str, object]:
    """Return endpoint/port cardinality plus fan-out and fan-in."""
    metrics: dict[str, object] = {}
    if detected_schema.source_ip:
        metrics["unique_source_ips"] = int(flows[detected_schema.source_ip].nunique())
    if detected_schema.destination_ip:
        metrics.update(_destination_metrics(flows, detected_schema.destination_ip))
    if detected_schema.source_port:
        metrics["unique_source_ports"] = int(flows[detected_schema.source_port].nunique())
    if detected_schema.destination_port:
        metrics["unique_destination_ports"] = int(
            flows[detected_schema.destination_port].nunique()
        )
    if detected_schema.source_ip and detected_schema.destination_ip:
        fanout = flows.groupby(detected_schema.source_ip)[detected_schema.destination_ip].nunique()
        fanin = flows.groupby(detected_schema.destination_ip)[detected_schema.source_ip].nunique()
        metrics["source_to_destination_fanout"] = float(fanout.mean())
        metrics["destination_to_source_fanin"] = float(fanin.mean())
    return metrics


def _timing_metrics(flows: pd.DataFrame, timestamp_column: str) -> dict[str, float]:
    """Return inter-arrival median/std and statistically valid burstiness."""
    deltas = flows[timestamp_column].sort_values().diff().dt.total_seconds().dropna()
    median = float(deltas.median()) if not deltas.empty else float("nan")
    std = float(deltas.std(ddof=0)) if len(deltas) >= 2 else float("nan")
    burstiness = float("nan")
    if len(deltas) >= 2:
        mean = float(deltas.mean())
        denominator = std + mean
        burstiness = (std - mean) / denominator if denominator > 0 else float("nan")
    return {
        "inter_arrival_time_median": median,
        "inter_arrival_time_std": std,
        "burstiness_index": burstiness,
    }


def calculate_window_metrics(
    window_start: pd.Timestamp,
    flows: pd.DataFrame,
    frequency: str,
    detected_schema: DetectedSchema,
) -> dict[str, object]:
    """Return all available descriptive metrics for one non-empty time window."""
    seconds = max(float(pd.to_timedelta(frequency).total_seconds()), 1e-9)
    metrics: dict[str, object] = {
        "window_size": frequency,
        "window_start": window_start,
        "flow_count": len(flows),
        "aggregate_flow_rate": len(flows) / seconds,
    }
    metrics.update(_endpoint_metrics(flows, detected_schema))
    for source_column, output_column in (
        ("__total_packets", "aggregate_packets"),
        ("__total_bytes", "aggregate_bytes"),
    ):
        if source_column in flows:
            metrics[output_column] = float(flows[source_column].sum())
    metrics.update(_timing_metrics(flows, detected_schema.timestamp))
    if detected_schema.label:
        proportions = flows[detected_schema.label].value_counts(normalize=True, dropna=False)
        metrics.update(
            {
                f"label_proportion__{str(label)}": float(proportion)
                for label, proportion in proportions.items()
            }
        )
    return metrics
