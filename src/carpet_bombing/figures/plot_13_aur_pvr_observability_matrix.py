"""Figure 13: analytical AUR x PVR observability matrix."""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "carpet_bombing_matplotlib"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from carpet_bombing.figures.observability_utils import AUR_LEVELS, DEFAULT_FIGURE_DIR, PVR_LEVELS


DEFAULT_OUTPUT = DEFAULT_FIGURE_DIR / "13_aur_pvr_observability_matrix.png"


def compute_matrix(prefix_size: int, attacked_destinations: int) -> np.ndarray:
    matrix = np.zeros((len(AUR_LEVELS), len(PVR_LEVELS)))
    for row_index, aur in enumerate(AUR_LEVELS):
        active_destinations = min(prefix_size, round(prefix_size * aur))
        attacked_active = min(attacked_destinations, active_destinations)
        for col_index, pvr in enumerate(PVR_LEVELS):
            matrix[row_index, col_index] = (attacked_active * pvr) / attacked_destinations
    return matrix


def plot_matrix(output: Path, prefix_size: int, attacked_destinations: int) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    matrix = compute_matrix(prefix_size, attacked_destinations)
    fig, ax = plt.subplots(figsize=(8.5, 5.2), constrained_layout=True)
    image = ax.imshow(matrix, cmap="YlOrRd", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(PVR_LEVELS)), [f"{value:g}" for value in PVR_LEVELS])
    ax.set_yticks(range(len(AUR_LEVELS)), [f"{value:g}" for value in AUR_LEVELS])
    ax.set_xlabel("Prefix Visibility Ratio (PVR)")
    ax.set_ylabel("Address Utilization Ratio (AUR)")
    ax.set_title("Fraction maximale de l'attaque observable selon AUR et PVR")
    for row_index in range(matrix.shape[0]):
        for col_index in range(matrix.shape[1]):
            value = matrix[row_index, col_index]
            ax.text(col_index, row_index, f"{value:.2f}", ha="center", va="center", color="white" if value >= 0.55 else "#222222", fontsize=10)
    colorbar = fig.colorbar(image, ax=ax)
    colorbar.set_label("Fraction observable de la surface attaquee")
    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 13: AUR x PVR observability matrix.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--prefix-size", type=int, default=256)
    parser.add_argument("--attacked-destinations", type=int, default=200)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    plot_matrix(args.output, args.prefix_size, args.attacked_destinations)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
