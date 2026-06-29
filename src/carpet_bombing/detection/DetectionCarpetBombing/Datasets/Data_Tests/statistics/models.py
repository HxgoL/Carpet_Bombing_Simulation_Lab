"""Typed inputs, limits, and aggregate output for statistical calculation."""

from dataclasses import asdict, dataclass

import pandas as pd

from ..cleaning.result import CleaningResult
from ..domain.archive import ArchiveInventory
from ..domain.assessment import RelevanceAssessment
from ..domain.schema import DetectedSchema
from ..features.result import CarpetFeatureResult
from ..timeseries.result import TimeSeriesResult


@dataclass(frozen=True, slots=True)
class StatisticsOptions:
    """Only limits and exploratory thresholds consumed by statistics modules."""

    quasi_constant_ratio: float
    excessive_missing_ratio: float
    minimum_coverage_seconds: float
    max_correlation_columns: int
    top_n: int
    high_destination_count: int
    high_aggregate_flow_count: int
    low_mean_flows_per_destination: float


@dataclass(slots=True)
class StatisticsContext:
    """Data products needed by the statistics collector, grouped explicitly."""

    raw_sample: pd.DataFrame
    cleaning: CleaningResult
    time_series: TimeSeriesResult
    carpet_features: CarpetFeatureResult
    archive_inventory: ArchiveInventory
    detected_schema: DetectedSchema
    sampling_metadata: dict[str, object]


@dataclass(slots=True)
class AnalysisStatistics:
    """Stable top-level statistical sections written to JSON and Markdown."""

    source_files: list[str]
    rows_per_file_in_sample: dict[str, int]
    sampling: dict[str, object]
    general: dict[str, object]
    temporal: dict[str, object]
    network: dict[str, object]
    labels: dict[str, object]
    carpet_bombing: dict[str, object]
    relevance_assessment: RelevanceAssessment

    def as_dict(self) -> dict[str, object]:
        """Return the backward-compatible structured statistics mapping."""
        values = asdict(self)
        values["relevance_assessment"]["status"] = self.relevance_assessment.status.value
        return values
