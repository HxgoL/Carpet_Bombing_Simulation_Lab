"""Bounded earliest-window selection from compatible CSV member prefixes."""

from collections.abc import Sequence
from zipfile import ZipFile

import pandas as pd

from ..domain.archive import CsvMemberMetadata
from ..domain.errors import MissingTimestampColumnError
from ..domain.schema import DetectedSchema
from ..loading.csv_chunk_reader import read_member_prefix


def select_chronological_window(
    archive: ZipFile,
    members: Sequence[CsvMemberMetadata],
    detected_schema: DetectedSchema,
    sample_size: int,
    candidate_factor: int,
) -> pd.DataFrame:
    """Return the earliest stable window from bounded member prefixes."""
    if detected_schema.timestamp is None:
        raise MissingTimestampColumnError(
            "No timestamp column detected for chronological sampling"
        )
    row_limit = max(sample_size, sample_size * candidate_factor)
    prefixes = [
        read_member_prefix(archive, member, row_limit) for member in members
    ]
    candidates = pd.concat(prefixes, ignore_index=True, sort=False)
    timestamp_column = next(
        column
        for column in candidates.columns
        if str(column).strip() == detected_schema.timestamp
    )
    candidates["__sampling_timestamp"] = pd.to_datetime(
        candidates[timestamp_column], errors="coerce", format="mixed"
    )
    ordered = candidates.sort_values(
        ["__sampling_timestamp", "__source_file", "__source_row"],
        kind="mergesort",
        na_position="last",
    )
    return ordered.head(sample_size).drop(columns="__sampling_timestamp").reset_index(
        drop=True
    )
