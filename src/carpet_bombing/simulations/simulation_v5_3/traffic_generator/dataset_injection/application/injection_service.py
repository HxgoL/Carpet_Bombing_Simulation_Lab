"""Cas d'utilisation principal de l'injection dataset.

But:
- orchestrer le replay sans contenir les details CSV, PCAP, Scapy ou JSON.
- choisir le bon replayer selon le mode configure.

Idee:
- la couche application connecte domain et infrastructure.
- le mapping est toujours sauvegarde en fin d'execution.

Contient:
- InjectionService.
"""

from __future__ import annotations

from dataset_injection.domain.addressing import build_victim_targets, parse_ip_pool
from dataset_injection.domain.destination_mapping import DestinationMapping
from dataset_injection.domain.models import InjectionConfig
from dataset_injection.infrastructure.replay.pcap_replayer import PcapReplayer
from dataset_injection.infrastructure.replay.tabular_replayer import TabularReplayer
from dataset_injection.infrastructure.storage.json_mapping_repository import (
    JsonMappingRepository,
)


class InjectionService:
    def __init__(self, config: InjectionConfig) -> None:
        self._config = config

    def run(self) -> None:
        traffic = self._config.traffic
        source_pool = parse_ip_pool(traffic.source_pool)
        victim_targets = build_victim_targets(
            victim_prefix=traffic.victim_prefix,
            victim_gateway=traffic.victim_gateway,
            victim_count=traffic.victim_count,
            victim_ips=traffic.victim_ips,
        )

        repository = JsonMappingRepository(self._config.mapping.path)
        mapping = DestinationMapping(
            victim_targets=victim_targets,
            existing_mapping=repository.load(),
        )

        try:
            if self._config.dataset.mode == "pcap":
                PcapReplayer(
                    dataset=self._config.dataset,
                    traffic=traffic,
                    mapping=mapping,
                    source_pool=source_pool,
                ).replay()
                return

            TabularReplayer(
                dataset=self._config.dataset,
                traffic=traffic,
                mapping=mapping,
                source_pool=source_pool,
            ).replay()
        finally:
            repository.save(
                mapping=mapping.as_dict(),
                victim_prefix=traffic.victim_prefix,
            )