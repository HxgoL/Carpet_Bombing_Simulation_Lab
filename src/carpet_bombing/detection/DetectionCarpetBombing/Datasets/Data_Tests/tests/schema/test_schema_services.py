"""Unit tests for normalization, semantic detection, and comparison."""

import pandas as pd

from ...schema.comparator import compare_schemas
from ...schema.detector import detect_schema
from ...schema.normalizer import normalize_column_key


def test_schema_detection_uses_actual_stripped_names(flow_frame: pd.DataFrame) -> None:
    """Spaces and punctuation do not prevent semantic network matching."""
    detected = detect_schema(flow_frame.columns)
    assert detected.timestamp == "Timestamp"
    assert detected.source_ip == "Source IP"
    assert detected.destination_port == "Destination Port"
    assert normalize_column_key(" Flow Bytes/s ") == "flowbytess"


def test_identical_schemas_are_compatible(flow_frame: pd.DataFrame) -> None:
    """Equivalent headers produce no missing or extra columns."""
    detected = detect_schema(flow_frame.columns)
    comparison = compare_schemas({"a": detected, "b": detected})
    assert comparison["compatible"] is True
