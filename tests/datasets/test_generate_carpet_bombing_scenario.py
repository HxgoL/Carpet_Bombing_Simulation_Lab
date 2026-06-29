import pandas as pd

from carpet_bombing.datasets.generate_carpet_bombing_scenario import generate_scenario


def test_generates_rotating_carpet_bombing_scenario():
    frame = pd.DataFrame(
        {
            "Flow ID": [f"flow-{index}" for index in range(12)],
            " Source IP": ["172.16.0.5"] * 12,
            " Source Port": range(1000, 1012),
            " Destination IP": ["192.168.50.4"] * 12,
            " Destination Port": [80] * 12,
            " Protocol": [17] * 12,
            " Timestamp": ["2018-11-03 10:00:00"] * 12,
            " Label": ["BENIGN"] * 4 + ["UDP"] * 8,
            "binary_label": ["BENIGN"] * 4 + ["ATTACK"] * 8,
        }
    )

    scenario = generate_scenario(
        frame,
        scenario_start="2020-01-01 00:00:00",
        duration_seconds=120,
        attack_start_seconds=20,
        attack_end_seconds=100,
        victim_prefix="10.20.1.0/28",
        victims_per_rotation=2,
        benign_server_count=2,
        rotation_seconds=20,
        attacker_prefix="198.51.100.0/29",
        attacker_count=4,
        window_seconds=10,
        random_seed=3,
    )

    attack = scenario[scenario["is_carpet_bombing"] == 1]
    benign = scenario[scenario["is_carpet_bombing"] == 0]

    assert len(attack) == 8
    assert len(benign) == 4
    assert set(attack["scenario_label"]) == {"CARPET_BOMBING"}
    assert attack[" Destination IP"].str.startswith("10.20.1.").all()
    assert attack[" Source IP"].str.startswith("198.51.100.").all()
    assert attack["victim_rotation_id"].between(0, 3).all()
    assert benign[" Source IP"].eq("172.16.0.5").all()
    assert set(benign[" Destination IP"]) <= {"10.20.1.13", "10.20.1.14"}
    assert scenario["original_destination_ip"].eq("192.168.50.4").all()
    assert scenario[" Timestamp"].is_monotonic_increasing
