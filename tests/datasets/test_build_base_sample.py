from pathlib import Path

import pandas as pd

from carpet_bombing.datasets.build_base_sample import build_balanced_sample


def write_csv(path: Path, labels: list[str], offset: int) -> None:
    frame = pd.DataFrame(
        {
            "Unnamed: 0": range(offset, offset + len(labels)),
            " Source IP": [f"192.0.2.{index + 1}" for index in range(len(labels))],
            " Destination IP": ["198.51.100.10"] * len(labels),
            " Flow Duration": range(offset, offset + len(labels)),
            " Label": labels,
        }
    )
    frame.to_csv(path, index=False)


def test_builds_reproducible_balanced_sample(tmp_path):
    input_dir = tmp_path / "raw"
    input_dir.mkdir()
    write_csv(input_dir / "first.csv", ["BENIGN"] * 7 + ["UDP"] * 3, 0)
    write_csv(input_dir / "second.csv", ["BENIGN"] * 3 + ["UDP"] * 7, 10)

    first_output = tmp_path / "first_output.csv"
    second_output = tmp_path / "second_output.csv"
    first = build_balanced_sample(
        input_dir,
        first_output,
        benign_count=5,
        attack_count=5,
        attack_label="UDP",
        chunksize=4,
        random_seed=7,
    )
    second = build_balanced_sample(
        input_dir,
        second_output,
        benign_count=5,
        attack_count=5,
        attack_label="UDP",
        chunksize=4,
        random_seed=7,
    )

    assert first["binary_label"].value_counts().to_dict() == {
        "BENIGN": 5,
        "ATTACK": 5,
    }
    assert "source_file" in first.columns
    assert "Unnamed: 0" not in first.columns
    pd.testing.assert_frame_equal(first, second)

