"""Shared synthetic flow and ZIP fixtures for isolated package tests."""

from collections.abc import Callable
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
import pytest


@pytest.fixture
def flow_frame() -> pd.DataFrame:
    """Return six flows containing two sources, destinations, and labels."""
    return pd.DataFrame(
        {
            "Flow ID": ["f1", "f2", "f3", "f4", "f5", "f6"],
            " Source IP": ["10.0.0.1", "10.0.0.1", "10.0.0.2"] * 2,
            " Source Port": [1000, 1001, 1002, 1003, 1004, 1005],
            " Destination IP": ["10.0.1.1", "10.0.1.2", "10.0.1.1"] * 2,
            " Destination Port": [80, 443, 53, 80, 443, 53],
            " Protocol": [6, 6, 17, 6, 6, 17],
            " Timestamp": [
                "2018-11-03 09:00:00.000001",
                "2018-11-03 09:00:00.100001",
                "2018-11-03 09:00:00.200001",
                "2018-11-03 09:00:01.000001",
                "2018-11-03 09:00:01.100001",
                "2018-11-03 09:00:01.200001",
            ],
            " Flow Duration": [10, 20, 30, 40, 50, 60],
            " Total Fwd Packets": [1, 2, 3, 4, 5, 6],
            " Total Backward Packets": [1, 1, 1, 1, 1, 1],
            "Total Length of Fwd Packets": [10, 20, 30, 40, 50, 60],
            " Total Length of Bwd Packets": [5, 5, 5, 5, 5, 5],
            "Flow Bytes/s": ["Infinity", "10", "20", "30", "40", "50"],
            " Flow Packets/s": [2, 3, 4, 5, 6, 7],
            " Label": ["BENIGN", "UDP", "UDP", "BENIGN", "UDP", "UDP"],
        }
    )


@pytest.fixture
def archive_factory(tmp_path: Path) -> Callable[[dict[str, pd.DataFrame]], Path]:
    """Return a factory writing supplied DataFrames as CSV ZIP members."""

    def create(frames: dict[str, pd.DataFrame]) -> Path:
        archive_path = tmp_path / "flows.zip"
        with ZipFile(archive_path, "w") as archive:
            for name, dataframe in frames.items():
                archive.writestr(name, dataframe.to_csv(index=False).encode("utf-8"))
            archive.writestr("data/.~lock.test.csv#", b"ignored")
            archive.writestr("README.txt", b"ignored")
        return archive_path

    return create
