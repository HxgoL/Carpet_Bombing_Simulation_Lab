"""Export the carpet bombing PCAP handoff to a packet-level CSV.

The CSV is designed as a research dataset artifact: one row represents one
packet, with enough metadata to audit the transformation and build figures.
"""

from __future__ import annotations

import argparse
import csv
import ipaddress
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from scapy.all import ICMP, IP, TCP, UDP, PcapReader


DEFAULT_TARGET_PREFIX = "198.51.100.0/24"
DEFAULT_OLD_VICTIM = "172.31.69.28"


@dataclass(frozen=True)
class PcapSegment:
    path: Path
    scenario_phase: str
    label: str


CSV_COLUMNS = [
    "packet_global_index",
    "packet_index_in_segment",
    "source_pcap",
    "scenario_phase",
    "label",
    "timestamp",
    "timestamp_iso_utc",
    "source_timestamp",
    "relative_time_seconds",
    "frame_length",
    "is_ipv4",
    "src_ip",
    "dst_ip",
    "protocol",
    "ip_protocol_number",
    "src_port",
    "dst_port",
    "ip_length",
    "ttl",
    "ip_id",
    "fragment_offset",
    "more_fragments",
    "is_fragment",
    "tcp_flags",
    "icmp_type",
    "icmp_code",
    "is_target_prefix_src",
    "is_target_prefix_dst",
    "dst_host_index",
    "contains_old_victim_outer_ip",
]


