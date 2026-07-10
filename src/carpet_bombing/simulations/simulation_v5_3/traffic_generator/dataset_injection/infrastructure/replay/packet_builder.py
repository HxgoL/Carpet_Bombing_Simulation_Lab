"""Construction des paquets Scapy.

But:
- transformer un PacketRecord en paquet IP/TCP/UDP/ICMP.
- garder la logique Scapy hors de la couche application.

Idee:
- les champs manquants du dataset utilisent les valeurs par defaut YAML.
- les checksums sont supprimes apres modification pour etre recalcules.

Contient:
- build_packet().
- clear_checksums().
"""

from __future__ import annotations

from typing import Any

from scapy.all import ICMP, IP, TCP, UDP, Raw

from ...domain.models import PacketRecord, TrafficConfig


def build_packet(
    *,
    record: PacketRecord,
    source_ip: str,
    destination_ip: str,
    traffic: TrafficConfig,
) -> Any:
    protocol = record.protocol or traffic.default_protocol
    packet = IP(src=source_ip, dst=destination_ip)

    if protocol == "tcp":
        packet /= TCP(
            sport=_port(record.src_port, traffic.default_src_port),
            dport=_port(record.dst_port, traffic.default_dst_port),
            flags="S",
        )
    elif protocol == "icmp":
        packet /= ICMP()
    else:
        packet /= UDP(
            sport=_port(record.src_port, traffic.default_src_port),
            dport=_port(record.dst_port, traffic.default_dst_port),
        )

    payload_size = _payload_size(
        length=record.length,
        protocol=protocol,
        max_payload_bytes=traffic.max_payload_bytes,
    )

    if payload_size > 0:
        packet /= Raw(load=b"X" * payload_size)

    return packet


def clear_checksums(packet: Any) -> None:
    for layer_name in ("IP", "TCP", "UDP", "ICMP"):
        if packet.haslayer(layer_name):
            layer = packet.getlayer(layer_name)
            if hasattr(layer, "chksum"):
                del layer.chksum

    if packet.haslayer("IP"):
        ip_layer = packet.getlayer("IP")
        if hasattr(ip_layer, "len"):
            del ip_layer.len


def _port(value: int | None, default: int) -> int:
    if value is None or value < 1 or value > 65535:
        return default
    return value


def _payload_size(
    *,
    length: int | None,
    protocol: str,
    max_payload_bytes: int,
) -> int:
    if length is None:
        return 0

    header_size = 40 if protocol == "tcp" else 28
    return max(0, min(length - header_size, max_payload_bytes))
