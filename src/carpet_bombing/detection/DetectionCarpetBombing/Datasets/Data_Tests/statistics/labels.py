"""Sample balance and full-archive label evidence by source CSV."""

import pandas as pd

from ..domain.archive import ArchiveInventory
from ..domain.schema import DetectedSchema


def label_statistics(
    cleaned_flows: pd.DataFrame,
    detected_schema: DetectedSchema,
    archive_inventory: ArchiveInventory,
) -> dict[str, object]:
    """Return sample label distributions and exact per-member archive counts."""
    labels_by_file = {
        member.name: member.label_counts for member in archive_inventory.csv_members
    }
    label_column = detected_schema.label
    if label_column is None:
        return {
            "available": False,
            "labels_by_file": labels_by_file,
            "reason": "label column not detected in selected schema",
        }
    counts = cleaned_flows[label_column].value_counts(dropna=False)
    percentages = counts / max(len(cleaned_flows), 1) * 100.0
    statistics: dict[str, object] = {
        "available": True,
        "sample_labels": [str(label) for label in counts.index],
        "sample_counts": {str(key): int(value) for key, value in counts.items()},
        "sample_percentages": {
            str(key): round(float(value), 6) for key, value in percentages.items()
        },
        "labels_by_file": labels_by_file,
        "sample_imbalance_ratio": (
            float(counts.max() / counts.min()) if len(counts) > 1 and counts.min() else None
        ),
    }
    if detected_schema.source_ip:
        statistics["unique_sources_by_label"] = {
            str(key): int(value)
            for key, value in cleaned_flows.groupby(label_column)[detected_schema.source_ip].nunique().items()
        }
    if detected_schema.destination_ip:
        statistics["unique_destinations_by_label"] = {
            str(key): int(value)
            for key, value in cleaned_flows.groupby(label_column)[detected_schema.destination_ip].nunique().items()
        }
    if detected_schema.timestamp:
        coverage = cleaned_flows.groupby(label_column)[detected_schema.timestamp].agg(["min", "max"])
        statistics["temporal_coverage_by_label"] = {
            str(label): {
                "minimum": row["min"],
                "maximum": row["max"],
                "coverage_seconds": float((row["max"] - row["min"]).total_seconds()),
            }
            for label, row in coverage.iterrows()
        }
    return statistics
