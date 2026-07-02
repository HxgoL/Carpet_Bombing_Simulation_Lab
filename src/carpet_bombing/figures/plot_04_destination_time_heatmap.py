"""Figure 04: destination-time heatmap for the carpet bombing attack."""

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
DEFAULT_OUTPUT = Path("docs/figures/pcap_dataset/04_destination_time_heatmap.png")


def load_heatmap_data(input_csv: Path, bin_seconds: float) -> tuple[pd.DataFrame, float]:
    columns = ["relative_time_seconds", "label", "dst_host_index", "is_target_prefix_dst"]
    packets = pd.read_csv(input_csv, usecols=columns)
    attack = packets[
        (packets["label"] == "CARPET_BOMBING")
        & (packets["is_target_prefix_dst"] == True)  # noqa: E712
    ].copy()

    attack_start = float(attack["relative_time_seconds"].min())
    attack["time_since_attack_start"] = attack["relative_time_seconds"] - attack_start
    attack["time_bin"] = (attack["time_since_attack_start"] // bin_seconds) * bin_seconds
    attack["dst_host_index"] = attack["dst_host_index"].astype(int)

    heatmap = (
        attack.groupby(["dst_host_index", "time_bin"], observed=True)
        .size()
        .unstack(fill_value=0)
        .sort_index()
    )

    host_index = pd.Index(range(1, 255), name="dst_host_index")
    max_bin = float(attack["time_bin"].max())
    time_index = pd.Index(
        [round(value, 10) for value in pd.Series(range(int(max_bin // bin_seconds) + 1)) * bin_seconds],
        name="time_bin",
    )
    heatmap = heatmap.reindex(index=host_index, columns=time_index, fill_value=0)
    return heatmap, attack_start


def plot_heatmap(heatmap: pd.DataFrame, output: Path, bin_seconds: float) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(13, 6), constrained_layout=True)
    image = ax.imshow(
        heatmap.to_numpy(),
        aspect="auto",
        origin="lower",
        interpolation="nearest",
        cmap="YlOrRd",
        extent=[
            float(heatmap.columns.min()),
            float(heatmap.columns.max()) + bin_seconds,
            1,
            254,
        ],
    )

    ax.set_title("Heatmap temps-destination de l'attaque carpet bombing")
    ax.set_xlabel("Temps depuis le début de l'attaque (s)")
    ax.set_ylabel("Adresse destination dans 198.51.100.0/24")
    ax.set_yticks([1, 32, 64, 96, 128, 160, 192, 224, 254])
    ax.set_yticklabels([f".{value}" for value in [1, 32, 64, 96, 128, 160, 192, 224, 254]])
    ax.grid(False)

    colorbar = fig.colorbar(image, ax=ax)
    colorbar.set_label(f"Paquets / {bin_seconds:g}s")

    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 04: destination-time heatmap.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Packet-level CSV.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output PNG path.")
    parser.add_argument("--bin-seconds", type=float, default=0.02, help="Aggregation bin size in seconds.")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    heatmap, _attack_start = load_heatmap_data(args.input, args.bin_seconds)
    plot_heatmap(heatmap, args.output, args.bin_seconds)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
