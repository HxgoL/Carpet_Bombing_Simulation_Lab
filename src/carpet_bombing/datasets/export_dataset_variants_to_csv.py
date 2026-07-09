"""Export the final UDP/HTTP carpet bombing PCAP variants to packet-level CSVs."""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from scapy.all import ICMP, IP, TCP, UDP, PcapReader


DEFAULT_INPUT_DIR = Path("data/raw/dataset_carpet_bombing")
DEFAULT_OUTPUT_DIR = Path("data/processed/dataset_carpet_bombing")


CSV_COLUMNS = [
    "packet_index",
    "dataset_variant",
    "protocol_scenario",
    "target_count",
    "label",
    "scenario_phase",
    "timestamp",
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
    "target_prefix",
    "is_target_destination",
    "is_botnet_source",
]


@dataclass(frozen=True)
class VariantSpec:
    dataset_variant: str
    protocol_scenario: str
    target_count: int
    pcap_path: Path
    metadata_dir: Path
    normal_packet_count: int
    target_prefix: str


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def read_single_column_csv(path: Path, column: str) -> set[str]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            return set()
        selected_column = column if column in reader.fieldnames else reader.fieldnames[0]
        return {row[selected_column] for row in reader}


def discover_variants(input_dir: Path) -> list[VariantSpec]:
    variants: list[VariantSpec] = []
    for protocol in ["udp", "http"]:
        root = input_dir / f"{protocol}_final"
        metadata_dir = root / "metadata"
        config = load_json(metadata_dir / "config.json")
        target_prefix = config["victim_prefix"]

        if protocol == "udp":
            normal_report = load_json(metadata_dir / "normal_report.json")
            normal_packet_count = int(normal_report["counts"]["output_packets"])
        else:
            first_report = load_json(metadata_dir / "http_50_report.json")
            normal_packet_count = int(first_report["merged_packet_count"]) - int(first_report["packet_count"])

        for target_count in [50, 100, 200]:
            dataset_variant = f"{protocol}_{target_count}"
            variants.append(
                VariantSpec(
                    dataset_variant=dataset_variant,
                    protocol_scenario=protocol.upper(),
                    target_count=target_count,
                    pcap_path=root / "output" / f"{dataset_variant}.pcap",
                    metadata_dir=metadata_dir,
                    normal_packet_count=normal_packet_count,
                    target_prefix=target_prefix,
                )
            )
    return variants


def protocol_name(packet: object, ip_proto: int | None) -> str:
    if UDP in packet:
        return "UDP"
    if TCP in packet:
        return "TCP"
    if ICMP in packet:
        return "ICMP"
    if ip_proto is None:
        return "NON_IP"
    return f"IP_PROTO_{ip_proto}"


def ports(packet: object) -> tuple[str, str]:
    if UDP in packet:
        return str(packet[UDP].sport), str(packet[UDP].dport)
    if TCP in packet:
        return str(packet[TCP].sport), str(packet[TCP].dport)
    return "", ""


def iter_variant_rows(spec: VariantSpec) -> Iterator[dict[str, str | int | bool]]:
    targets = read_single_column_csv(spec.metadata_dir / f"{spec.dataset_variant}_targets.csv", "target_ip")
    botnet_sources = read_single_column_csv(spec.metadata_dir / "botnet_sources.csv", "ip")

    first_timestamp: float | None = None
    with PcapReader(str(spec.pcap_path)) as reader:
        for packet_index, packet in enumerate(reader, start=1):
            timestamp = float(packet.time)
            if first_timestamp is None:
                first_timestamp = timestamp

            label = "BENIGN" if packet_index <= spec.normal_packet_count else "CARPET_BOMBING"
            scenario_phase = "normal_before" if label == "BENIGN" else "carpet_bombing_attack"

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

            src_port, dst_port = ports(packet)
            if TCP in packet:
                tcp_flags = str(packet[TCP].flags)
            if ICMP in packet:
                icmp_type = int(packet[ICMP].type)
                icmp_code = int(packet[ICMP].code)

            yield {
                "packet_index": packet_index,
                "dataset_variant": spec.dataset_variant,
                "protocol_scenario": spec.protocol_scenario,
                "target_count": spec.target_count,
                "label": label,
                "scenario_phase": scenario_phase,
                "timestamp": f"{timestamp:.6f}",
                "relative_time_seconds": f"{timestamp - first_timestamp:.6f}",
                "frame_length": len(packet),
                "is_ipv4": IP in packet,
                "src_ip": src_ip,
                "dst_ip": dst_ip,
                "protocol": protocol_name(packet, ip_proto),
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
                "target_prefix": spec.target_prefix,
                "is_target_destination": dst_ip in targets,
                "is_botnet_source": src_ip in botnet_sources,
            }


def export_variant(spec: VariantSpec, output_dir: Path) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"{spec.dataset_variant}_packets.csv"
    count = 0
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in iter_variant_rows(spec):
            writer.writerow(row)
            count += 1
    return count


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export all UDP/HTTP PCAP variants to packet-level CSVs.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument(
        "--variant",
        choices=["udp_50", "udp_100", "udp_200", "http_50", "http_100", "http_200"],
        action="append",
        help="Variant to export. Can be provided multiple times. Defaults to all variants.",
    )
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    specs = discover_variants(args.input_dir)
    if args.variant:
        requested = set(args.variant)
        specs = [spec for spec in specs if spec.dataset_variant in requested]

    for spec in specs:
        count = export_variant(spec, args.output_dir)
        print(f"Wrote {count} packets for {spec.dataset_variant}")


if __name__ == "__main__":
    main()
