"""Figure 10: observability threshold for preserving 90% of full-visibility F1."""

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

from carpet_bombing.figures.observability_utils import DEFAULT_FIGURE_DIR, DEFAULT_PACKET_CSV_DIR
from carpet_bombing.figures.plot_07_f1_score_by_pvr import COLORS
from carpet_bombing.figures.visibility_evaluation import EvaluationConfig, observability_thresholds, run_pvr_evaluation


DEFAULT_OUTPUT = DEFAULT_FIGURE_DIR / "10_observability_threshold.png"


def plot(thresholds, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    detectors = ["Host-level", "Prefix-level", "Visibility-aware fusion"]
    protocols = ["UDP", "HTTP"]
    width = 0.34
    x = np.arange(len(detectors))

    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    for offset, protocol in [(-width / 2, "UDP"), (width / 2, "HTTP")]:
        values = []
        for detector in detectors:
            row = thresholds[(thresholds["detector"] == detector) & (thresholds["protocol_scenario"] == protocol)]
            values.append(float(row["threshold_pvr"].iloc[0]) if not row.empty else np.nan)
        ax.bar(x + offset, values, width=width, label=protocol, alpha=0.88)

    ax.set_xticks(x, detectors)
    ax.set_ylabel("PVR minimum")
    ax.set_ylim(0, 0.25)
    ax.set_title("Seuil d'observabilite pour conserver 90% du F1-score maximal")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(title="Scenario")

    for patch in ax.patches:
        height = patch.get_height()
        if np.isfinite(height):
            ax.text(patch.get_x() + patch.get_width() / 2, height + 0.02, f"{height:.2f}", ha="center", va="bottom", fontsize=9)

    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 10: observability threshold.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_PACKET_CSV_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    results = run_pvr_evaluation(EvaluationConfig(input_dir=args.input_dir))
    thresholds = observability_thresholds(results)
    plot(thresholds, args.output)
    print(thresholds.to_string(index=False))
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
