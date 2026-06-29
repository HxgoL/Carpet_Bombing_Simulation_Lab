"""Integration test for bounded CSV member inspection inside a ZIP."""

import pandas as pd

from ...archive.zip_inventory import inspect_zip_members
from ...loading.csv_inspector import inspect_csv_members


def test_csv_inspection_detects_types_and_exact_labels(
    archive_factory, flow_frame: pd.DataFrame
) -> None:
    """Inspection counts all labels while loading one column per chunk."""
    archive_path = archive_factory({"data/a.csv": flow_frame})
    members = inspect_zip_members(archive_path)
    metadata = inspect_csv_members(archive_path, members, 3, 2, True)
    assert metadata[0].column_count == len(flow_frame.columns)
    assert metadata[0].row_count == 6
    assert metadata[0].label_counts == {"BENIGN": 2, "UDP": 4}
