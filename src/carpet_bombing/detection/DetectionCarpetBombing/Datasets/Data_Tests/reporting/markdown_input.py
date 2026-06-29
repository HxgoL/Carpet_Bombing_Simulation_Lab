"""Typed, precomputed values consumed by Markdown report rendering."""

from dataclasses import dataclass
from pathlib import Path
from collections.abc import Mapping, Sequence


@dataclass(frozen=True, slots=True)
class MarkdownReportInput:
    """All report values with no permission to recalculate metrics."""

    archive_path: Path
    inventory: Mapping[str, object]
    selected_members: Sequence[str]
    schema_mapping: Mapping[str, object]
    statistics: Mapping[str, object]
    removed_columns: Sequence[Mapping[str, object]]
    filtered_rows: Mapping[str, object]
    random_state: int
