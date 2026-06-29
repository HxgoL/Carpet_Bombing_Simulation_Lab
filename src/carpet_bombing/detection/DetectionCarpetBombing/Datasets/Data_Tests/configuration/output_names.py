"""Immutable names of artifacts produced by one analysis run."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class OutputNames:
    """Stable output filenames retained for backward compatibility."""

    raw_sample: str = "ddos_sample_raw.csv"
    cleaned_sample: str = "ddos_sample_cleaned.csv"
    time_series: str = "ddos_time_series.csv"
    window_statistics: str = "ddos_window_statistics.csv"
    carpet_features: str = "carpet_bombing_features.csv"
    statistics: str = "ddos_statistics.json"
    archive_inventory: str = "archive_inventory.json"
    detected_schema: str = "detected_schema.json"
    removed_columns: str = "removed_columns.json"
    filtered_rows: str = "filtered_rows_summary.json"
    report: str = "ddos_analysis_report.md"
    metadata: str = "analysis_metadata.json"
