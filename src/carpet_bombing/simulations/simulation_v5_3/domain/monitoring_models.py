"""Domain models describing V5.3 monitoring configuration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class HostMonitorSpec:
    """Describes host-level monitoring for one active victim."""

    node_name: str
    ip_address: str
    interface: str
    output_file: Path
    sample_interval_seconds: float


@dataclass(frozen=True)
class PrefixMonitorSpec:
    """Describes aggregate monitoring at the victim prefix gateway."""

    node_name: str
    interface: str
    target_prefix: str
    output_file: Path
    window_seconds: float


@dataclass(frozen=True)
class MonitoringConfig:
    """Groups all monitoring probes used by the simulation."""

    host_monitors: tuple[HostMonitorSpec, ...]
    prefix_monitor: PrefixMonitorSpec
