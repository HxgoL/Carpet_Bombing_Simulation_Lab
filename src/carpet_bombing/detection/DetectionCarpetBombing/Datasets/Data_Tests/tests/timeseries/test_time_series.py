"""Tests for chronological sorting, group-safe deltas, and explicit windows."""

import pandas as pd

from ...cleaning.pipeline import CleaningPipeline
from ...timeseries.builder import build_time_series


def test_deltas_never_cross_source_or_destination_groups(
    flow_frame: pd.DataFrame,
) -> None:
    """Every source and destination group starts with an undefined delta."""
    raw_sample = flow_frame.iloc[[3, 0, 4, 1, 5, 2]].copy()
    raw_sample["__source_file"] = "fixture.csv"
    raw_sample["__source_row"] = range(2, 8)
    cleaning = CleaningPipeline().clean(raw_sample)
    time_series = build_time_series(
        cleaning.dataframe, cleaning.detected_schema, ("1s", "10s", "1min")
    )
    assert time_series.dataframe.index.is_monotonic_increasing
    for group_name, source_column in (
        ("source", cleaning.detected_schema.source_ip),
        ("destination", cleaning.detected_schema.destination_ip),
    ):
        delta_column = time_series.delta_columns[group_name]
        for _, flows in time_series.dataframe.groupby(source_column):
            assert pd.isna(flows.iloc[0][delta_column])
    one_second = time_series.window_statistics.query("window_size == '1s'")
    assert one_second.iloc[0]["unique_destination_ips"] == 2
