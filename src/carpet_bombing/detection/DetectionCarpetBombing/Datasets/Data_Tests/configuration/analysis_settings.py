"""Immutable runtime settings and repository-relative default paths.

The module validates user values but does not import or execute pipelines.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

from ..domain.status import SamplingStrategy
from .output_names import OutputNames


def _find_project_root(start: Path) -> Path:
    """Return the nearest parent containing ``pyproject.toml``."""
    current = start if start.is_dir() else start.parent
    for candidate in (current, *current.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    raise RuntimeError(f"Unable to locate project root from {start}")


MODULE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = _find_project_root(MODULE_DIR)
DEFAULT_ARCHIVE_PATH = (
    PROJECT_ROOT.parent / "DataSets" / "CICDDoS2019" / "CSV-03-11.zip"
)


@dataclass(frozen=True, slots=True)
class AnalysisSettings:
    """Settings consumed by the application orchestrator."""

    archive_path: Path = DEFAULT_ARCHIVE_PATH
    output_dir: Path = MODULE_DIR / "outputs"
    sample_size: int = 1_000
    sample_strategy: SamplingStrategy = SamplingStrategy.CHRONOLOGICAL_WINDOW
    random_state: int = 42
    window_sizes: tuple[str, ...] = ("1s", "10s", "1min")
    chunk_size: int = 100_000
    inspection_rows: int = 1_000
    chronological_candidate_factor: int = 2
    numeric_conversion_min_ratio: float = 0.90
    quasi_constant_ratio: float = 0.99
    excessive_missing_ratio: float = 0.50
    minimum_coverage_seconds: float = 10.0
    max_correlation_columns: int = 20
    top_n: int = 10
    high_destination_count: int = 10
    high_aggregate_flow_count: int = 100
    low_mean_flows_per_destination: float = 10.0
    scan_all_labels: bool = True
    outputs: OutputNames = field(default_factory=OutputNames)

    def validate(self) -> None:
        """Raise ``ValueError`` for invalid limits or time-window values."""
        if self.sample_size <= 0:
            raise ValueError("sample_size must be greater than zero")
        if self.chunk_size <= 0 or self.inspection_rows <= 0:
            raise ValueError("chunk_size and inspection_rows must be greater than zero")
        if not 0.0 <= self.quasi_constant_ratio <= 1.0:
            raise ValueError("quasi_constant_ratio must be between 0 and 1")
        if any(not window.strip() for window in self.window_sizes):
            raise ValueError("window sizes cannot be empty")

    def with_overrides(
        self,
        *,
        archive_path: Path | None = None,
        output_dir: Path | None = None,
        sample_size: int | None = None,
        sample_strategy: str | SamplingStrategy | None = None,
        random_state: int | None = None,
        window_sizes: tuple[str, ...] | None = None,
    ) -> "AnalysisSettings":
        """Return a validated copy containing explicit CLI overrides."""
        strategy = (
            SamplingStrategy(sample_strategy)
            if sample_strategy is not None
            else self.sample_strategy
        )
        updated = replace(
            self,
            archive_path=archive_path or self.archive_path,
            output_dir=output_dir or self.output_dir,
            sample_size=sample_size if sample_size is not None else self.sample_size,
            sample_strategy=strategy,
            random_state=random_state if random_state is not None else self.random_state,
            window_sizes=window_sizes or self.window_sizes,
        )
        updated.validate()
        return updated
