"""Domain models describing ZIP members and inspected CSV files.

The models contain metadata only. They do not open archives, parse CSV files,
serialize reports, or depend on pandas.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ArchiveMember:
    """Technical metadata read from one ZIP central-directory entry."""

    name: str
    is_directory: bool
    uncompressed_size: int
    compressed_size: int
    crc: int
    ignored_reason: str | None = None


@dataclass(frozen=True, slots=True)
class CsvMemberMetadata:
    """Bounded inspection metadata for one usable CSV member."""

    name: str
    uncompressed_size: int
    compressed_size: int
    encoding: str
    delimiter: str
    columns: tuple[str, ...]
    sample_dtypes: dict[str, str]
    inspected_rows: int
    row_count: int | None
    label_counts: dict[str, int]
    malformed_rows_observed: int = 0

    @property
    def column_count(self) -> int:
        """Return the number of inspected header columns."""
        return len(self.columns)


@dataclass(frozen=True, slots=True)
class ArchiveInventory:
    """Complete source archive inventory and inspected usable CSV members."""

    archive_path: str
    archive_size: int
    members: tuple[ArchiveMember, ...]
    csv_members: tuple[CsvMemberMetadata, ...] = field(default_factory=tuple)

    @property
    def ignored_members(self) -> tuple[ArchiveMember, ...]:
        """Return members excluded from CSV inspection with explicit reasons."""
        return tuple(member for member in self.members if member.ignored_reason)
