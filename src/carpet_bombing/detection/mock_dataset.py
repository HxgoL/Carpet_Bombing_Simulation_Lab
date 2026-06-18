from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd


SCENARIO_TYPES = ("normal", "ddos_single_target", "carpet_bombing")


def generate_mock_dataset(
    scenarios_per_type: int = 24,
    windows_per_scenario: int = 3,
    destination_count: int = 40,
    random_state: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(random_state)
    rows = []
    start_time = datetime(2026, 1, 1)

    for scenario_type in SCENARIO_TYPES:
        for scenario_index in range(scenarios_per_type):
            scenario_id = f"{scenario_type}_{scenario_index:03d}"
            dst_ips = [f"10.0.{scenario_index % 8}.{i + 1}" for i in range(destination_count)]
            victims = _select_victims(rng, scenario_type, dst_ips)

            for window_index in range(windows_per_scenario):
                prefix_fanout = _prefix_fanout(rng, scenario_type)
                entropy = _destination_entropy(rng, scenario_type)
                prefix_total_bps = _prefix_total_bps(rng, scenario_type)
                window_start = start_time + timedelta(minutes=len(rows) // destination_count)

                for dst_ip in dst_ips:
                    is_victim = int(dst_ip in victims)
                    metrics = _generate_metrics(rng, scenario_type, is_victim)
                    rows.append(
                        {
                            "scenario_id": scenario_id,
                            "scenario_type": scenario_type,
                            "window_start": window_start,
                            "dst_ip": dst_ip,
                            **metrics,
                            "prefix_total_bps": prefix_total_bps,
                            "prefix_fanout": prefix_fanout,
                            "destination_entropy": entropy,
                            "label_is_victim": is_victim,
                        }
                    )

    return pd.DataFrame(rows)


def _select_victims(
    rng: np.random.Generator,
    scenario_type: str,
    dst_ips: list[str],
) -> set[str]:
    if scenario_type == "ddos_single_target":
        return {str(rng.choice(dst_ips))}
    if scenario_type == "carpet_bombing":
        victim_count = int(rng.integers(8, 16))
        return set(rng.choice(dst_ips, size=victim_count, replace=False))
    return set()


def _generate_metrics(
    rng: np.random.Generator,
    scenario_type: str,
    is_victim: int,
) -> dict[str, float | int]:
    if scenario_type == "ddos_single_target" and is_victim:
        packet_count = int(rng.integers(8000, 18000))
        unique_src_ip = int(rng.integers(300, 900))
        unique_src_port = int(rng.integers(1500, 5000))
        udp_ratio = float(rng.uniform(0.55, 0.9))
    elif scenario_type == "carpet_bombing" and is_victim:
        packet_count = int(rng.integers(1200, 4200))
        unique_src_ip = int(rng.integers(120, 500))
        unique_src_port = int(rng.integers(500, 2200))
        udp_ratio = float(rng.uniform(0.45, 0.85))
    else:
        active = scenario_type != "normal" or rng.random() < 0.35
        packet_count = int(rng.integers(20, 450) if active else rng.integers(0, 20))
        unique_src_ip = int(rng.integers(1, 30) if active else rng.integers(0, 4))
        unique_src_port = int(rng.integers(1, 120) if active else rng.integers(0, 8))
        udp_ratio = float(rng.uniform(0.05, 0.45))

    mean_packet_len = float(rng.uniform(180, 900))
    syn_ratio = float(rng.uniform(0.05, 0.35))
    icmp_ratio = float(rng.uniform(0.0, max(0.02, 1.0 - udp_ratio - syn_ratio)))
    syn_count = int(packet_count * syn_ratio)
    byte_count = int(packet_count * mean_packet_len)

    return {
        "packet_count": packet_count,
        "byte_count": byte_count,
        "unique_src_ip": unique_src_ip,
        "unique_src_port": unique_src_port,
        "syn_count": syn_count,
        "syn_ratio": syn_ratio,
        "udp_ratio": udp_ratio,
        "icmp_ratio": icmp_ratio,
        "mean_packet_len": mean_packet_len,
    }


def _prefix_total_bps(rng: np.random.Generator, scenario_type: str) -> int:
    ranges = {
        "normal": (50_000, 900_000),
        "ddos_single_target": (8_000_000, 35_000_000),
        "carpet_bombing": (6_000_000, 24_000_000),
    }
    low, high = ranges[scenario_type]
    return int(rng.integers(low, high))


def _prefix_fanout(rng: np.random.Generator, scenario_type: str) -> int:
    ranges = {
        "normal": (2, 14),
        "ddos_single_target": (4, 18),
        "carpet_bombing": (22, 40),
    }
    low, high = ranges[scenario_type]
    return int(rng.integers(low, high))


def _destination_entropy(rng: np.random.Generator, scenario_type: str) -> float:
    ranges = {
        "normal": (0.4, 1.8),
        "ddos_single_target": (0.2, 1.3),
        "carpet_bombing": (2.4, 4.5),
    }
    low, high = ranges[scenario_type]
    return float(rng.uniform(low, high))
