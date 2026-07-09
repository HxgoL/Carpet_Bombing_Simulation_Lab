"""Figure 01: compare attack packet rate over time across dataset variants."""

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
DEFAULT_OUTPUT = Path("docs/figures/pcap_dataset/01_packets_per_second_timeline.png")


def load_packet_rates(input_dir: Path, bin_seconds: float) -> pd.DataFrame:
    rows = []
    for path in sorted(input_dir.glob("*_packets.csv")):
        frame = pd.read_csv(
            path,
            usecols=["dataset_variant", "protocol_scenario", "target_count", "label", "relative_time_seconds"],
        )
        attack = frame[frame["label"] == "CARPET_BOMBING"].copy()
        attack_start = float(attack["relative_time_seconds"].min())
        attack["time_since_attack_start"] = attack["relative_time_seconds"] - attack_start
        attack["time_bin"] = (attack["time_since_attack_start"] // bin_seconds) * bin_seconds
        counts = attack.groupby("time_bin", observed=True).size()

        for time_bin, packet_count in counts.items():
            rows.append(
                {
                    "dataset_variant": frame["dataset_variant"].iloc[0],
                    "protocol_scenario": frame["protocol_scenario"].iloc[0],
                    "target_count": int(frame["target_count"].iloc[0]),
                    "time_bin": float(time_bin),
                    "packet_count": int(packet_count),
                }
            )
    return pd.DataFrame(rows)


def plot_packet_rates(rates: pd.DataFrame, output: Path, bin_seconds: float) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    colors = {50: "#2CA02C", 100: "#1F77B4", 200: "#D62728"}
    linestyles = {50: "-", 100: "--", 200: ":"}
    markers = {50: "o", 100: "s", 200: "^"}
    marker_offsets = {50: 0, 100: 1, 200: 2}

    fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(13, 5), constrained_layout=True)
    for ax, protocol in zip(axes, ["UDP", "HTTP"], strict=True):
        protocol_rates = rates[rates["protocol_scenario"] == protocol]
        for target_count, group in protocol_rates.groupby("target_count", observed=True):
            group = group.sort_values("time_bin")
            ax.plot(
                group["time_bin"],
                group["packet_count"],
                color=colors.get(int(target_count), "#333333"),
                linestyle=linestyles.get(int(target_count), "-"),
                linewidth=2.2,
                marker=markers.get(int(target_count), "o"),
                markersize=5,
                markevery=(marker_offsets.get(int(target_count), 0), 8),
                label=f"{int(target_count)} destinations",
            )
        ax.set_title(protocol)
        ax.set_xlabel("Temps depuis le début de l'attaque (s)")
        ax.set_yscale("symlog", linthresh=1)
        ax.grid(True, alpha=0.25)
        ax.legend(loc="upper right")

    axes[0].set_ylabel(f"Paquets d'attaque / {bin_seconds:g}s")
    fig.suptitle("Évolution du débit de paquets d'attaque par variante")

    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 01: packet-rate comparison.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--bin-seconds", type=float, default=1.0)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    rates = load_packet_rates(args.input_dir, args.bin_seconds)
    plot_packet_rates(rates, args.output, args.bin_seconds)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
