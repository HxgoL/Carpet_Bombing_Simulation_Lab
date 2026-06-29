"""Build a small balanced CICDDoS2019 dataset from large CSV files."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


DEFAULT_COLUMNS_TO_DROP = ("Unnamed: 0",)


def find_label_column(columns: list[str]) -> str:
    for column in columns:
        if column.strip().lower() == "label":
            return column
    raise ValueError("No Label column found in the input CSV files")


def update_reservoir(
    reservoir: pd.DataFrame,
    candidates: pd.DataFrame,
    *,
    target_size: int,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Keep a uniform reservoir sample while processing successive chunks."""
    if candidates.empty:
        return reservoir

    candidates = candidates.copy()
    candidates["_sample_key"] = rng.random(len(candidates))
    combined = pd.concat([reservoir, candidates], ignore_index=True)
    return combined.nsmallest(target_size, "_sample_key")


def build_balanced_sample(
    input_dir: Path,
    output_path: Path,
    *,
    benign_count: int = 50_000,
    attack_count: int = 50_000,
    attack_label: str = "UDP",
    chunksize: int = 100_000,
    random_seed: int = 42,
) -> pd.DataFrame:
    """Sample benign and attack flows from all CSV files in a directory."""
    csv_paths = sorted(input_dir.glob("*.csv"))
    if not csv_paths:
        raise ValueError(f"No CSV files found in {input_dir}")

    rng = np.random.default_rng(random_seed)
    benign_reservoir = pd.DataFrame()
    attack_reservoir = pd.DataFrame()

    for csv_path in csv_paths:
        header = pd.read_csv(csv_path, nrows=0)
        label_column = find_label_column(list(header.columns))

        for chunk in pd.read_csv(csv_path, chunksize=chunksize, low_memory=False):
            normalized_labels = chunk[label_column].astype(str).str.strip().str.upper()
            chunk["source_file"] = csv_path.name

            benign_reservoir = update_reservoir(
                benign_reservoir,
                chunk.loc[normalized_labels == "BENIGN"],
                target_size=benign_count,
                rng=rng,
            )
            attack_reservoir = update_reservoir(
                attack_reservoir,
                chunk.loc[normalized_labels == attack_label.upper()],
                target_size=attack_count,
                rng=rng,
            )

    if len(benign_reservoir) < benign_count:
        raise ValueError(
            f"Only {len(benign_reservoir)} BENIGN rows found; {benign_count} required"
        )
    if len(attack_reservoir) < attack_count:
        raise ValueError(
            f"Only {len(attack_reservoir)} {attack_label} rows found; "
            f"{attack_count} required"
        )

    benign_reservoir["binary_label"] = "BENIGN"
    attack_reservoir["binary_label"] = "ATTACK"
    result = pd.concat([benign_reservoir, attack_reservoir], ignore_index=True)
    result = result.drop(columns=["_sample_key", *DEFAULT_COLUMNS_TO_DROP], errors="ignore")
    result = result.sample(frac=1, random_state=random_seed).reset_index(drop=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output_path, index=False)
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create a balanced CICDDoS2019 sample for carpet bombing experiments."
    )
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--benign-count", type=int, default=50_000)
    parser.add_argument("--attack-count", type=int, default=50_000)
    parser.add_argument("--attack-label", default="UDP")
    parser.add_argument("--chunksize", type=int, default=100_000)
    parser.add_argument("--random-seed", type=int, default=42)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = build_balanced_sample(
        args.input_dir,
        args.output,
        benign_count=args.benign_count,
        attack_count=args.attack_count,
        attack_label=args.attack_label,
        chunksize=args.chunksize,
        random_seed=args.random_seed,
    )
    print(f"Created {args.output} with {len(result)} rows")
    print(result["binary_label"].value_counts().to_string())


if __name__ == "__main__":
    main()

