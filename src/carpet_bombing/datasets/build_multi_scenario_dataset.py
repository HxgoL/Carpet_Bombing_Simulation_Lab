"""Build leakage-safe train, validation, and test scenario datasets."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from carpet_bombing.datasets.aggregate_window_features import aggregate_windows
from carpet_bombing.datasets.generate_carpet_bombing_scenario import (
    generate_scenario,
)


SPLIT_RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}
DEFAULT_SCENARIO_COUNTS = {"train": 70, "validation": 15, "test": 15}


@dataclass(frozen=True)
class ScenarioConfig:
    attack_start_seconds: int
    attack_end_seconds: int
    attacker_count: int
    victims_per_rotation: int
    benign_server_count: int
    rotation_seconds: int
    attack_intensity: float


def stratified_flow_split(
    frame: pd.DataFrame,
    *,
    random_seed: int = 42,
) -> dict[str, pd.DataFrame]:
    """Split source flows by class before any scenario transformation."""
    if "binary_label" not in frame.columns:
        raise ValueError("Missing required column: binary_label")

    rng = np.random.default_rng(random_seed)
    working = frame.copy().reset_index(drop=True)
    working["source_row_id"] = np.arange(len(working))
    split_parts: dict[str, list[pd.DataFrame]] = {
        name: [] for name in SPLIT_RATIOS
    }

    for _, class_rows in working.groupby(
        working["binary_label"].astype(str).str.upper(),
        sort=True,
    ):
        shuffled = class_rows.iloc[rng.permutation(len(class_rows))]
        train_end = int(len(shuffled) * SPLIT_RATIOS["train"])
        validation_end = train_end + int(
            len(shuffled) * SPLIT_RATIOS["validation"]
        )
        split_parts["train"].append(shuffled.iloc[:train_end])
        split_parts["validation"].append(shuffled.iloc[train_end:validation_end])
        split_parts["test"].append(shuffled.iloc[validation_end:])

    return {
        name: pd.concat(parts, ignore_index=True)
        .sample(frac=1, random_state=random_seed)
        .reset_index(drop=True)
        for name, parts in split_parts.items()
    }


def draw_scenario_config(rng: np.random.Generator) -> ScenarioConfig:
    """Draw a valid scenario whose victim rotations fit inside one /24."""
    while True:
        attack_start = int(rng.choice([600, 900, 1_200]))
        attack_duration = int(rng.choice([600, 900, 1_200, 1_800]))
        victims_per_rotation = int(rng.choice([8, 16, 32]))
        benign_server_count = int(rng.choice([8, 16]))
        rotation_seconds = int(rng.choice([120, 300, 600]))
        rotation_count = int(np.ceil(attack_duration / rotation_seconds))
        required_hosts = (
            rotation_count * victims_per_rotation + benign_server_count
        )
        if attack_start + attack_duration <= 3_600 and required_hosts <= 254:
            return ScenarioConfig(
                attack_start_seconds=attack_start,
                attack_end_seconds=attack_start + attack_duration,
                attacker_count=int(rng.choice([32, 64, 128])),
                victims_per_rotation=victims_per_rotation,
                benign_server_count=benign_server_count,
                rotation_seconds=rotation_seconds,
                attack_intensity=float(rng.choice([0.5, 1.0, 2.0])),
            )


def sample_scenario_flows(
    pool: pd.DataFrame,
    *,
    benign_count: int,
    attack_intensity: float,
    random_seed: int,
) -> tuple[pd.DataFrame, int, int]:
    labels = pool["binary_label"].astype(str).str.upper()
    benign_pool = pool.loc[labels.eq("BENIGN")]
    attack_pool = pool.loc[labels.eq("ATTACK")]
    selected_benign_count = min(benign_count, len(benign_pool))
    selected_attack_count = min(
        max(1, int(round(selected_benign_count * attack_intensity))),
        len(attack_pool),
    )
    if selected_benign_count == 0 or selected_attack_count == 0:
        raise ValueError("Each split must contain BENIGN and ATTACK flows")

    benign = benign_pool.sample(
        n=selected_benign_count,
        random_state=random_seed,
        replace=False,
    )
    attack = attack_pool.sample(
        n=selected_attack_count,
        random_state=random_seed + 1,
        replace=False,
    )
    return (
        pd.concat([benign, attack], ignore_index=True).drop(
            columns="source_row_id",
            errors="ignore",
        ),
        selected_benign_count,
        selected_attack_count,
    )


def build_multi_scenario_features(
    base_frame: pd.DataFrame,
    *,
    scenario_counts: dict[str, int] | None = None,
    benign_flows_per_scenario: int = 3_000,
    window_seconds: int = 60,
    random_seed: int = 42,
) -> pd.DataFrame:
    """Generate and aggregate independent scenarios for each dataset split."""
    counts = scenario_counts or DEFAULT_SCENARIO_COUNTS
    pools = stratified_flow_split(base_frame, random_seed=random_seed)
    rng = np.random.default_rng(random_seed)
    all_features = []
    scenario_number = 0

    for split_name in ("train", "validation", "test"):
        for split_scenario_index in range(counts[split_name]):
            config = draw_scenario_config(rng)
            scenario_seed = int(rng.integers(0, 2**31 - 1))
            flows, benign_count, attack_count = sample_scenario_flows(
                pools[split_name],
                benign_count=benign_flows_per_scenario,
                attack_intensity=config.attack_intensity,
                random_seed=scenario_seed,
            )
            scenario_id = f"{split_name}_{split_scenario_index:03d}"
            scenario_start = pd.Timestamp("2019-01-01") + pd.to_timedelta(
                scenario_number, unit="D"
            )
            scenario = generate_scenario(
                flows,
                scenario_start=str(scenario_start),
                duration_seconds=3_600,
                attack_start_seconds=config.attack_start_seconds,
                attack_end_seconds=config.attack_end_seconds,
                victim_prefix="10.20.1.0/24",
                victims_per_rotation=config.victims_per_rotation,
                benign_server_count=config.benign_server_count,
                rotation_seconds=config.rotation_seconds,
                attacker_prefix="198.51.100.0/24",
                attacker_count=config.attacker_count,
                window_seconds=window_seconds,
                random_seed=scenario_seed,
            )
            features = aggregate_windows(
                scenario,
                window_seconds=window_seconds,
                scenario_start=scenario_start,
                duration_seconds=3_600,
            )
            features.insert(0, "scenario_id", scenario_id)
            features.insert(1, "dataset_split", split_name)
            features["scenario_seed"] = scenario_seed
            features["scenario_attacker_count"] = config.attacker_count
            features["scenario_victims_per_rotation"] = (
                config.victims_per_rotation
            )
            features["scenario_benign_server_count"] = config.benign_server_count
            features["scenario_rotation_seconds"] = config.rotation_seconds
            features["scenario_attack_start_seconds"] = (
                config.attack_start_seconds
            )
            features["scenario_attack_end_seconds"] = config.attack_end_seconds
            features["scenario_benign_flow_count"] = benign_count
            features["scenario_attack_flow_count"] = attack_count
            features["scenario_attack_intensity"] = config.attack_intensity
            features["window_seconds"] = window_seconds
            all_features.append(features)
            scenario_number += 1

    return pd.concat(all_features, ignore_index=True)


def write_feature_datasets(features: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    features.to_csv(output_dir / "multi_scenario_features.csv", index=False)
    for split_name in ("train", "validation", "test"):
        features.loc[features["dataset_split"].eq(split_name)].to_csv(
            output_dir / f"{split_name}_features.csv",
            index=False,
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build split-safe aggregated carpet bombing scenarios."
    )
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--train-scenarios", type=int, default=70)
    parser.add_argument("--validation-scenarios", type=int, default=15)
    parser.add_argument("--test-scenarios", type=int, default=15)
    parser.add_argument("--benign-flows-per-scenario", type=int, default=3_000)
    parser.add_argument("--window-seconds", type=int, default=60)
    parser.add_argument("--random-seed", type=int, default=42)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    base_frame = pd.read_csv(args.input, low_memory=False)
    scenario_counts = {
        "train": args.train_scenarios,
        "validation": args.validation_scenarios,
        "test": args.test_scenarios,
    }
    features = build_multi_scenario_features(
        base_frame,
        scenario_counts=scenario_counts,
        benign_flows_per_scenario=args.benign_flows_per_scenario,
        window_seconds=args.window_seconds,
        random_seed=args.random_seed,
    )
    write_feature_datasets(features, args.output_dir)
    summary = features.groupby(["dataset_split", "scenario_label"]).size()
    print(summary.to_string())
    print(f"Created {len(features)} windows from {features['scenario_id'].nunique()} scenarios")


if __name__ == "__main__":
    main()
