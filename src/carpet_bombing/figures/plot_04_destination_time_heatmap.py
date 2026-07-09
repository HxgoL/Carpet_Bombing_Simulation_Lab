"""Figure 04: compare destination-time heatmaps for UDP and HTTP 200-target variants."""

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
DEFAULT_OUTPUT = Path("docs/figures/pcap_dataset/04_destination_time_heatmap.png")


def heatmap_for_variant(input_dir: Path, variant: str, bins: int) -> pd.DataFrame:
    frame = pd.read_csv(
        input_dir / f"{variant}_packets.csv",
        usecols=["label", "relative_time_seconds", "dst_ip", "is_target_destination"],
    )
    attack = frame[(frame["label"] == "CARPET_BOMBING") & (frame["is_target_destination"] == True)].copy()  # noqa: E712
    attack_start = float(attack["relative_time_seconds"].min())
    attack_end = float(attack["relative_time_seconds"].max())
    duration = max(attack_end - attack_start, 1e-9)
    attack["normalized_time"] = (attack["relative_time_seconds"] - attack_start) / duration
    attack["time_bin"] = (attack["normalized_time"] * bins).astype(int).clip(0, bins - 1)

    targets = sorted(attack["dst_ip"].dropna().unique())
    target_rank = {target: index for index, target in enumerate(targets)}
    attack["target_rank"] = attack["dst_ip"].map(target_rank)

    heatmap = attack.groupby(["target_rank", "time_bin"], observed=True).size().unstack(fill_value=0)
    return heatmap.reindex(index=range(len(targets)), columns=range(bins), fill_value=0)


def plot_heatmaps(input_dir: Path, output: Path, bins: int) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    variants = [("udp_200", "UDP - 200 destinations"), ("http_200", "HTTP - 200 destinations")]
    heatmaps = [(title, heatmap_for_variant(input_dir, variant, bins)) for variant, title in variants]
    vmax = max(float(heatmap.to_numpy().max()) for _title, heatmap in heatmaps)

    fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(13, 5), sharey=True, constrained_layout=True)
    image = None
    for ax, (title, heatmap) in zip(axes, heatmaps, strict=True):
        image = ax.imshow(
            heatmap.to_numpy(),
            aspect="auto",
            origin="lower",
            interpolation="nearest",
            cmap="YlOrRd",
            vmin=0,
            vmax=vmax,
            extent=[0, 1, 1, heatmap.shape[0]],
        )
        ax.set_title(title)
        ax.set_xlabel("Progression normalisée de l'attaque")
        ax.set_yticks([1, 50, 100, 150, 200])
        ax.grid(False)

    axes[0].set_ylabel("Rang de destination attaquée")
    fig.suptitle("Heatmaps temps-destination pour les variantes à 200 destinations")
    colorbar = fig.colorbar(image, ax=axes.ravel().tolist())
    colorbar.set_label("Paquets par cellule")

    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 04: comparative destination-time heatmaps.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--bins", type=int, default=80)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    plot_heatmaps(args.input_dir, args.output, args.bins)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