def _iso_utc(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()


def _port_values(packet: object) -> tuple[str, str]:
    if UDP in packet:
        return str(packet[UDP].sport), str(packet[UDP].dport)
    if TCP in packet:
        return str(packet[TCP].sport), str(packet[TCP].dport)
    return "", ""


def _protocol_name(packet: object, ip_proto: int | None) -> str:
    if UDP in packet:
        return "UDP"
    if TCP in packet:
        return "TCP"
    if ICMP in packet:
        return "ICMP"
    if ip_proto is None:
        return "NON_IP"
    return f"IP_PROTO_{ip_proto}"


def _target_prefix_info(ip_value: str, target_prefix: ipaddress.IPv4Network) -> tuple[bool, str]:
    if not ip_value:
        return False, ""
    try:
        address = ipaddress.ip_address(ip_value)
    except ValueError:
        return False, ""
    if address not in target_prefix:
        return False, ""
    return True, str(int(address) - int(target_prefix.network_address))


def _segment_first_timestamp(segment: PcapSegment) -> float:
    with PcapReader(str(segment.path)) as reader:
        for packet in reader:
            return float(packet.time)
    raise ValueError(f"{segment.path} is empty")


def _segment_last_timestamp(segment: PcapSegment) -> float:
    last_timestamp: float | None = None
    with PcapReader(str(segment.path)) as reader:
        for packet in reader:
            last_timestamp = float(packet.time)
    if last_timestamp is None:
        raise ValueError(f"{segment.path} is empty")
    return last_timestamp


def compute_continuous_attack_offset(normal_segment: PcapSegment, attack_segment: PcapSegment, gap_seconds: float) -> float:
    """Return the offset needed to place attack after normal with a small gap."""

    normal_last = _segment_last_timestamp(normal_segment)
    attack_first = _segment_first_timestamp(attack_segment)
    return normal_last + gap_seconds - attack_first


def iter_packet_rows(
    segments: list[PcapSegment],
    *,
    target_prefix: str = DEFAULT_TARGET_PREFIX,
    old_victim: str = DEFAULT_OLD_VICTIM,
    timestamp_offsets: dict[Path, float] | None = None,
) -> Iterator[dict[str, str | int | float | bool]]:
    """Yield packet-level rows from PCAP segments."""

    network = ipaddress.ip_network(target_prefix)
    timestamp_offsets = timestamp_offsets or {}
    scenario_start: float | None = None
    global_index = 0

    for segment in segments:
        offset = timestamp_offsets.get(segment.path, 0.0)
        with PcapReader(str(segment.path)) as reader:
            for packet_index, packet in enumerate(reader, start=1):
                global_index += 1
                source_timestamp = float(packet.time)
                timestamp = source_timestamp + offset
                if scenario_start is None:
                    scenario_start = timestamp

                src_ip = ""
                dst_ip = ""
                ip_proto: int | None = None
                ip_length = ""
                ttl = ""
                ip_id = ""
                fragment_offset = ""
                more_fragments = False
                is_fragment = False
                tcp_flags = ""
                icmp_type = ""
                icmp_code = ""

                if IP in packet:
                    ip = packet[IP]
                    src_ip = ip.src
                    dst_ip = ip.dst
                    ip_proto = int(ip.proto)
                    ip_length = int(ip.len)
                    ttl = int(ip.ttl)
                    ip_id = int(ip.id)
                    fragment_offset = int(ip.frag)
                    more_fragments = bool(ip.flags.MF)
                    is_fragment = bool(ip.flags.MF or ip.frag)

                src_port, dst_port = _port_values(packet)
                if TCP in packet:
                    tcp_flags = str(packet[TCP].flags)
                if ICMP in packet:
                    icmp_type = int(packet[ICMP].type)
                    icmp_code = int(packet[ICMP].code)

                is_target_src, _src_host_index = _target_prefix_info(src_ip, network)
                is_target_dst, dst_host_index = _target_prefix_info(dst_ip, network)

                yield {
                    "packet_global_index": global_index,
                    "packet_index_in_segment": packet_index,
                    "source_pcap": segment.path.name,
                    "scenario_phase": segment.scenario_phase,
                    "label": segment.label,
                    "timestamp": f"{timestamp:.6f}",
                    "timestamp_iso_utc": _iso_utc(timestamp),
                    "source_timestamp": f"{source_timestamp:.6f}",
                    "relative_time_seconds": f"{timestamp - scenario_start:.6f}",
                    "frame_length": len(packet),
                    "is_ipv4": IP in packet,
                    "src_ip": src_ip,
                    "dst_ip": dst_ip,
                    "protocol": _protocol_name(packet, ip_proto),
                    "ip_protocol_number": "" if ip_proto is None else ip_proto,
                    "src_port": src_port,
                    "dst_port": dst_port,
                    "ip_length": ip_length,
                    "ttl": ttl,
                    "ip_id": ip_id,
                    "fragment_offset": fragment_offset,
                    "more_fragments": more_fragments,
                    "is_fragment": is_fragment,
                    "tcp_flags": tcp_flags,
                    "icmp_type": icmp_type,
                    "icmp_code": icmp_code,
                    "is_target_prefix_src": is_target_src,
                    "is_target_prefix_dst": is_target_dst,
                    "dst_host_index": dst_host_index,
                    "contains_old_victim_outer_ip": src_ip == old_victim or dst_ip == old_victim,
                }


def export_packet_csv(
    segments: list[PcapSegment],
    output: Path,
    *,
    target_prefix: str = DEFAULT_TARGET_PREFIX,
    old_victim: str = DEFAULT_OLD_VICTIM,
    timestamp_offsets: dict[Path, float] | None = None,
) -> int:
    """Write packet rows to CSV and return the number of exported packets."""

    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in iter_packet_rows(
            segments,
            target_prefix=target_prefix,
            old_victim=old_victim,
            timestamp_offsets=timestamp_offsets,
        ):
            writer.writerow(row)
            count += 1
    return count


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export carpet bombing PCAP packets to CSV.")
    parser.add_argument(
        "--normal-pcap",
        type=Path,
        default=Path("handoff_doha/01_prefix_mapping/transformed_segments/normal_before_public_prefix.pcap"),
        help="Normal-before PCAP segment.",
    )
    parser.add_argument(
        "--attack-pcap",
        type=Path,
        default=Path("handoff_doha/01_prefix_mapping/transformed_segments/carpet_bombing_attack_100k_source_timing.pcap"),
        help="Carpet bombing attack PCAP segment.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/packet_level_carpet_bombing.csv"),
        help="Output packet-level CSV.",
    )
    parser.add_argument("--target-prefix", default=DEFAULT_TARGET_PREFIX)
    parser.add_argument("--old-victim", default=DEFAULT_OLD_VICTIM)
    parser.add_argument(
        "--timeline",
        choices=["source", "continuous"],
        default="continuous",
        help="Use source timestamps or shift the attack segment directly after the normal segment.",
    )
    parser.add_argument(
        "--continuous-gap-seconds",
        type=float,
        default=0.001,
        help="Gap between normal and attack segments when --timeline continuous is used.",
    )
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    normal_segment = PcapSegment(args.normal_pcap, "normal_before", "BENIGN")
    attack_segment = PcapSegment(args.attack_pcap, "carpet_bombing_attack", "CARPET_BOMBING")
    segments = [normal_segment, attack_segment]

    timestamp_offsets: dict[Path, float] = {}
    if args.timeline == "continuous":
        timestamp_offsets[attack_segment.path] = compute_continuous_attack_offset(
            normal_segment,
            attack_segment,
            args.continuous_gap_seconds,
        )

    packet_count = export_packet_csv(
        segments,
        args.output,
        target_prefix=args.target_prefix,
        old_victim=args.old_victim,
        timestamp_offsets=timestamp_offsets,
    )
    print(f"Wrote {packet_count} packets to {args.output}")


if __name__ == "__main__":
    main()
