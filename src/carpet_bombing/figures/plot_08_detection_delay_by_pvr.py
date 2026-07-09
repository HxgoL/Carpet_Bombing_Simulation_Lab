"""Figure 08: detection delay under varying Prefix Visibility Ratio."""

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
from carpet_bombing.figures.plot_07_f1_score_by_pvr import COLORS, MARKERS
from carpet_bombing.figures.visibility_evaluation import EvaluationConfig, run_pvr_evaluation


DEFAULT_OUTPUT = DEFAULT_FIGURE_DIR / "08_detection_delay_by_pvr.png"


def plot(results, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    summary = (
        results.groupby(["protocol_scenario", "detector", "pvr"], observed=True)["detection_delay_seconds"].mean().reset_index()
    )

    fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(12, 5), sharey=False, constrained_layout=True)
    for ax, protocol in zip(axes, ["UDP", "HTTP"], strict=True):
        data = summary[summary["protocol_scenario"] == protocol]
        for detector, group in data.groupby("detector", observed=True):
            group = group.sort_values("pvr")
            ax.plot(
                group["pvr"],
                group["detection_delay_seconds"],
                color=COLORS[detector],
                marker=MARKERS[detector],
                linewidth=2.1,
                label=detector,
            )
        ax.set_title(protocol)
        ax.set_xlabel("Prefix Visibility Ratio (PVR)")
        ax.set_ylabel("Delai de detection moyen (s)")
        ax.set_xscale("log")
        ax.set_xlim(0.008, 1.1)
        ax.grid(True, alpha=0.25)
        ax.legend(loc="upper right")

    fig.suptitle("Delai de detection sous differents niveaux de visibilite")
    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 08: detection delay by PVR.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_PACKET_CSV_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    results = run_pvr_evaluation(EvaluationConfig(input_dir=args.input_dir))
    plot(results, args.output)
    print(results.groupby(["protocol_scenario", "detector", "pvr"], observed=True)["detection_delay_seconds"].mean().to_string())
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
