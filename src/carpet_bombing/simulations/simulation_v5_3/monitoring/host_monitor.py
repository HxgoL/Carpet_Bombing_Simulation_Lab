"""Collect host-level metrics for simulation V5.3."""

from __future__ import annotations

import argparse
import json
import signal
import time
from collections import Counter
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
        description="Collect host-level network and system metrics."
    )
    parser.add_argument("--node-name", required=True)
    parser.add_argument("--host-ip", required=True)
    parser.add_argument("--interface", required=True)
    parser.add_argument("--output-file", required=True)
    parser.add_argument("--interval", type=float, default=1.0)

    return parser.parse_args()


def main() -> None:
    """Run the host monitor until interrupted."""

    args = parse_args()
    output_file = Path(args.output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    _install_signal_handlers()

    previous_net = _read_interface_counters(args.interface)
    previous_cpu = _read_cpu_times()

    with output_file.open("a", encoding="utf-8") as metrics_file:
        while RUNNING:
            window_started = time.monotonic()
            packets = _sniff_window(args.interface, args.interval)
            elapsed = max(time.monotonic() - window_started, 0.001)

            current_net = _read_interface_counters(args.interface)
            current_cpu = _read_cpu_times()

            metrics = _build_metrics(
                node_name=args.node_name,
                host_ip=args.host_ip,
                packets=packets,
                previous_net=previous_net,
                current_net=current_net,
                previous_cpu=previous_cpu,
                current_cpu=current_cpu,
                elapsed_seconds=elapsed,
            )
            metrics_file.write(json.dumps(metrics, sort_keys=True) + "\n")
            metrics_file.flush()

            previous_net = current_net
            previous_cpu = current_cpu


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
    host_ip: str,
    packets: list[Any],
    previous_net: dict[str, int],
    current_net: dict[str, int],
    previous_cpu: tuple[int, int],
    current_cpu: tuple[int, int],
    elapsed_seconds: float,
) -> dict[str, Any]:
    """Build one JSON-serializable host metrics sample."""

    protocol_counts: Counter[str] = Counter()
    inbound_sources: Counter[str] = Counter()

    for packet in packets:
        if IP not in packet:
            continue

        ip_packet = packet[IP]
        protocol_counts[_protocol_name(packet)] += 1

        if ip_packet.dst == host_ip:
            inbound_sources[ip_packet.src] += 1

    rx_delta = max(current_net["rx_bytes"] - previous_net["rx_bytes"], 0)
    tx_delta = max(current_net["tx_bytes"] - previous_net["tx_bytes"], 0)

    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "node_name": node_name,
        "host_ip": host_ip,
        "rx_bps": (rx_delta * 8) / elapsed_seconds,
        "tx_bps": (tx_delta * 8) / elapsed_seconds,
        "connection_count": _count_connections(),
        "unique_sources": len(inbound_sources),
        "top_sources": dict(inbound_sources.most_common(10)),
        "protocol_distribution": dict(protocol_counts),
        "cpu_percent": _cpu_percent(previous_cpu, current_cpu),
        "memory_percent": _memory_percent(),
        "sample_seconds": elapsed_seconds,
        "packet_count": sum(protocol_counts.values()),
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


def _read_interface_counters(interface: str) -> dict[str, int]:
    """Read byte counters from sysfs for one network interface."""

    statistics_path = Path("/sys/class/net") / interface / "statistics"

    try:
        rx_bytes = int((statistics_path / "rx_bytes").read_text().strip())
        tx_bytes = int((statistics_path / "tx_bytes").read_text().strip())
    except OSError:
        rx_bytes = 0
        tx_bytes = 0

    return {"rx_bytes": rx_bytes, "tx_bytes": tx_bytes}


def _read_cpu_times() -> tuple[int, int]:
    """Return total and idle CPU ticks from /proc/stat."""

    try:
        fields = Path("/proc/stat").read_text().splitlines()[0].split()[1:]
    except OSError:
        return (0, 0)

    values = [int(value) for value in fields]
    idle = values[3] + values[4]
    total = sum(values)

    return (total, idle)


def _cpu_percent(
    previous_cpu: tuple[int, int],
    current_cpu: tuple[int, int],
) -> float:
    """Compute CPU usage percentage between two /proc/stat samples."""

    previous_total, previous_idle = previous_cpu
    current_total, current_idle = current_cpu

    total_delta = current_total - previous_total
    idle_delta = current_idle - previous_idle

    if total_delta <= 0:
        return 0.0

    return max(0.0, min(100.0, 100.0 * (1 - idle_delta / total_delta)))


def _memory_percent() -> float:
    """Compute memory usage percentage from /proc/meminfo."""

    try:
        meminfo = Path("/proc/meminfo").read_text().splitlines()
    except OSError:
        return 0.0

    values: dict[str, int] = {}
    for line in meminfo:
        key, raw_value = line.split(":", maxsplit=1)
        values[key] = int(raw_value.strip().split()[0])

    total = values.get("MemTotal", 0)
    available = values.get("MemAvailable", 0)

    if total <= 0:
        return 0.0

    return max(0.0, min(100.0, 100.0 * (1 - available / total)))


def _count_connections() -> int:
    """Count TCP and UDP socket entries visible in /proc/net."""

    return sum(
        _count_proc_net_entries(Path(proc_file))
        for proc_file in (
            "/proc/net/tcp",
            "/proc/net/tcp6",
            "/proc/net/udp",
            "/proc/net/udp6",
        )
    )


def _count_proc_net_entries(path: Path) -> int:
    """Count non-header rows in one /proc/net socket table."""

    try:
        lines = path.read_text().splitlines()
    except OSError:
        return 0

    return max(len(lines) - 1, 0)


if __name__ == "__main__":
    main()
