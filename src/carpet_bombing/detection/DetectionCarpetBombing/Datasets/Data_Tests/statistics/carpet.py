"""Exploratory summaries and repetition counts over carpet feature windows."""

import numpy as np
import pandas as pd

from ..features.result import CarpetFeatureResult
from .primitives import describe_numeric


def _maximum_true_run(mask: pd.Series) -> int:
    """Return the longest consecutive run of truthy values in order."""
    longest = 0
    current = 0
    for value in mask.fillna(False).astype(bool):
        current = current + 1 if value else 0
        longest = max(longest, current)
    return longest


def _window_summary(
    windows: pd.DataFrame,
    high_destination_count: int,
    high_flow_count: int,
    low_mean_per_destination: float,
) -> dict[str, object]:
    """Return dispersion counts, repetition, and feature distributions."""
    ordered = windows.sort_values("window_start", kind="mergesort")
    destination_counts = ordered.get(
        "unique_destination_ips", pd.Series(0, index=ordered.index)
    )
    multiple_destinations = destination_counts > 1
    high_diversity = destination_counts >= high_destination_count
    mean_per_destination = ordered.get(
        "flows_per_destination_mean", pd.Series(np.inf, index=ordered.index)
    )
    aggregate_low_individual = (
        (ordered["flow_count"] >= high_flow_count)
        & (mean_per_destination <= low_mean_per_destination)
    )
    distribution_columns = (
        "flow_count",
        "unique_destination_ips",
        "unique_destination_ports",
        "source_to_destination_fanout",
        "destination_to_source_fanin",
        "destination_distribution_entropy",
        "destination_concentration_ratio",
        "top_destination_share",
        "aggregate_packets",
        "aggregate_bytes",
    )
    return {
        "window_count": len(ordered),
        "windows_with_multiple_destinations": int(multiple_destinations.sum()),
        "windows_with_high_destination_diversity": int(high_diversity.sum()),
        "high_destination_diversity_share": round(float(high_diversity.mean()), 6),
        "maximum_consecutive_high_diversity_windows": _maximum_true_run(high_diversity),
        "windows_with_high_aggregate_and_low_per_destination": int(aggregate_low_individual.sum()),
        "high_aggregate_low_per_destination_share": round(float(aggregate_low_individual.mean()), 6),
        "feature_distributions": {
            column: describe_numeric(ordered[column])
            for column in distribution_columns
            if column in ordered
        },
    }


def carpet_bombing_statistics(
    carpet_features: CarpetFeatureResult,
    *,
    high_destination_count: int,
    high_flow_count: int,
    low_mean_per_destination: float,
) -> dict[str, object]:
    """Return feature summaries under explicitly exploratory thresholds."""
    statistics: dict[str, object] = {
        "unavailable_metrics": carpet_features.unavailable_metrics,
        "exploratory_thresholds": {
            "high_destination_count": high_destination_count,
            "high_aggregate_flow_count": high_flow_count,
            "low_mean_flows_per_destination": low_mean_per_destination,
            "interpretation": "Exploratory only; these thresholds are not attack labels.",
        },
        "windows": {},
    }
    if carpet_features.dataframe.empty:
        statistics["reason"] = "no feature window could be built"
        return statistics
    statistics["windows"] = {
        str(frequency): _window_summary(
            windows,
            high_destination_count,
            high_flow_count,
            low_mean_per_destination,
        )
        for frequency, windows in carpet_features.dataframe.groupby("window_size")
    }
    return statistics
