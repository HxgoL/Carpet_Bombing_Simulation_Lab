"""Service responsible for starting and stopping monitoring probes."""

from __future__ import annotations

import sys
from pathlib import Path

from carpet_bombing.simulations.simulation_v5_3.application.ports import (
    ProcessRunner,
)
from carpet_bombing.simulations.simulation_v5_3.domain.monitoring_models import (
    HostMonitorSpec,
    PrefixMonitorSpec,
)
from carpet_bombing.simulations.simulation_v5_3.domain.simulation_models import (
    SimulationConfig,
)
from carpet_bombing.simulations.simulation_v5_3.domain.topology_models import (
    VictimSpec,
)


class MonitoringService:
    """Starts host-level and prefix-level monitoring processes."""

    HOST_MONITOR_PROCESS_PATTERN = "host_monitor.py"
    PREFIX_MONITOR_PROCESS_PATTERN = "prefix_monitor.py"

    def __init__(
        self,
        config: SimulationConfig,
        process_runner: ProcessRunner,
    ) -> None:
        """Initialize the service with simulation configuration."""

        self._config = config
        self._process_runner = process_runner
        self._victims_by_name = {
            victim.name: victim
            for victim in config.victims
        }

    def start(self) -> None:
        """Start every configured monitoring process."""

        self.start_host_monitors()
        self.start_prefix_monitor()

    def start_host_monitors(self) -> None:
        """Start one host monitor on each monitored victim."""

        for monitor in self._config.monitoring.host_monitors:
            self._start_host_monitor(monitor)

    def start_prefix_monitor(self) -> None:
        """Start the aggregate prefix monitor on the gateway."""

        monitor = self._config.monitoring.prefix_monitor

        self._process_runner.start(
            monitor.node_name,
            [
                sys.executable,
                str(self._config.scripts.prefix_monitor),
                "--node-name",
                monitor.node_name,
                "--interface",
                monitor.interface,
                "--target-prefix",
                monitor.target_prefix,
                "--output-file",
                str(monitor.output_file),
                "--window",
                str(monitor.window_seconds),
            ],
            log_file=Path(
                f"/tmp/{monitor.node_name}_prefix_monitor_v5_3.log"
            ),
        )

    def stop(self) -> None:
        """Stop every configured monitoring process."""

        for monitor in self._config.monitoring.host_monitors:
            self._process_runner.stop(
                monitor.node_name,
                self.HOST_MONITOR_PROCESS_PATTERN,
            )

        prefix_monitor = self._config.monitoring.prefix_monitor
        self._process_runner.stop(
            prefix_monitor.node_name,
            self.PREFIX_MONITOR_PROCESS_PATTERN,
        )

    def _start_host_monitor(self, monitor: HostMonitorSpec) -> None:
        """Start one host-level monitor."""

        victim = self._victims_by_name[monitor.node_name]

        self._process_runner.start(
            monitor.node_name,
            [
                _python_executable(victim),
                str(self._config.scripts.host_monitor),
                "--node-name",
                monitor.node_name,
                "--host-ip",
                monitor.ip_address,
                "--interface",
                monitor.interface,
                "--output-file",
                str(monitor.output_file),
                "--interval",
                str(monitor.sample_interval_seconds),
            ],
            log_file=Path(f"/tmp/{monitor.node_name}_host_monitor_v5_3.log"),
        )


def _python_executable(victim: VictimSpec) -> str:
    """Return the Python command available in the selected host type."""

    if victim.is_containerized:
        return "python3"

    return sys.executable
