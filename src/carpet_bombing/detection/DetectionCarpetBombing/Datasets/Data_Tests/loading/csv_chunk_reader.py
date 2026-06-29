"""Bounded pandas reads of CSV members directly from a ZIP archive."""

from collections.abc import Iterator
from zipfile import ZipFile

import pandas as pd

from ..domain.archive import CsvMemberMetadata


def read_member_prefix(
    archive: ZipFile,
    metadata: CsvMemberMetadata,
    row_limit: int,
) -> pd.DataFrame:
    """Return a copied member prefix with source-file and source-row provenance."""
    with archive.open(metadata.name) as stream:
        frame = pd.read_csv(
            stream,
            sep=metadata.delimiter,
            encoding=metadata.encoding,
            nrows=row_limit,
            low_memory=False,
            on_bad_lines="warn",
        )
    frame["__source_file"] = metadata.name
    frame["__source_row"] = range(2, len(frame) + 2)
    return frame


def iter_member_chunks(
    archive: ZipFile,
    metadata: CsvMemberMetadata,
    chunk_size: int,
) -> Iterator[pd.DataFrame]:
    """Yield copied CSV chunks with stable source provenance columns."""
    source_offset = 0
    with archive.open(metadata.name) as stream:
        chunks = pd.read_csv(
            stream,
            sep=metadata.delimiter,
            encoding=metadata.encoding,
            chunksize=chunk_size,
            low_memory=False,
            on_bad_lines="warn",
        )
        for chunk in chunks:
            chunk["__source_file"] = metadata.name
            chunk["__source_row"] = range(
                source_offset + 2, source_offset + len(chunk) + 2
            )
            source_offset += len(chunk)
            yield chunk
