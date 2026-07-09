"""Figure 12: fraction of attack packets visible under controlled PVR levels."""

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

from carpet_bombing.figures.observability_utils import (
    DEFAULT_FIGURE_DIR,
    DEFAULT_PACKET_CSV_DIR,
    PVR_LEVELS,
    deterministic_subset,
    load_attack_packets,
    packet_csv_paths,
)


DEFAULT_OUTPUT = DEFAULT_FIGURE_DIR / "12_visible_attack_fraction_by_pvr.png"


def compute_visible_fraction(input_dir: Path) -> pd.DataFrame:
    rows = []
    for path in packet_csv_paths(input_dir):
        attack = load_attack_packets(path)
        targets = sorted(attack["dst_ip"].dropna().astype(str).unique())
        total_packets = len(attack)
        for pvr in PVR_LEVELS:
            observable_targets = deterministic_subset(targets, pvr, f"{path.stem}:{pvr}")
            visible_packets = int(attack["dst_ip"].astype(str).isin(observable_targets).sum())
            rows.append(
                {
                    "protocol_scenario": attack["protocol_scenario"].iloc[0],
                    "target_count": int(attack["target_count"].iloc[0]),
                    "pvr": pvr,
                    "visible_packet_fraction": visible_packets / total_packets,
                }
            )
    return pd.DataFrame(rows)


def plot_visible_fraction(results: pd.DataFrame, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    colors = {50: "#2CA02C", 100: "#1F77B4", 200: "#D62728"}
    fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(12, 5), sharey=True, constrained_layout=True)
    for ax, protocol in zip(axes, ["UDP", "HTTP"], strict=True):
        data = results[results["protocol_scenario"] == protocol]
        for target_count, group in data.groupby("target_count", observed=True):
            group = group.sort_values("pvr")
            ax.plot(group["pvr"], group["visible_packet_fraction"], marker="o", linewidth=2.1, color=colors[int(target_count)], label=f"{int(target_count)} destinations")
        reference_x = sorted(results["pvr"].unique())
        ax.plot(reference_x, reference_x, color="#111111", linestyle="--", linewidth=2.4, label="Référence y=x", zorder=5)
        ax.set_title(protocol)
        ax.set_xlabel("PVR configure")
        ax.set_xscale("log")
        ax.set_xlim(0.008, 1.1)
        ax.grid(True, alpha=0.25)
        ax.legend(loc="upper left")
    axes[0].set_ylabel("Fraction des paquets d'attaque visibles")
    fig.suptitle("Effet du Prefix Visibility Ratio sur le trafic d'attaque observable")
    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 12: visible attack fraction by PVR.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_PACKET_CSV_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    results = compute_visible_fraction(args.input_dir)
    plot_visible_fraction(results, args.output)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
