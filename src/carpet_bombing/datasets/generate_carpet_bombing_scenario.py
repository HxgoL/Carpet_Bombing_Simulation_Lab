"""Generate a time-based carpet bombing scenario from the balanced sample."""

from __future__ import annotations

import argparse
import ipaddress
import math
from pathlib import Path

import numpy as np
import pandas as pd


COLUMN_NAMES = {
    "flow_id": "flow id",
    "source_ip": "source ip",
    "source_port": "source port",
    "destination_ip": "destination ip",
    "destination_port": "destination port",
    "protocol": "protocol",
    "timestamp": "timestamp",
}


def find_columns(frame: pd.DataFrame) -> dict[str, str]:
    normalized = {str(column).strip().lower(): str(column) for column in frame.columns}
    missing = [name for name in COLUMN_NAMES.values() if name not in normalized]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    return {key: normalized[name] for key, name in COLUMN_NAMES.items()}


def network_hosts(cidr: str) -> list[str]:
    return [str(address) for address in ipaddress.ip_network(cidr, strict=False).hosts()]


def random_timestamps(
    rng: np.random.Generator,
    start: pd.Timestamp,
    count: int,
    start_offset_seconds: int,
    end_offset_seconds: int,
) -> pd.DatetimeIndex:
    if end_offset_seconds <= start_offset_seconds:
        raise ValueError("Timestamp interval end must be greater than its start")
    offsets = rng.integers(
        start_offset_seconds * 1_000_000,
        end_offset_seconds * 1_000_000,
        size=count,
    )
    return start + pd.to_timedelta(offsets, unit="us")


