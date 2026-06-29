"""Sampling and reproducibility metadata derived by the application layer."""

from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
import platform

import pandas as pd

from ..configuration.analysis_settings import AnalysisSettings


def build_sampling_metadata(
    raw_sample: pd.DataFrame,
    settings: AnalysisSettings,
    selected_members: tuple[str, ...],
    label_column: str | None,
) -> dict[str, object]:
    """Return stable sample provenance, balance, and documented strategy bias."""
    label_distribution = (
        {
            str(label).strip(): int(count)
            for label, count in raw_sample[label_column].value_counts().items()
        }
        if label_column
        else {}
    )
    limitation = (
        "Prioritizes an earliest bounded consecutive temporal window; label and file balance are not guaranteed."
        if settings.sample_strategy.value == "chronological_window"
        else "Balances labels deterministically but breaks temporal continuity and may favor early matching rows."
    )
    return {
        "strategy": settings.sample_strategy.value,
        "requested_size": settings.sample_size,
        "actual_size": len(raw_sample),
        "random_state": settings.random_state,
        "selected_members": list(selected_members),
        "rows_per_file": {
            str(key): int(value)
            for key, value in raw_sample["__source_file"].value_counts().items()
        },
        "label_distribution": label_distribution,
        "limitations": limitation,
    }


def _package_version(distribution: str) -> str:
    """Return an installed package version or an explicit unavailable marker."""
    try:
        return version(distribution)
    except PackageNotFoundError:
        return "unavailable"


def build_analysis_metadata(
    settings: AnalysisSettings, selected_members: tuple[str, ...]
) -> dict[str, object]:
    """Return execution time, configuration, thresholds, and runtime versions."""
    return {
        "analysis_timestamp_utc": datetime.now(timezone.utc),
        "archive_path": settings.archive_path.resolve(),
        "selected_members": list(selected_members),
        "configuration": {
            "sample_size": settings.sample_size,
            "sample_strategy": settings.sample_strategy.value,
            "random_state": settings.random_state,
            "window_sizes": settings.window_sizes,
            "chunk_size": settings.chunk_size,
            "scan_all_labels": settings.scan_all_labels,
            "exploratory_thresholds": {
                "high_destination_count": settings.high_destination_count,
                "high_aggregate_flow_count": settings.high_aggregate_flow_count,
                "low_mean_flows_per_destination": settings.low_mean_flows_per_destination,
            },
        },
        "versions": {
            "python": platform.python_version(),
            "pandas": _package_version("pandas"),
            "numpy": _package_version("numpy"),
        },
    }
