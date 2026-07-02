"""Tests unitaires du service de trafic."""

import sys

import pytest

from carpet_bombing.simulations.simulation_v5_3.application.traffic_service import (
    TrafficService,
)
from carpet_bombing.simulations.simulation_v5_3.config.factory import (
    build_simulation_config,
)
from tests.simulation_v5_3.fakes.fakes import FakeProcessRunner


@pytest.mark.unit
def test_mininet_victims_use_current_python_executable() -> None:
    """Vérifie que les hôtes Mininet utilisent l'environnement courant."""

    config = build_simulation_config(backend="mininet")
    runner = FakeProcessRunner()
    service = TrafficService(config, runner)

    service.start_receivers()

    assert runner.started
    assert all(arguments[0] == sys.executable for _, arguments, _, _ in runner.started)


@pytest.mark.unit
def test_containerized_victims_keep_container_python_command() -> None:
    """Vérifie que les conteneurs utilisent leur propre Python."""

    config = build_simulation_config(backend="containernet")
    runner = FakeProcessRunner()
    service = TrafficService(config, runner)

    service.start_receivers()

    assert runner.started
    assert all(arguments[0] == "python3" for _, arguments, _, _ in runner.started)
