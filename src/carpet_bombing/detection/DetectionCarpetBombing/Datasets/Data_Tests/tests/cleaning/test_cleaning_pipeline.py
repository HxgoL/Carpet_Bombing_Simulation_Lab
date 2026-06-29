"""Unit/integration tests for independent cleaning steps and audit output."""

import numpy as np
import pandas as pd

from ...cleaning.pipeline import CleaningPipeline


def _with_provenance(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Return a copy carrying stable loader provenance columns."""
    enriched = dataframe.copy()
    enriched["__source_file"] = "fixture.csv"
    enriched["__source_row"] = range(2, len(enriched) + 2)
    return enriched


def test_cleaning_converts_and_audits_columns(flow_frame: pd.DataFrame) -> None:
    """Infinity, duplicates, empty/constant/duplicate columns are fully audited."""
    raw_sample = flow_frame.iloc[:3].copy()
    raw_sample["Empty"] = np.nan
    raw_sample["Constant"] = 7
    raw_sample["Metric"] = [101, 202, 303]
    raw_sample["Metric Copy"] = raw_sample["Metric"]
    raw_sample = pd.concat([raw_sample, raw_sample.iloc[[0]]], ignore_index=True)
    cleaning = CleaningPipeline().clean(_with_provenance(raw_sample))
    assert pd.api.types.is_datetime64_any_dtype(cleaning.dataframe["Timestamp"])
    assert pd.api.types.is_numeric_dtype(cleaning.dataframe["Flow Bytes/s"])
    assert cleaning.filtered_rows.infinite_values_replaced == 2
    assert cleaning.filtered_rows.by_reason["exact_duplicate"] == 1
    reasons = {column.name.strip(): column.reason for column in cleaning.removed_columns}
    assert reasons["Empty"] == "entirely_empty"
    assert reasons["Constant"] == "constant_in_sample"
    assert reasons["Metric Copy"] == "strict_duplicate_of:Metric"
    assert {"Label", "Source IP"}.issubset(cleaning.dataframe.columns)


def test_network_validation_counts_each_reason_once(flow_frame: pd.DataFrame) -> None:
    """Ordered filtering assigns each invalid row to its first matching rule."""
    raw_sample = flow_frame.copy()
    raw_sample.loc[0, " Timestamp"] = "bad-time"
    raw_sample.loc[1, " Source Port"] = 70000
    raw_sample.loc[2, " Flow Duration"] = -1
    raw_sample.loc[3, " Total Fwd Packets"] = -1
    raw_sample.loc[4, " Source IP"] = "not-an-ip"
    raw_sample.loc[5, " Destination IP"] = ""
    cleaning = CleaningPipeline().clean(_with_provenance(raw_sample))
    assert cleaning.dataframe.empty
    for reason in (
        "invalid_timestamp",
        "invalid_port",
        "negative_duration",
        "negative_counter",
        "invalid_source_ip",
        "invalid_destination_ip",
    ):
        assert cleaning.filtered_rows.by_reason[reason] == 1
