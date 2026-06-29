"""Application use case expressed as a readable sequence of delegated steps.

The pipeline coordinates components and logging. It implements no ZIP parsing,
cleaning rule, feature formula, statistical calculation, or output format.
"""

from dataclasses import dataclass
import logging
from pathlib import Path

import pandas as pd

from ..archive.member_selector import select_csv_members
from ..archive.zip_inventory import inspect_zip_members
from ..cleaning.pipeline import CleaningPipeline
from ..cleaning.result import CleaningResult
from ..configuration.analysis_settings import AnalysisSettings
from ..domain.archive import ArchiveInventory, CsvMemberMetadata
from ..domain.errors import MissingTimestampColumnError, NoCsvMemberFoundError
from ..domain.schema import DetectedSchema
from ..features.builder import build_carpet_bombing_features
from ..features.result import CarpetFeatureResult
from ..loading.csv_inspector import inspect_csv_members
from ..reporting.output_writer import OutputPayload, write_outputs
from ..sampling.selector import select_sample
from ..sampling.options import SamplingOptions
from ..schema.comparator import compare_schemas, compatible_schema_names
from ..schema.detector import detect_schema
from ..statistics.collector import collect_statistics
from ..statistics.models import AnalysisStatistics, StatisticsContext, StatisticsOptions
from ..timeseries.builder import build_time_series
from ..timeseries.result import TimeSeriesResult
from .analysis_metadata import build_analysis_metadata, build_sampling_metadata
from .analysis_result import AnalysisResult

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class _InspectedSource:
    """Archive inventory, member schemas, and compatibility evidence."""

    inventory: ArchiveInventory
    schemas: dict[str, DetectedSchema]
    comparison: dict[str, object]


@dataclass(slots=True)
class _ComputedAnalysis:
    """In-memory products created after deterministic sample selection."""

    cleaning: CleaningResult
    time_series: TimeSeriesResult
    features: CarpetFeatureResult
    statistics: AnalysisStatistics


@dataclass(frozen=True, slots=True)
class _SelectedSource:
    """Compatible member metadata and the schema used for sampling."""

    members: tuple[CsvMemberMetadata, ...]
    names: tuple[str, ...]
    schema: DetectedSchema


