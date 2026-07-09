"""Figure 09: joint impact of AUR and PVR on detection performance."""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "carpet_bombing_matplotlib"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from carpet_bombing.figures.observability_utils import DEFAULT_FIGURE_DIR, DEFAULT_PACKET_CSV_DIR
from carpet_bombing.figures.visibility_evaluation import AUR_LEVELS, PVR_LEVELS, EvaluationConfig, run_aur_pvr_evaluation


DEFAULT_OUTPUT = DEFAULT_FIGURE_DIR / "09_aur_pvr_detection_heatmap.png"


def plot(results, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    summary = results.groupby(["aur", "pvr"], observed=True)["f1_score"].mean().reset_index()
    matrix = summary.pivot(index="aur", columns="pvr", values="f1_score").reindex(index=AUR_LEVELS, columns=PVR_LEVELS)

    fig, ax = plt.subplots(figsize=(8.5, 5.2), constrained_layout=True)
    image = ax.imshow(matrix.to_numpy(), cmap="YlOrRd", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(PVR_LEVELS)), [f"{value:g}" for value in PVR_LEVELS])
    ax.set_yticks(range(len(AUR_LEVELS)), [f"{value:g}" for value in AUR_LEVELS])
    ax.set_xlabel("Prefix Visibility Ratio (PVR)")
    ax.set_ylabel("Address Utilization Ratio (AUR)")
    ax.set_title("Impact conjoint de AUR et PVR sur le F1-score")

    for row_index, aur in enumerate(AUR_LEVELS):
        for col_index, pvr in enumerate(PVR_LEVELS):
            value = float(matrix.loc[aur, pvr])
            ax.text(
                col_index,
                row_index,
                f"{value:.2f}",
                ha="center",
                va="center",
                color="white" if value >= 0.55 else "#222222",
                fontsize=10,
            )

    colorbar = fig.colorbar(image, ax=ax)
    colorbar.set_label("F1-score moyen")
    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 09: AUR x PVR F1-score heatmap.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_PACKET_CSV_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--detector", default="Host-level")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    results = run_aur_pvr_evaluation(EvaluationConfig(input_dir=args.input_dir), detector=args.detector)
    plot(results, args.output)
    print(results.groupby(["aur", "pvr"], observed=True)["f1_score"].mean().to_string())
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
