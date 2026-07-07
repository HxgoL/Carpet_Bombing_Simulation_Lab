"""Modeles purs du module d'injection dataset.

But:
- centraliser les structures de donnees partagees entre les couches.
- eviter que les autres fichiers transportent des dictionnaires bruts.

Idee:
- aucune dependance Scapy, Mininet, YAML, CSV ou filesystem.
- ce fichier decrit seulement les donnees.

Contient:
- types de mode dataset.
- configuration chargee depuis YAML.
- representation normalisee d'une ligne de trafic.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

DatasetMode = Literal["pcap", "csv", "excel"]
ProtocolName = Literal["tcp", "udp", "icmp"]

@dataclass(frozen=True)
class DatasetConfig:
    mode: DatasetMode
    path: Path

# permet de configurer le generateur de trafic pour un scenario particulier
@dataclass(frozen=True)
class TrafficConfig:
    interface: str
    victim_prefix: str
    victim_gateway: str
    victim_count: int
    victim_ips: tuple[str, ...]
    spoof_sources: bool
    source_pool: str
    pps: int
    max_packets: int | None
    preserve_timing: bool
    speedup: float
    default_src_ip: str
    default_src_port: int
    default_dst_port: int
    default_protocol: ProtocolName
    max_payload_bytes: int
    use_tcpreplay: bool
    rewrite_destinations: bool

# permet de configurer le mapping entre les adresses IP du dataset et celles du scenario
@dataclass(frozen=True)
class MappingConfig:
    path: Path


@dataclass(frozen=True)
class InjectionConfig:
    dataset: DatasetConfig
    traffic: TrafficConfig
    mapping: MappingConfig

# representation normalisee d'une ligne de trafic, pour eviter de transporter des dictionnaires bruts
@dataclass(frozen=True)
class PacketRecord:
    timestamp: float | None
    src_ip: str | None
    dst_ip: str | None
    protocol: ProtocolName | None
    src_port: int | None
    dst_port: int | None
    length: int | None
    label: str | None