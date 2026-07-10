"""Chargement YAML de la configuration dataset_injection.

But:
- convertir le fichier YAML en InjectionConfig typee.
- gerer les valeurs par defaut.

Idee:
- le YAML reste une dependance d'infrastructure.
- le reste du code manipule uniquement des dataclasses.

Contient:
- load_injection_config().
- conversions simples de types.
- resolution des chemins relatifs au fichier YAML.
- expansion de ~, des variables d'environnement et des chemins Windows sous WSL.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, cast

import yaml

from ...domain.models import (
    DatasetConfig,
    DatasetMode,
    InjectionConfig,
    MappingConfig,
    ProtocolName,
    TrafficConfig,
)


def load_injection_config(path: Path) -> InjectionConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Config YAML must be a mapping.")

    base_dir = path.parent
    dataset = _mapping(raw.get("dataset"), "dataset")
    traffic = _mapping(raw.get("traffic", {}), "traffic")
    mapping = _mapping(raw.get("mapping", {}), "mapping")

    return InjectionConfig(
        dataset=DatasetConfig(
            mode=_dataset_mode(dataset.get("mode", "csv")),
            path=_resolve_path(base_dir, dataset["path"]),
        ),
        traffic=TrafficConfig(
            interface=str(traffic.get("interface", "replay_host-eth0")),
            victim_prefix=str(traffic.get("victim_prefix", "10.0.0.0/24")),
            victim_gateway=str(traffic.get("victim_gateway", "10.0.0.254")),
            victim_count=int(traffic.get("victim_count", 50)),
            victim_ips=tuple(str(ip) for ip in traffic.get("victim_ips", ())),
            spoof_sources=bool(traffic.get("spoof_sources", True)),
            source_pool=str(traffic.get("source_pool", "192.0.2.10-192.0.2.250")),
            pps=int(traffic.get("pps", 100)),
            max_packets=_optional_int(traffic.get("max_packets")),
            preserve_timing=bool(traffic.get("preserve_timing", False)),
            speedup=float(traffic.get("speedup", 1.0)),
            default_src_ip=str(traffic.get("default_src_ip", "10.0.1.1")),
            default_src_port=int(traffic.get("default_src_port", 40000)),
            default_dst_port=int(traffic.get("default_dst_port", 8000)),
            default_protocol=_protocol(traffic.get("default_protocol", "udp")),
            max_payload_bytes=int(traffic.get("max_payload_bytes", 1200)),
            use_tcpreplay=bool(traffic.get("use_tcpreplay", True)),
            rewrite_destinations=bool(traffic.get("rewrite_destinations", True)),
        ),
        mapping=MappingConfig(
            path=_resolve_path(base_dir, mapping.get("path", "ip_mapping_v5_3.json")),
        ),
    )


def _mapping(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a mapping.")
    return value


def _resolve_path(base_dir: Path, value: Any) -> Path:
    text = os.path.expandvars(os.path.expanduser(str(value)))
    windows_match = re.match(r"^([A-Za-z]):[\\/](.*)$", text)

    if windows_match and os.name != "nt":
        drive = windows_match.group(1).lower()
        rest = windows_match.group(2).replace("\\", "/")
        return Path("/mnt") / drive / rest

    path = Path(text)
    if path.is_absolute():
        return path

    return base_dir / path


def _optional_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    return int(value)


def _dataset_mode(value: Any) -> DatasetMode:
    mode = str(value).strip().lower()
    if mode not in {"pcap", "csv", "excel"}:
        raise ValueError(f"Unsupported dataset mode: {value}")
    return cast(DatasetMode, mode)


def _protocol(value: Any) -> ProtocolName:
    protocol = str(value).strip().lower()
    if protocol not in {"tcp", "udp", "icmp"}:
        raise ValueError(f"Unsupported protocol: {value}")
    return cast(ProtocolName, protocol)
