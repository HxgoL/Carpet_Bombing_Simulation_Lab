"""Unit/integration tests for deterministic bounded sample strategies."""

import pandas as pd
import pytest

from ...archive.zip_inventory import inspect_zip_members
from ...domain.status import SamplingStrategy
from ...loading.csv_inspector import inspect_csv_members
from ...sampling.options import SamplingOptions
from ...sampling.selector import select_sample
from ...schema.detector import detect_schema


@pytest.mark.parametrize("strategy", list(SamplingStrategy))
def test_sampling_is_reproducible_and_returns_all_available_rows(
    archive_factory, flow_frame: pd.DataFrame, strategy: SamplingStrategy
) -> None:
    """Both strategies produce identical repeated results below the row limit."""
    archive_path = archive_factory(
        {"data/a.csv": flow_frame, "data/b.csv": flow_frame}
    )
    members = inspect_csv_members(
        archive_path, inspect_zip_members(archive_path), 3, 2, True
    )
    schema = detect_schema(members[0].columns)
    options = SamplingOptions(strategy, 1000, 2, 2, 42)
    first = select_sample(archive_path, members, schema, options)
    second = select_sample(archive_path, members, schema, options)
    pd.testing.assert_frame_equal(first, second)
    assert len(first) == 12
