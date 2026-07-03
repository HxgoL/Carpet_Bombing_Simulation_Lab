"""Collect prefix-level metrics for simulation V5.3."""

from __future__ import annotations

import argparse
import ipaddress
import json
import math
import signal
import time
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:
    from scapy.all import ICMP, IP, TCP, UDP, sniff
    from scapy.error import Scapy_Exception
except ImportError:
    ICMP = IP = TCP = UDP = sniff = None

    class Scapy_Exception(Exception):
        """Fallback exception used when Scapy is unavailable."""


RUNNING = True


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""

    parser = argparse.ArgumentParser(
        description="Collect aggregate metrics for a target prefix."
    )
    parser.add_argument("--node-name", required=True)
    parser.add_argument("--interface", required=True)
    parser.add_argument("--target-prefix", required=True)
    parser.add_argument("--output-file", required=True)
    parser.add_argument("--window", type=float, default=1.0)

    return parser.parse_args()


def main() -> None:
    """Run the prefix monitor until interrupted."""

    args = parse_args()
    target_prefix = ipaddress.ip_network(args.target_prefix, strict=False)
    output_file = Path(args.output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    _install_signal_handlers()

    with output_file.open("a", encoding="utf-8") as metrics_file:
        while RUNNING:
            window_started = time.monotonic()
            packets = _sniff_window(args.interface, args.window)
            elapsed = max(time.monotonic() - window_started, 0.001)

            metrics = _build_metrics(
                node_name=args.node_name,
                interface=args.interface,
                target_prefix=target_prefix,
                packets=packets,
                elapsed_seconds=elapsed,
            )
            metrics_file.write(json.dumps(metrics, sort_keys=True) + "\n")
            metrics_file.flush()


def _install_signal_handlers() -> None:
    """Stop the monitoring loop on termination signals."""

    def _stop(_signum: int, _frame: Any) -> None:
        global RUNNING
        RUNNING = False

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)


def _sniff_window(interface: str, timeout_seconds: float) -> list[Any]:
    """Capture packets seen on one interface during a short window."""

    timeout = max(timeout_seconds, 0.1)

    if sniff is None:
        time.sleep(timeout)
        return []

    try:
        return list(
            sniff(
                iface=interface,
                timeout=timeout,
                store=True,
            )
        )
    except PermissionError:
        time.sleep(timeout)
        return []
    except OSError:
        time.sleep(timeout)
        return []
    except Scapy_Exception:
        time.sleep(timeout)
        return []


def _build_metrics(
    *,
    node_name: str,
    interface: str,
    target_prefix: ipaddress.IPv4Network | ipaddress.IPv6Network,
    packets: list[Any],
    elapsed_seconds: float,
) -> dict[str, Any]:
    """Build one JSON-serializable prefix metrics sample."""

    destination_counts: Counter[str] = Counter()
    protocol_counts: Counter[str] = Counter()
    destinations_by_source: defaultdict[str, set[str]] = defaultdict(set)
    total_bytes = 0

    for packet in packets:
        if IP not in packet:
            continue

        ip_packet = packet[IP]
        destination_ip = ipaddress.ip_address(ip_packet.dst)

        if destination_ip not in target_prefix:
            continue

        destination = str(destination_ip)
        source = str(ip_packet.src)
        packet_size = len(packet)

        total_bytes += packet_size
        destination_counts[destination] += 1
        destinations_by_source[source].add(destination)
        protocol_counts[_protocol_name(packet)] += 1

    fan_out_values = [
        len(destinations)
        for destinations in destinations_by_source.values()
    ]

    destination_count = len(destination_counts)
    prefix_size = max(target_prefix.num_addresses, 1)

    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "node_name": node_name,
        "interface": interface,
        "target_prefix": str(target_prefix),
        "total_bps": (total_bytes * 8) / elapsed_seconds,
        "packet_count": sum(destination_counts.values()),
        "unique_sources": len(destinations_by_source),
        "unique_destinations": destination_count,
        "destination_dispersion": destination_count / prefix_size,
        "destination_entropy": _shannon_entropy(destination_counts),
        "fan_out_mean": _mean(fan_out_values),
        "fan_out_max": max(fan_out_values, default=0),
        "protocol_distribution": dict(protocol_counts),
        "top_destinations": dict(destination_counts.most_common(10)),
        "sample_seconds": elapsed_seconds,
    }


def _protocol_name(packet: Any) -> str:
    """Return a stable protocol label for one packet."""

    if TCP in packet:
        return "tcp"
    if UDP in packet:
        return "udp"
    if ICMP in packet:
        return "icmp"
    if IP in packet:
        return f"ip_proto_{packet[IP].proto}"

    return "other"


def _shannon_entropy(counts: Counter[str]) -> float:
    """Compute Shannon entropy over destination counts."""

    total = sum(counts.values())
    if total <= 0:
        return 0.0

    entropy = 0.0
    for count in counts.values():
        probability = count / total
        entropy -= probability * math.log2(probability)

    return entropy


def _mean(values: list[int]) -> float:
    """Return the arithmetic mean for a possibly empty list."""

    if not values:
        return 0.0

    return sum(values) / len(values)


if __name__ == "__main__":
    main()
