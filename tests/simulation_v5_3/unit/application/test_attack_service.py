"""Tests unitaires du service d'attaque."""

import sys

import pytest

from carpet_bombing.simulations.simulation_v5_3.application.attack_service import (
    AttackService,
)
from carpet_bombing.simulations.simulation_v5_3.config.factory import (
    build_simulation_config,
)
from tests.simulation_v5_3.fakes.fakes import FakeProcessRunner


@pytest.mark.unit
def test_launches_attack_with_current_python_executable() -> None:
    """Vérifie que les générateurs utilisent l'environnement courant."""

    config = build_simulation_config()
    runner = FakeProcessRunner()
    service = AttackService(config, runner)

    service.launch_single_target()

    assert runner.started
    assert all(arguments[0] == sys.executable for _, arguments, _, _ in runner.started)
