"""Typed application-level result returned to the CLI or programmatic caller."""

from dataclasses import dataclass
from pathlib import Path

from ..statistics.models import AnalysisStatistics


@dataclass(frozen=True, slots=True)
class AnalysisResult:
    """Final statistics and paths of artifacts created by one successful run."""

    statistics: AnalysisStatistics
    output_paths: tuple[Path, ...]
