"""Unit tests for read-only ZIP validation and member inventory."""

from pathlib import Path

import pandas as pd
import pytest

from ...archive.zip_inventory import inspect_zip_members
from ...domain.errors import InvalidDatasetArchiveError


def test_inventory_classifies_csv_and_ignored_members(
    archive_factory, flow_frame: pd.DataFrame
) -> None:
    """Directories, locks, and non-CSV members receive explicit reasons."""
    archive_path = archive_factory({"data/a.csv": flow_frame})
    members = inspect_zip_members(archive_path)
    assert [member.name for member in members if not member.ignored_reason] == [
        "data/a.csv"
    ]
    assert len([member for member in members if member.ignored_reason]) == 2


def test_invalid_archive_is_rejected(tmp_path: Path) -> None:
    """Non-ZIP bytes produce a specific blocking archive error."""
    invalid_archive = tmp_path / "invalid.zip"
    invalid_archive.write_bytes(b"not a zip")
    with pytest.raises(InvalidDatasetArchiveError, match="valid ZIP"):
        inspect_zip_members(invalid_archive)
