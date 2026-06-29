"""Domain representation of semantic network-flow columns.

This module describes a detected schema. It does not inspect headers or import
pandas, configuration, filesystem, or orchestration code.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class DetectedSchema:
    """Mapping between semantic roles and actual stripped CSV headers."""

    original_columns: tuple[str, ...]
    timestamp: str | None = None
    flow_id: str | None = None
    source_ip: str | None = None
    destination_ip: str | None = None
    source_port: str | None = None
    destination_port: str | None = None
    protocol: str | None = None
    flow_duration: str | None = None
    total_fwd_packets: str | None = None
    total_bwd_packets: str | None = None
    total_fwd_bytes: str | None = None
    total_bwd_bytes: str | None = None
    flow_bytes_per_second: str | None = None
    flow_packets_per_second: str | None = None
    label: str | None = None

    def semantic_mapping(self) -> dict[str, str | None]:
        """Return semantic roles without the source header inventory."""
        values = asdict(self)
        values.pop("original_columns")
        return values

    def protected_columns(self) -> frozenset[str]:
        """Return present business columns that pruning must retain."""
        return frozenset(value for value in self.semantic_mapping().values() if value)

    def packet_columns(self) -> tuple[str, ...]:
        """Return detected forward and backward packet counters."""
        return tuple(
            value
            for value in (self.total_fwd_packets, self.total_bwd_packets)
            if value
        )

    def byte_columns(self) -> tuple[str, ...]:
        """Return detected forward and backward byte counters."""
        return tuple(
            value for value in (self.total_fwd_bytes, self.total_bwd_bytes) if value
        )
