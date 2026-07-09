"""Figure 03: compare active attacked destinations over time."""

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


DEFAULT_INPUT_DIR = Path("data/processed/dataset_carpet_bombing")
DEFAULT_OUTPUT = Path("docs/figures/pcap_dataset/03_active_destinations_over_time.png")


def load_active_targets(input_dir: Path, bin_seconds: float) -> pd.DataFrame:
    rows = []
    for path in sorted(input_dir.glob("*_packets.csv")):
        frame = pd.read_csv(
            path,
            usecols=[
                "dataset_variant",
                "protocol_scenario",
                "target_count",
                "label",
                "relative_time_seconds",
                "dst_ip",
                "is_target_destination",
            ],
        )
        attack = frame[(frame["label"] == "CARPET_BOMBING") & (frame["is_target_destination"] == True)].copy()  # noqa: E712
        attack_start = float(attack["relative_time_seconds"].min())
        attack["time_since_attack_start"] = attack["relative_time_seconds"] - attack_start
        attack["time_bin"] = (attack["time_since_attack_start"] // bin_seconds) * bin_seconds
        active = attack.groupby("time_bin", observed=True)["dst_ip"].nunique()
        for time_bin, active_count in active.items():
            rows.append(
                {
                    "protocol_scenario": frame["protocol_scenario"].iloc[0],
                    "target_count": int(frame["target_count"].iloc[0]),
                    "time_bin": float(time_bin),
                    "active_targets": int(active_count),
                }
            )
    return pd.DataFrame(rows)


def plot_active_targets(active: pd.DataFrame, output: Path, bin_seconds: float) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    colors = {50: "#2CA02C", 100: "#1F77B4", 200: "#D62728"}

    fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(13, 5), sharey=True, constrained_layout=True)
    for ax, protocol in zip(axes, ["UDP", "HTTP"], strict=True):
        protocol_data = active[active["protocol_scenario"] == protocol]
        for target_count, group in protocol_data.groupby("target_count", observed=True):
            group = group.sort_values("time_bin")
            ax.plot(
                group["time_bin"],
                group["active_targets"],
                color=colors.get(int(target_count), "#333333"),
                marker="o",
                markersize=4,
                linewidth=2,
                label=f"{int(target_count)} destinations",
            )
        ax.set_title(protocol)
        ax.set_xlabel("Temps depuis le début de l'attaque (s)")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="lower right")

    axes[0].set_ylabel(f"Destinations attaquées actives / {bin_seconds:g}s")
    fig.suptitle("Comparaison du nombre de destinations attaquées actives")

    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 03: active targets comparison.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--bin-seconds", type=float, default=1.0)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    active = load_active_targets(args.input_dir, args.bin_seconds)
    plot_active_targets(active, args.output, args.bin_seconds)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
