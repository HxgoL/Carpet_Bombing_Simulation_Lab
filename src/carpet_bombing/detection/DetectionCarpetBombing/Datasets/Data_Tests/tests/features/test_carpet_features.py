"""Unit tests for fan-out, fan-in, concentration, entropy, and availability."""

import pandas as pd
import pytest

from ...cleaning.pipeline import CleaningPipeline
from ...features.builder import build_carpet_bombing_features
from ...schema.detector import detect_schema
from ...timeseries.builder import build_time_series


def test_dispersion_feature_formulas(flow_frame: pd.DataFrame) -> None:
    """Controlled destination counts produce known fan and entropy values."""
    raw_sample = flow_frame.iloc[:3].copy()
    raw_sample["__source_file"] = "fixture.csv"
    raw_sample["__source_row"] = range(2, 5)
    cleaning = CleaningPipeline().clean(raw_sample)
    time_series = build_time_series(
        cleaning.dataframe, cleaning.detected_schema, ("1s",)
    )
    features = build_carpet_bombing_features(
        time_series.dataframe, cleaning.detected_schema, ("1s",)
    )
    first_window = features.dataframe.iloc[0]
    assert first_window["unique_destination_ips"] == 2
    assert first_window["source_to_destination_fanout"] == pytest.approx(1.5)
    assert first_window["destination_to_source_fanin"] == pytest.approx(1.5)
    assert first_window["top_destination_share"] == pytest.approx(2 / 3)
    assert first_window["destination_distribution_entropy"] == pytest.approx(
        0.918295834, rel=1e-6
    )


def test_missing_source_column_is_declared(flow_frame: pd.DataFrame) -> None:
    """Unsupported source metrics are reported rather than fabricated."""
    reduced = flow_frame.drop(columns=" Source IP").copy()
    reduced.columns = [str(column).strip() for column in reduced.columns]
    reduced["Timestamp"] = pd.to_datetime(reduced["Timestamp"])
    detected_schema = detect_schema(reduced.columns)
    features = build_carpet_bombing_features(reduced, detected_schema, ("1s",))
    assert "source_metrics" in features.unavailable_metrics
