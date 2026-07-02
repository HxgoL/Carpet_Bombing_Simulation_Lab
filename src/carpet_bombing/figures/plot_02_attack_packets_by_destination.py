"""Figure 02: attack packet distribution across destination IPs."""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "carpet_bombing_matplotlib"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


DEFAULT_INPUT = Path("data/processed/packet_level_carpet_bombing.csv")
DEFAULT_OUTPUT = Path("docs/figures/pcap_dataset/02_attack_packets_by_destination.png")


def load_attack_distribution(input_csv: Path) -> pd.DataFrame:
    columns = ["label", "dst_ip", "dst_host_index", "is_target_prefix_dst"]
    packets = pd.read_csv(input_csv, usecols=columns)
    attack = packets[
        (packets["label"] == "CARPET_BOMBING")
        & (packets["is_target_prefix_dst"] == True)  # noqa: E712
    ].copy()

    distribution = (
        attack.groupby(["dst_host_index", "dst_ip"], observed=True)
        .size()
        .reset_index(name="packet_count")
        .sort_values("dst_host_index")
    )
    distribution["dst_host_index"] = distribution["dst_host_index"].astype(int)
    return distribution


def plot_attack_distribution(distribution: pd.DataFrame, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)

    min_count = int(distribution["packet_count"].min())
    max_count = int(distribution["packet_count"].max())
    destination_count = int(distribution["dst_ip"].nunique())
    total_packets = int(distribution["packet_count"].sum())

    fig, ax = plt.subplots(figsize=(13, 5), constrained_layout=True)
    ax.bar(
        distribution["dst_host_index"],
        distribution["packet_count"],
        color="#D62728",
        alpha=0.82,
        width=0.9,
        label="Paquets d'attaque",
    )
    ax.axhline(min_count, color="#222222", linestyle="--", linewidth=1, alpha=0.75, label=f"Min = {min_count}")
    ax.axhline(max_count, color="#555555", linestyle=":", linewidth=1.2, alpha=0.85, label=f"Max = {max_count}")

    ax.text(
        0.99,
        0.93,
        f"{total_packets:,} paquets UDP\n{destination_count} destinations\nécart max = {max_count - min_count} paquet",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=10,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": "white", "edgecolor": "#DDDDDD", "alpha": 0.92},
    )

    ax.set_title("Répartition des paquets d'attaque par destination")
    ax.set_xlabel("Adresse destination dans le préfixe 198.51.100.0/24")
    ax.set_ylabel("Nombre de paquets")
    ax.set_xlim(0, 255)
    ax.set_ylim(0, max_count * 1.18)
    ax.set_xticks([1, 32, 64, 96, 128, 160, 192, 224, 254])
    ax.set_xticklabels([f".{value}" for value in [1, 32, 64, 96, 128, 160, 192, 224, 254]])
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(loc="upper left")

    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 02: attack packets by destination.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Packet-level CSV.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output PNG path.")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    distribution = load_attack_distribution(args.input)
    plot_attack_distribution(distribution, args.output)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
