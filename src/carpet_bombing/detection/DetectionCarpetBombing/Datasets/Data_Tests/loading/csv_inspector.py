"""Bounded schema/type inspection and optional exact label scans for CSV members."""

from collections import Counter
import logging
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from ..domain.archive import ArchiveMember, CsvMemberMetadata
from ..domain.errors import NoCsvMemberFoundError
from ..schema.detector import detect_schema
from .csv_format_detector import detect_delimiter, detect_encoding

LOGGER = logging.getLogger(__name__)


def _read_preview(
    archive: ZipFile,
    member_name: str,
    inspection_rows: int,
) -> tuple[pd.DataFrame, str, str]:
    """Return a bounded DataFrame preview and detected text format."""
    with archive.open(member_name) as stream:
        raw_prefix = stream.read(256 * 1024)
    encoding = detect_encoding(raw_prefix)
    delimiter = detect_delimiter(raw_prefix, encoding)
    with archive.open(member_name) as stream:
        preview = pd.read_csv(
            stream,
            sep=delimiter,
            encoding=encoding,
            nrows=inspection_rows,
            low_memory=False,
            on_bad_lines="warn",
        )
    if not len(preview.columns):
        raise ValueError(f"CSV member {member_name} has no columns")
    return preview, encoding, delimiter


def _scan_label_counts(
    archive: ZipFile,
    member_name: str,
    label_name: str,
    encoding: str,
    delimiter: str,
    chunk_size: int,
) -> tuple[int, dict[str, int]]:
    """Return exact row and label counts while loading one column per chunk."""
    label_counts: Counter[str] = Counter()
    row_count = 0
    with archive.open(member_name) as stream:
        chunks = pd.read_csv(
            stream,
            sep=delimiter,
            encoding=encoding,
            usecols=lambda column: str(column).strip() == label_name,
            chunksize=chunk_size,
            on_bad_lines="warn",
        )
        for chunk in chunks:
            label_column = chunk.columns[0]
            labels = chunk[label_column].astype("string").str.strip().fillna("<MISSING>")
            label_counts.update(
                {str(label): int(count) for label, count in labels.value_counts().items()}
            )
            row_count += len(chunk)
    return row_count, dict(sorted(label_counts.items()))


def _inspect_member(
    archive: ZipFile,
    member: ArchiveMember,
    inspection_rows: int,
    chunk_size: int,
    scan_all_labels: bool,
) -> CsvMemberMetadata:
    """Return bounded type/schema metadata and configured label counts."""
    preview, encoding, delimiter = _read_preview(
        archive, member.name, inspection_rows
    )
    detected_schema = detect_schema(preview.columns)
    row_count: int | None = None
    label_counts: dict[str, int] = {}
    if detected_schema.label and scan_all_labels:
        row_count, label_counts = _scan_label_counts(
            archive,
            member.name,
            detected_schema.label,
            encoding,
            delimiter,
            chunk_size,
        )
    elif detected_schema.label:
        label_column = next(
            column
            for column in preview.columns
            if str(column).strip() == detected_schema.label
        )
        label_counts = {
            str(label): int(count)
            for label, count in preview[label_column]
            .astype("string")
            .str.strip()
            .value_counts()
            .items()
        }
    return CsvMemberMetadata(
        name=member.name,
        uncompressed_size=member.uncompressed_size,
        compressed_size=member.compressed_size,
        encoding=encoding,
        delimiter=delimiter,
        columns=tuple(str(column) for column in preview.columns),
        sample_dtypes={
            str(column).strip(): str(dtype)
            for column, dtype in preview.dtypes.items()
        },
        inspected_rows=len(preview),
        row_count=row_count,
        label_counts=label_counts,
    )


def inspect_csv_members(
    archive_path: Path,
    members: tuple[ArchiveMember, ...],
    inspection_rows: int,
    chunk_size: int,
    scan_all_labels: bool,
) -> tuple[CsvMemberMetadata, ...]:
    """Inspect every usable CSV member directly in the read-only archive."""
    usable_members = tuple(member for member in members if not member.ignored_reason)
    if not usable_members:
        raise NoCsvMemberFoundError(f"No usable CSV member found in {archive_path}")
    inspected: list[CsvMemberMetadata] = []
    with ZipFile(archive_path, mode="r") as archive:
        for member in usable_members:
            metadata = _inspect_member(
                archive,
                member,
                inspection_rows,
                chunk_size,
                scan_all_labels,
            )
            inspected.append(metadata)
            LOGGER.info(
                "Inspected %s: %d columns, %s rows counted",
                metadata.name,
                metadata.column_count,
                metadata.row_count if metadata.row_count is not None else "not",
            )
    return tuple(inspected)
