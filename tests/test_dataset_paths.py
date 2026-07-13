from pathlib import Path

import pytest

from carpet_bombing.datasets.pcap_to_packet_csv import build_arg_parser
from carpet_bombing.simulations.simulation_v5_3.traffic_generator.dataset_injection.infrastructure.config.yaml_config_loader import (
    load_injection_config,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def test_pcap_inputs_are_explicit() -> None:
    parser = build_arg_parser()

    with pytest.raises(SystemExit):
        parser.parse_args([])


def test_default_injection_dataset_is_inside_simulation_directory() -> None:
    config_path = (
        REPOSITORY_ROOT
        / "src/carpet_bombing/simulations/simulation_v5_3/config/dataset_injection.yaml"
    )

    config = load_injection_config(config_path)

    expected_path = config_path.parent / "../datasets/Portmap.csv"
    assert config.dataset.path == expected_path
