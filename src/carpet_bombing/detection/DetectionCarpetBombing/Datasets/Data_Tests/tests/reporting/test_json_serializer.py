"""Unit tests for strict JSON conversion and writing."""

import json
from pathlib import Path

import numpy as np

from ...reporting.json_serializer import write_json


def test_json_writer_converts_numpy_and_non_finite_values(tmp_path: Path) -> None:
    """Scientific scalar types serialize as strict valid JSON values."""
    output_path = tmp_path / "result.json"
    write_json(output_path, {"value": np.int64(2), "missing": np.nan})
    assert json.loads(output_path.read_text(encoding="utf-8")) == {
        "value": 2,
        "missing": None,
    }
