"""Replay Scapy des datasets CSV et Excel.

But:
- generer du trafic IP depuis des lignes tabulaires.
- appliquer le spoof source et le mapping destination.

Idee:
- ce fichier ne parse pas les colonnes lui-meme.
- il consomme des PacketRecord deja normalises.

Contient:
- TabularReplayer.
"""

from __future__ import annotations

import random

from scapy.all import send

from ...domain.destination_mapping import DestinationMapping
from ...domain.models import DatasetConfig, TrafficConfig
from ..datasets.tabular_reader import (
    iter_packet_records,
)
from .packet_builder import build_packet
from .timing import ReplayPacer


class TabularReplayer:
    def __init__(
        self,
        *,
        dataset: DatasetConfig,
        traffic: TrafficConfig,
        mapping: DestinationMapping,
        source_pool: tuple[str, ...],
    ) -> None:
        self._dataset = dataset
        self._traffic = traffic
        self._mapping = mapping
        self._source_pool = source_pool

    def replay(self) -> None:
        pacer = ReplayPacer(
            pps=self._traffic.pps,
            preserve_timing=self._traffic.preserve_timing,
            speedup=self._traffic.speedup,
        )

        sent = 0

        for record in iter_packet_records(self._dataset.path, self._dataset.mode):
            if self._traffic.max_packets is not None and sent >= self._traffic.max_packets:
                return

            if record.dst_ip is None:
                continue

            source_ip = self._select_source(record.src_ip)
            destination_ip = self._mapping.resolve(record.dst_ip)

            packet = build_packet(
                record=record,
                source_ip=source_ip,
                destination_ip=destination_ip,
                traffic=self._traffic,
            )

            send(packet, iface=self._traffic.interface, verbose=False)
            sent += 1
            pacer.wait(record.timestamp)

    def _select_source(self, original_source: str | None) -> str:
        if self._traffic.spoof_sources:
            return random.choice(self._source_pool)

        return original_source or self._traffic.default_src_ip
