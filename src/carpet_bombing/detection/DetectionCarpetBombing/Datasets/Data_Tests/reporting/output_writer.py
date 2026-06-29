"""Single infrastructure boundary for all CSV, JSON, and Markdown artifacts."""

from dataclasses import dataclass, fields
from pathlib import Path

import pandas as pd

from ..cleaning.result import CleaningResult
from ..configuration.output_names import OutputNames
from ..domain.archive import ArchiveInventory
from ..domain.schema import DetectedSchema
from ..features.result import CarpetFeatureResult
from ..statistics.models import AnalysisStatistics
from ..timeseries.result import TimeSeriesResult
from .artifact_mappings import (
    archive_inventory_mapping,
    detected_schema_mapping,
    filtered_rows_mapping,
    removed_column_mapping,
)
from .json_serializer import write_json
from .markdown_report import build_markdown_report
from .markdown_input import MarkdownReportInput


@dataclass(slots=True)
class OutputPayload:
    """Precomputed data products required to write the twelve artifacts."""

    raw_sample: pd.DataFrame
    cleaning: CleaningResult
    time_series: TimeSeriesResult
    carpet_features: CarpetFeatureResult
    statistics: AnalysisStatistics
    archive_inventory: ArchiveInventory
    source_schema: DetectedSchema
    schema_comparison: dict[str, object]
    selected_members: tuple[str, ...]
    analysis_metadata: dict[str, object]


def _write_csv_artifacts(
    payload: OutputPayload, output_dir: Path, names: OutputNames
) -> None:
    """Write the five DataFrame artifacts without redundant indices."""
    csv_outputs = (
        (names.raw_sample, payload.raw_sample),
        (names.cleaned_sample, payload.cleaning.dataframe),
        (names.time_series, payload.time_series.dataframe),
        (names.window_statistics, payload.time_series.window_statistics),
        (names.carpet_features, payload.carpet_features.dataframe),
    )
    for filename, dataframe in csv_outputs:
        dataframe.to_csv(output_dir / filename, index=False, encoding="utf-8")


def _write_json_artifacts(
    payload: OutputPayload, output_dir: Path, names: OutputNames
) -> tuple[dict[str, object], list[dict[str, object]], dict[str, object]]:
    """Write six strict JSON artifacts and return mappings needed by Markdown."""
    inventory = archive_inventory_mapping(payload.archive_inventory)
    removed_columns = [
        removed_column_mapping(column) for column in payload.cleaning.removed_columns
    ]
    filtered_rows = filtered_rows_mapping(payload.cleaning.filtered_rows)
    schema = detected_schema_mapping(
        payload.cleaning.detected_schema,
        payload.source_schema,
        payload.schema_comparison,
    )
    statistics = payload.statistics.as_dict()
    for filename, value in (
        (names.statistics, statistics),
        (names.archive_inventory, inventory),
        (names.detected_schema, schema),
        (names.removed_columns, removed_columns),
        (names.filtered_rows, filtered_rows),
        (names.metadata, payload.analysis_metadata),
    ):
        write_json(output_dir / filename, value)
    return inventory, removed_columns, filtered_rows


def write_outputs(
    payload: OutputPayload, output_dir: Path, names: OutputNames
) -> tuple[Path, ...]:
    """Write all backward-compatible artifacts from precomputed products."""
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_csv_artifacts(payload, output_dir, names)
    inventory, removed_columns, filtered_rows = _write_json_artifacts(
        payload, output_dir, names
    )
    report = build_markdown_report(
        MarkdownReportInput(
            archive_path=Path(payload.archive_inventory.archive_path),
            inventory=inventory,
            selected_members=payload.selected_members,
            schema_mapping=payload.cleaning.detected_schema.semantic_mapping(),
            statistics=payload.statistics.as_dict(),
            removed_columns=removed_columns,
            filtered_rows=filtered_rows,
            random_state=int(
                payload.analysis_metadata["configuration"]["random_state"]
            ),
        )
    )
    report_path = output_dir / names.report
    report_path.write_text(report, encoding="utf-8")
    return tuple(
        output_dir / getattr(names, output_field.name)
        for output_field in fields(names)
    )