class AnalysisPipeline:
    """Coordinate one complete CICDDoS2019 analysis run."""

    def __init__(self, settings: AnalysisSettings) -> None:
        settings.validate()
        self._settings = settings

    def _inspect_source(self) -> _InspectedSource:
        """Build read-only ZIP inventory and per-member detected schemas."""
        members = inspect_zip_members(self._settings.archive_path)
        csv_members = inspect_csv_members(
            self._settings.archive_path,
            members,
            self._settings.inspection_rows,
            self._settings.chunk_size,
            self._settings.scan_all_labels,
        )
        inventory = ArchiveInventory(
            archive_path=str(self._settings.archive_path.resolve()),
            archive_size=self._settings.archive_path.stat().st_size,
            members=members,
            csv_members=csv_members,
        )
        schemas = {
            member.name: detect_schema(member.columns) for member in csv_members
        }
        return _InspectedSource(inventory, schemas, compare_schemas(schemas))

    def _select_source(
        self, inspected: _InspectedSource, requested_member: str | None
    ) -> _SelectedSource:
        """Select a requested member or the first demonstrated compatible family."""
        requested = select_csv_members(
            inspected.inventory.csv_members, requested_member
        )
        selected = requested
        if not requested_member:
            compatible_names = set(
                compatible_schema_names(inspected.schemas, requested[0].name)
            )
            selected = tuple(
                member for member in requested if member.name in compatible_names
            )
            omitted = [
                member.name
                for member in requested
                if member.name not in compatible_names
            ]
            if omitted:
                LOGGER.warning(
                    "Omitting incompatible CSV members: %s", ", ".join(omitted)
                )
        if not selected:
            raise NoCsvMemberFoundError("No schema-compatible CSV members remain")
        names = tuple(member.name for member in selected)
        source_schema = inspected.schemas[names[0]]
        if source_schema.timestamp is None:
            raise MissingTimestampColumnError(
                f"Selected CSV schema has no timestamp: {names[0]}"
            )
        return _SelectedSource(selected, names, source_schema)

    def _statistics_options(self) -> StatisticsOptions:
        """Project only settings consumed by statistical services."""
        settings = self._settings
        return StatisticsOptions(
            quasi_constant_ratio=settings.quasi_constant_ratio,
            excessive_missing_ratio=settings.excessive_missing_ratio,
            minimum_coverage_seconds=settings.minimum_coverage_seconds,
            max_correlation_columns=settings.max_correlation_columns,
            top_n=settings.top_n,
            high_destination_count=settings.high_destination_count,
            high_aggregate_flow_count=settings.high_aggregate_flow_count,
            low_mean_flows_per_destination=settings.low_mean_flows_per_destination,
        )

    def _sample(self, selected: _SelectedSource) -> pd.DataFrame:
        """Delegate deterministic sample selection with projected options."""
        options = SamplingOptions(
            strategy=self._settings.sample_strategy,
            sample_size=self._settings.sample_size,
            candidate_factor=self._settings.chronological_candidate_factor,
            chunk_size=self._settings.chunk_size,
            random_state=self._settings.random_state,
        )
        return select_sample(
            self._settings.archive_path,
            selected.members,
            selected.schema,
            options,
        )

    def _compute_analysis(
        self,
        raw_sample: pd.DataFrame,
        inventory: ArchiveInventory,
        sampling_metadata: dict[str, object],
    ) -> _ComputedAnalysis:
        """Delegate cleaning, temporal, feature, and statistical stages."""
        cleaning = CleaningPipeline(
            self._settings.numeric_conversion_min_ratio
        ).clean(raw_sample)
        time_series = build_time_series(
            cleaning.dataframe,
            cleaning.detected_schema,
            self._settings.window_sizes,
        )
        features = build_carpet_bombing_features(
            time_series.dataframe,
            cleaning.detected_schema,
            self._settings.window_sizes,
        )
        context = StatisticsContext(
            raw_sample=raw_sample,
            cleaning=cleaning,
            time_series=time_series,
            carpet_features=features,
            archive_inventory=inventory,
            detected_schema=cleaning.detected_schema,
            sampling_metadata=sampling_metadata,
        )
        statistics = collect_statistics(context, self._statistics_options())
        return _ComputedAnalysis(cleaning, time_series, features, statistics)

    def _write_analysis(
        self,
        raw_sample: pd.DataFrame,
        computed: _ComputedAnalysis,
        inspected: _InspectedSource,
        selected: _SelectedSource,
    ) -> tuple[Path, ...]:
        """Delegate all artifact serialization to the reporting boundary."""
        metadata = build_analysis_metadata(self._settings, selected.names)
        payload = OutputPayload(
            raw_sample=raw_sample,
            cleaning=computed.cleaning,
            time_series=computed.time_series,
            carpet_features=computed.features,
            statistics=computed.statistics,
            archive_inventory=inspected.inventory,
            source_schema=selected.schema,
            schema_comparison=inspected.comparison,
            selected_members=selected.names,
            analysis_metadata=metadata,
        )
        return write_outputs(
            payload, self._settings.output_dir.resolve(), self._settings.outputs
        )

    def run(self, csv_member: str | None = None) -> AnalysisResult:
        """Execute delegated inspection, sampling, analysis, and output stages."""
        LOGGER.info("Inspecting archive %s", self._settings.archive_path)
        inspected = self._inspect_source()
        selected = self._select_source(inspected, csv_member)
        LOGGER.info("Selected CSV members: %s", ", ".join(selected.names))
        raw_sample = self._sample(selected)
        label_column = next(
            (
                str(column)
                for column in raw_sample.columns
                if str(column).strip() == selected.schema.label
            ),
            None,
        )
        sampling_metadata = build_sampling_metadata(
            raw_sample, self._settings, selected.names, label_column
        )
        computed = self._compute_analysis(
            raw_sample, inspected.inventory, sampling_metadata
        )
        output_paths = self._write_analysis(
            raw_sample, computed, inspected, selected
        )
        LOGGER.info(
            "Analysis complete: %s",
            computed.statistics.relevance_assessment.status.value,
        )
        LOGGER.info("Artifacts written to %s", self._settings.output_dir.resolve())
        return AnalysisResult(
            statistics=computed.statistics, output_paths=output_paths
        )
