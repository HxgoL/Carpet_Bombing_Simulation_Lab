import pandas as pd

from carpet_bombing.datasets.aggregate_window_features import aggregate_windows


def test_aggregates_fanout_and_window_labels():
    frame = pd.DataFrame(
        {
            " Source IP": ["s1", "s2", "s1", "s2", "s3"],
            " Destination IP": ["d1", "d1", "d1", "d2", "d3"],
            " Protocol": [6, 17, 17, 17, 17],
            " Timestamp": [
                "2020-01-01 00:00:01",
                "2020-01-01 00:00:20",
                "2020-01-01 00:01:01",
                "2020-01-01 00:01:20",
                "2020-01-01 00:01:30",
            ],
            " Total Fwd Packets": [1, 2, 3, 4, 5],
            " Total Backward Packets": [1, 1, 1, 1, 1],
            "Total Length of Fwd Packets": [10, 20, 30, 40, 50],
            " Total Length of Bwd Packets": [5, 5, 5, 5, 5],
            "is_carpet_bombing": [0, 0, 1, 1, 1],
        }
    )

    result = aggregate_windows(frame, window_seconds=60)

    assert len(result) == 2
    assert result["scenario_label"].tolist() == ["BENIGN", "CARPET_BOMBING"]
    assert result["flow_count"].tolist() == [2, 3]
    assert result["unique_destination_count"].tolist() == [1, 3]
    assert result["new_destination_count"].tolist() == [1, 2]
    assert result["removed_destination_count"].tolist() == [0, 0]
    assert result["udp_flow_count"].tolist() == [1, 3]
    assert result["packet_count"].tolist() == [5.0, 15.0]

