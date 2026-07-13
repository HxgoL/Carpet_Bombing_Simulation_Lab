"""Replay des fichiers PCAP.

But:
- utiliser tcpreplay si possible pour un replay brut.
- utiliser Scapy quand il faut reecrire les IP destinations ou sources.

Idee:
- tcpreplay est choisi seulement si rewrite_destinations=false.
- le mode Scapy conserve le mapping original_ip -> mininet_ip.

Contient:
- PcapReplayer.
"""

from __future__ import annotations

import random

from scapy.all import IP, PcapReader, send

from ...domain.destination_mapping import DestinationMapping
from ...domain.models import DatasetConfig, TrafficConfig
from .packet_builder import clear_checksums
from .tcpreplay_runner import (
    can_use_tcpreplay,
    run_tcpreplay,
)
from .timing import ReplayPacer


class PcapReplayer:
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
        if (
            self._traffic.use_tcpreplay
            and not self._traffic.rewrite_destinations
            and can_use_tcpreplay()
        ):
            run_tcpreplay(
                pcap_path=self._dataset.path,
                interface=self._traffic.interface,
                pps=self._traffic.pps,
            )
            return

        self._replay_with_scapy()

    def _replay_with_scapy(self) -> None:
        pacer = ReplayPacer(
            pps=self._traffic.pps,
            preserve_timing=self._traffic.preserve_timing,
            speedup=self._traffic.speedup,
        )

        sent = 0

        with PcapReader(str(self._dataset.path)) as reader:
            for packet in reader:
                if self._traffic.max_packets is not None and sent >= self._traffic.max_packets:
                    return

                if IP not in packet:
                    continue

                ip_packet = packet[IP].copy()
                ip_packet.dst = self._mapping.resolve(str(ip_packet.dst))

                if self._traffic.spoof_sources:
                    ip_packet.src = random.choice(self._source_pool)

                clear_checksums(ip_packet)
                send(ip_packet, iface=self._traffic.interface, verbose=False)

                sent += 1
                pacer.wait(float(packet.time))
