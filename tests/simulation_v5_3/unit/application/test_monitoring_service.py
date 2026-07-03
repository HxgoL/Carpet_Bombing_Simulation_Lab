"""Unit tests for the V5.3 monitoring service."""

import sys

import pytest

from carpet_bombing.simulations.simulation_v5_3.application.monitoring_service import (
    MonitoringService,
)
from carpet_bombing.simulations.simulation_v5_3.config.factory import (
    build_simulation_config,
)
from tests.simulation_v5_3.fakes.fakes import FakeProcessRunner


@pytest.mark.unit
def test_mininet_monitoring_processes_use_expected_commands() -> None:
    """Mininet hosts use the current Python executable."""

    config = build_simulation_config(backend="mininet")
    runner = FakeProcessRunner()
    service = MonitoringService(config, runner)

    service.start()

    host_monitor_count = len(config.monitoring.host_monitors)
    assert len(runner.started) == host_monitor_count + 1
    assert all(
        arguments[0] == sys.executable
        for _, arguments, _, _ in runner.started
    )
    assert runner.started[-1][0] == "gw"
    assert "--target-prefix" in runner.started[-1][1]


@pytest.mark.unit
def test_containernet_host_monitors_use_container_python() -> None:
    """Containerized victims use the Python command available in the image."""

    config = build_simulation_config(backend="containernet")
    runner = FakeProcessRunner()
    service = MonitoringService(config, runner)

    service.start_host_monitors()

    assert runner.started
    assert all(arguments[0] == "python3" for _, arguments, _, _ in runner.started)


@pytest.mark.unit
def test_stop_terminates_host_and_prefix_monitors() -> None:
    """The service stops every configured monitoring process."""

    config = build_simulation_config(backend="mininet")
    runner = FakeProcessRunner()
    service = MonitoringService(config, runner)

    service.stop()

    assert (
        len(runner.stopped)
        == len(config.monitoring.host_monitors) + 1
    )
    assert ("gw", "prefix_monitor.py") in runner.stopped
    assert all(
        pattern in {"host_monitor.py", "prefix_monitor.py"}
        for _, pattern in runner.stopped
    )
