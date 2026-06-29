import pandas as pd

from carpet_bombing.datasets.build_multi_scenario_dataset import (
    build_multi_scenario_features,
    stratified_flow_split,
)


def make_base_frame(rows_per_class: int = 40) -> pd.DataFrame:
    labels = ["BENIGN"] * rows_per_class + ["ATTACK"] * rows_per_class
    return pd.DataFrame(
        {
            "Flow ID": [f"flow-{index}" for index in range(len(labels))],
            " Source IP": [f"192.0.2.{index % 200 + 1}" for index in range(len(labels))],
            " Source Port": range(10_000, 10_000 + len(labels)),
            " Destination IP": ["192.168.50.4"] * len(labels),
            " Destination Port": [80] * len(labels),
            " Protocol": [6] * rows_per_class + [17] * rows_per_class,
            " Timestamp": ["2018-11-03 10:00:00"] * len(labels),
            " Total Fwd Packets": [2] * len(labels),
            " Total Backward Packets": [1] * len(labels),
            "Total Length of Fwd Packets": [100] * len(labels),
            " Total Length of Bwd Packets": [50] * len(labels),
            "binary_label": labels,
        }
    )


def test_stratified_split_is_balanced_and_disjoint():
    splits = stratified_flow_split(make_base_frame(), random_seed=5)

    assert {name: len(split) for name, split in splits.items()} == {
        "train": 56,
        "validation": 12,
        "test": 12,
    }
    ids = {name: set(split["source_row_id"]) for name, split in splits.items()}
    assert ids["train"].isdisjoint(ids["validation"])
    assert ids["train"].isdisjoint(ids["test"])
    assert ids["validation"].isdisjoint(ids["test"])
    for split in splits.values():
        assert split["binary_label"].value_counts().nunique() == 1


def test_builds_scenarios_for_each_split():
    features = build_multi_scenario_features(
        make_base_frame(),
        scenario_counts={"train": 1, "validation": 1, "test": 1},
        benign_flows_per_scenario=4,
        window_seconds=60,
        random_seed=9,
    )

    assert features["scenario_id"].nunique() == 3
    assert set(features["dataset_split"]) == {"train", "validation", "test"}
    assert set(features["scenario_label"]) == {"BENIGN", "CARPET_BOMBING"}
    assert features.groupby("scenario_id").size().eq(60).all()

