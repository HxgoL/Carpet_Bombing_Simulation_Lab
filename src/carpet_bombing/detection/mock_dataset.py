from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd


SCENARIO_TYPES = (
    "normal",
    "flash_crowd",
    "ddos_single_target",
    "ddos_low_rate",
    "carpet_bombing",
    "carpet_bombing_discreet",
)


def generate_mock_dataset(
    scenarios_per_type: int = 16,
    window_sizes: tuple[int, ...] = (30, 60, 120),
    destination_count: int = 50,
    random_state: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(random_state)
    rows = []
    start_time = datetime(2026, 1, 1)
    window_index = 0

    for scenario_type in SCENARIO_TYPES:
        for scenario_index in range(scenarios_per_type):
            scenario_id = f"{scenario_type}_{scenario_index:03d}"
            dst_ips = [f"10.{scenario_index % 16}.{i // 255}.{i % 255 + 1}" for i in range(destination_count)]
            victims = _select_victims(rng, scenario_type, dst_ips)
            hot_benign = _select_hot_benign(rng, scenario_type, dst_ips, victims)

            for window_size in window_sizes:
                window_start = start_time + timedelta(seconds=window_index * window_size)
                window_rows = [
                    {
                        "scenario_id": scenario_id,
                        "scenario_type": scenario_type,
                        "window_start": window_start,
                        "window_size_seconds": window_size,
                        "dst_ip": dst_ip,
                        **_generate_metrics(
                            rng,
                            scenario_type,
                            dst_ip in victims,
                            dst_ip in hot_benign,
                            window_size,
                        ),
                        "label_is_victim": int(dst_ip in victims),
                    }
                    for dst_ip in dst_ips
                ]
                rows.extend(_add_prefix_metrics(window_rows, window_size))
                window_index += 1

    return pd.DataFrame(rows)


def _select_victims(
    rng: np.random.Generator,
    scenario_type: str,
    dst_ips: list[str],
) -> set[str]:
    if scenario_type == "ddos_single_target":
        return {str(rng.choice(dst_ips))}
    if scenario_type == "ddos_low_rate":
        return set(rng.choice(dst_ips, size=2, replace=False))
    if scenario_type == "carpet_bombing":
        return set(rng.choice(dst_ips, size=int(rng.integers(10, 20)), replace=False))
    if scenario_type == "carpet_bombing_discreet":
        return set(rng.choice(dst_ips, size=int(rng.integers(5, 12)), replace=False))
    return set()


def _select_hot_benign(
    rng: np.random.Generator,
    scenario_type: str,
    dst_ips: list[str],
    victims: set[str],
) -> set[str]:
    available = [ip for ip in dst_ips if ip not in victims]
    if scenario_type == "flash_crowd":
        return set(rng.choice(available, size=int(rng.integers(4, 10)), replace=False))
    if scenario_type in {"normal", "ddos_low_rate", "carpet_bombing_discreet"}:
        return set(rng.choice(available, size=int(rng.integers(1, 4)), replace=False))
    return set()


def _generate_metrics(
    rng: np.random.Generator,
    scenario_type: str,
    is_victim: bool,
    is_hot_benign: bool,
    window_size: int,
) -> dict[str, float | int]:
    profile = _traffic_profile(scenario_type, is_victim, is_hot_benign)
    packet_rate = _jitter(rng, profile["packet_rate"], profile["noise"])
    src_rate = _jitter(rng, profile["src_rate"], profile["noise"])
    port_rate = _jitter(rng, profile["port_rate"], profile["noise"])

    packet_count = int(max(0, rng.poisson(packet_rate * window_size)))
    unique_src_ip = int(max(0, rng.poisson(src_rate * window_size)))
    unique_src_port = int(max(0, rng.poisson(port_rate * window_size)))
    mean_packet_len = float(np.clip(rng.normal(profile["packet_len"], 160), 80, 1500))

    udp_ratio = _bounded_normal(rng, profile["udp_ratio"], 0.16)
    syn_ratio = _bounded_normal(rng, profile["syn_ratio"], 0.09)
    icmp_ratio = _bounded_normal(rng, profile["icmp_ratio"], 0.05)
    ratio_total = max(1.0, udp_ratio + syn_ratio + icmp_ratio)

    udp_ratio /= ratio_total
    syn_ratio /= ratio_total
    icmp_ratio /= ratio_total

    return {
        "packet_count": packet_count,
        "byte_count": int(packet_count * mean_packet_len),
        "unique_src_ip": unique_src_ip,
        "unique_src_port": unique_src_port,
        "syn_count": int(packet_count * syn_ratio),
        "syn_ratio": syn_ratio,
        "udp_ratio": udp_ratio,
        "icmp_ratio": icmp_ratio,
        "mean_packet_len": mean_packet_len,
    }


def _traffic_profile(
    scenario_type: str,
    is_victim: bool,
    is_hot_benign: bool,
) -> dict[str, float]:
    if is_hot_benign:
        return _profile(18, 85, 1.0, 4.0, 4.0, 18.0, 0.35, 0.55, 0.05, 520, 0.45)
    if scenario_type == "ddos_single_target" and is_victim:
        return _profile(90, 240, 4.0, 12.0, 12.0, 55.0, 0.55, 0.8, 0.03, 480, 0.28)
    if scenario_type == "ddos_low_rate" and is_victim:
        return _profile(14, 58, 0.8, 4.5, 3.0, 18.0, 0.35, 0.65, 0.05, 620, 0.55)
    if scenario_type == "carpet_bombing" and is_victim:
        return _profile(20, 90, 1.8, 7.5, 5.0, 30.0, 0.45, 0.75, 0.04, 560, 0.42)
    if scenario_type == "carpet_bombing_discreet" and is_victim:
        return _profile(8, 36, 0.5, 3.0, 1.5, 12.0, 0.28, 0.58, 0.06, 650, 0.62)
    if scenario_type in {"ddos_single_target", "ddos_low_rate", "carpet_bombing", "carpet_bombing_discreet"}:
        return _profile(1, 24, 0.05, 1.4, 0.05, 4.0, 0.12, 0.45, 0.03, 540, 0.7)
    return _profile(0.2, 14, 0.02, 1.2, 0.02, 3.5, 0.08, 0.42, 0.03, 600, 0.8)


def _profile(
    packet_low: float,
    packet_high: float,
    src_low: float,
    src_high: float,
    port_low: float,
    port_high: float,
    syn_ratio: float,
    udp_ratio: float,
    icmp_ratio: float,
    packet_len: float,
    noise: float,
) -> dict[str, float]:
    return {
        "packet_rate": (packet_low + packet_high) / 2,
        "src_rate": (src_low + src_high) / 2,
        "port_rate": (port_low + port_high) / 2,
        "syn_ratio": syn_ratio,
        "udp_ratio": udp_ratio,
        "icmp_ratio": icmp_ratio,
        "packet_len": packet_len,
        "noise": noise,
    }


def _add_prefix_metrics(rows: list[dict[str, object]], window_size: int) -> list[dict[str, object]]:
    packet_counts = np.array([int(row["packet_count"]) for row in rows], dtype=float)
    byte_counts = np.array([int(row["byte_count"]) for row in rows], dtype=float)
    total_packets = packet_counts.sum()

    prefix_total_bps = int(byte_counts.sum() * 8 / window_size)
    prefix_fanout = int((packet_counts > max(20, total_packets * 0.005)).sum())
    destination_entropy = _entropy(packet_counts)

    for row in rows:
        row["prefix_total_bps"] = prefix_total_bps
        row["prefix_fanout"] = prefix_fanout
        row["destination_entropy"] = destination_entropy
    return rows


def _jitter(rng: np.random.Generator, value: float, sigma: float) -> float:
    return float(value * rng.lognormal(mean=0.0, sigma=sigma))


def _bounded_normal(rng: np.random.Generator, mean: float, std: float) -> float:
    return float(np.clip(rng.normal(mean, std), 0.0, 1.0))


def _entropy(values: np.ndarray) -> float:
    total = values.sum()
    if total <= 0:
        return 0.0
    probabilities = values[values > 0] / total
    return float(-(probabilities * np.log2(probabilities)).sum())