def generate_scenario(
    frame: pd.DataFrame,
    *,
    scenario_start: str = "2018-11-04 00:00:00",
    duration_seconds: int = 3_600,
    attack_start_seconds: int = 900,
    attack_end_seconds: int = 2_700,
    victim_prefix: str = "10.20.1.0/24",
    victims_per_rotation: int = 32,
    benign_server_count: int = 16,
    rotation_seconds: int = 300,
    attacker_prefix: str = "198.51.100.0/24",
    attacker_count: int = 128,
    window_seconds: int = 60,
    random_seed: int = 42,
) -> pd.DataFrame:
    """Return flows placed in a deterministic carpet bombing timeline."""
    if "binary_label" not in frame.columns:
        raise ValueError("Missing required column: binary_label")
    if not 0 <= attack_start_seconds < attack_end_seconds <= duration_seconds:
        raise ValueError("Attack interval must be inside the scenario duration")
    if min(
        victims_per_rotation,
        benign_server_count,
        rotation_seconds,
        attacker_count,
        window_seconds,
    ) <= 0:
        raise ValueError("Scenario counts and durations must be positive")

    columns = find_columns(frame)
    result = frame.copy()
    rng = np.random.default_rng(random_seed)
    start = pd.Timestamp(scenario_start)

    attack_mask = result["binary_label"].astype(str).str.upper().eq("ATTACK")
    benign_mask = result["binary_label"].astype(str).str.upper().eq("BENIGN")
    if not attack_mask.any() or not benign_mask.any():
        raise ValueError("The input must contain both ATTACK and BENIGN flows")

    result["original_flow_id"] = result[columns["flow_id"]]
    result["original_source_ip"] = result[columns["source_ip"]]
    result["original_destination_ip"] = result[columns["destination_ip"]]
    result["original_timestamp"] = result[columns["timestamp"]]

    result.loc[benign_mask, columns["timestamp"]] = random_timestamps(
        rng,
        start,
        int(benign_mask.sum()),
        0,
        duration_seconds,
    ).astype(str)
    result.loc[attack_mask, columns["timestamp"]] = random_timestamps(
        rng,
        start,
        int(attack_mask.sum()),
        attack_start_seconds,
        attack_end_seconds,
    ).astype(str)
    parsed_timestamps = pd.to_datetime(result[columns["timestamp"]])

    victim_hosts = network_hosts(victim_prefix)
    rotation_count = math.ceil(
        (attack_end_seconds - attack_start_seconds) / rotation_seconds
    )
    required_victims = rotation_count * victims_per_rotation
    if required_victims + benign_server_count > len(victim_hosts):
        raise ValueError(
            f"Victim prefix provides {len(victim_hosts)} hosts, "
            f"but {required_victims + benign_server_count} are required"
        )
    benign_servers = victim_hosts[-benign_server_count:]

    attacker_hosts = network_hosts(attacker_prefix)
    if attacker_count > len(attacker_hosts):
        raise ValueError(
            f"Attacker prefix provides {len(attacker_hosts)} hosts, "
            f"but {attacker_count} were requested"
        )
    attacker_hosts = attacker_hosts[:attacker_count]

    attack_timestamps = parsed_timestamps.loc[attack_mask]
    elapsed_attack_seconds = (
        attack_timestamps - start - pd.to_timedelta(attack_start_seconds, unit="s")
    ).dt.total_seconds()
    rotation_ids = (elapsed_attack_seconds // rotation_seconds).astype(int)

    attack_indices = result.index[attack_mask]
    selected_victims = []
    for rotation_id in rotation_ids:
        group_start = rotation_id * victims_per_rotation
        group = victim_hosts[group_start : group_start + victims_per_rotation]
        selected_victims.append(group[int(rng.integers(0, len(group)))])

    result.loc[attack_indices, columns["source_ip"]] = rng.choice(
        attacker_hosts,
        size=len(attack_indices),
    )
    result.loc[attack_indices, columns["destination_ip"]] = selected_victims
    benign_indices = result.index[benign_mask]
    result.loc[benign_indices, columns["destination_ip"]] = rng.choice(
        benign_servers,
        size=len(benign_indices),
    )

    result["scenario_label"] = "BENIGN"
    result["is_carpet_bombing"] = 0
    result["victim_rotation_id"] = -1
    result.loc[attack_indices, "scenario_label"] = "CARPET_BOMBING"
    result.loc[attack_indices, "is_carpet_bombing"] = 1
    result.loc[attack_indices, "victim_rotation_id"] = rotation_ids.to_numpy()
    result["scenario_window_id"] = (
        (parsed_timestamps - start).dt.total_seconds() // window_seconds
    ).astype(int)
    result["victim_prefix"] = victim_prefix

    result[columns["flow_id"]] = (
        result[columns["source_ip"]].astype(str)
        + "-"
        + result[columns["destination_ip"]].astype(str)
        + "-"
        + result[columns["source_port"]].astype(str)
        + "-"
        + result[columns["destination_port"]].astype(str)
        + "-"
        + result[columns["protocol"]].astype(str)
    )

    result[columns["timestamp"]] = parsed_timestamps
    return result.sort_values(columns["timestamp"]).reset_index(drop=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a carpet bombing scenario.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scenario-start", default="2018-11-04 00:00:00")
    parser.add_argument("--duration-seconds", type=int, default=3_600)
    parser.add_argument("--attack-start-seconds", type=int, default=900)
    parser.add_argument("--attack-end-seconds", type=int, default=2_700)
    parser.add_argument("--victim-prefix", default="10.20.1.0/24")
    parser.add_argument("--victims-per-rotation", type=int, default=32)
    parser.add_argument("--benign-server-count", type=int, default=16)
    parser.add_argument("--rotation-seconds", type=int, default=300)
    parser.add_argument("--attacker-prefix", default="198.51.100.0/24")
    parser.add_argument("--attacker-count", type=int, default=128)
    parser.add_argument("--window-seconds", type=int, default=60)
    parser.add_argument("--random-seed", type=int, default=42)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    frame = pd.read_csv(args.input, low_memory=False)
    scenario = generate_scenario(
        frame,
        scenario_start=args.scenario_start,
        duration_seconds=args.duration_seconds,
        attack_start_seconds=args.attack_start_seconds,
        attack_end_seconds=args.attack_end_seconds,
        victim_prefix=args.victim_prefix,
        victims_per_rotation=args.victims_per_rotation,
        benign_server_count=args.benign_server_count,
        rotation_seconds=args.rotation_seconds,
        attacker_prefix=args.attacker_prefix,
        attacker_count=args.attacker_count,
        window_seconds=args.window_seconds,
        random_seed=args.random_seed,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    scenario.to_csv(args.output, index=False)
    print(f"Created {args.output} with {len(scenario)} rows")
    print(scenario["scenario_label"].value_counts().to_string())


if __name__ == "__main__":
    main()
