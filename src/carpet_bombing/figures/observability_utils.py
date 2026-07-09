"""Shared helpers for observability-oriented dataset figures."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


DEFAULT_PACKET_CSV_DIR = Path("data/processed/dataset_carpet_bombing")
DEFAULT_RAW_DATASET_DIR = Path("data/raw/dataset_carpet_bombing")
DEFAULT_FIGURE_DIR = Path("docs/figures/pcap_dataset")

PVR_LEVELS = [1.0, 0.5, 0.2, 0.1, 0.05, 0.01]
AUR_LEVELS = [1.0, 0.5, 0.2, 0.1]


def stable_hash(value: str, seed: str) -> str:
    return hashlib.sha256(f"{seed}:{value}".encode("utf-8")).hexdigest()


def deterministic_subset(values: list[str], fraction: float, seed: str) -> set[str]:
    if not values:
        return set()
    count = round(len(values) * fraction)
    if fraction > 0:
        count = max(1, count)
    count = min(len(values), count)
    ordered = sorted(values, key=lambda value: stable_hash(value, seed))
    return set(ordered[:count])


def packet_csv_paths(input_dir: Path = DEFAULT_PACKET_CSV_DIR) -> list[Path]:
    return sorted(input_dir.glob("*_packets.csv"))


def load_attack_packets(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(
        path,
        usecols=[
            "dataset_variant",
            "protocol_scenario",
            "target_count",
            "label",
            "dst_ip",
            "is_target_destination",
        ],
    )
    return frame[(frame["label"] == "CARPET_BOMBING") & (frame["is_target_destination"] == True)].copy()  # noqa: E712


def load_target_list(raw_dataset_dir: Path, protocol: str, target_count: int) -> list[str]:
    protocol = protocol.lower()
    path = raw_dataset_dir / f"{protocol}_final" / "metadata" / f"{protocol}_{target_count}_targets.csv"
    frame = pd.read_csv(path)
    return frame["target_ip"].astype(str).tolist()
