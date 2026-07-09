"""Figure 07: F1-score under varying Prefix Visibility Ratio."""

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
from carpet_bombing.figures.visibility_evaluation import EvaluationConfig, run_pvr_evaluation


DEFAULT_OUTPUT = DEFAULT_FIGURE_DIR / "07_f1_score_by_pvr.png"
COLORS = {"Host-level": "#D62728", "Prefix-level": "#1F77B4", "Visibility-aware fusion": "#2CA02C"}
MARKERS = {"Host-level": "o", "Prefix-level": "s", "Visibility-aware fusion": "^"}


def plot(results, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    summary = results.groupby(["protocol_scenario", "detector", "pvr"], observed=True)["f1_score"].mean().reset_index()

    fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(12, 5), sharey=True, constrained_layout=True)
    for ax, protocol in zip(axes, ["UDP", "HTTP"], strict=True):
        data = summary[summary["protocol_scenario"] == protocol]
        for detector, group in data.groupby("detector", observed=True):
            group = group.sort_values("pvr")
            ax.plot(
                group["pvr"],
                group["f1_score"],
                color=COLORS[detector],
                marker=MARKERS[detector],
                linewidth=2.1,
                label=detector,
            )
        ax.set_title(protocol)
        ax.set_xlabel("Prefix Visibility Ratio (PVR)")
        ax.set_xscale("log")
        ax.set_xlim(0.008, 1.1)
        ax.set_ylim(-0.03, 1.03)
        ax.grid(True, alpha=0.25)
        ax.legend(loc="lower right")

    axes[0].set_ylabel("F1-score")
    fig.suptitle("F1-score sous differents niveaux de visibilite du prefixe")
    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 07: F1-score by PVR.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_PACKET_CSV_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    results = run_pvr_evaluation(EvaluationConfig(input_dir=args.input_dir))
    plot(results, args.output)
    print(results.groupby(["protocol_scenario", "detector", "pvr"], observed=True)["f1_score"].mean().to_string())
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
