"""Figure 02: compare attack load per target destination."""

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
DEFAULT_OUTPUT = Path("docs/figures/pcap_dataset/02_attack_packets_by_destination.png")


def load_distribution_summary(input_dir: Path) -> pd.DataFrame:
    rows = []
    for path in sorted(input_dir.glob("*_packets.csv")):
        frame = pd.read_csv(
            path,
            usecols=["dataset_variant", "protocol_scenario", "target_count", "label", "dst_ip", "is_target_destination"],
        )
        attack = frame[(frame["label"] == "CARPET_BOMBING") & (frame["is_target_destination"] == True)]  # noqa: E712
        per_destination = attack.groupby("dst_ip", observed=True).size()
        rows.append(
            {
                "dataset_variant": frame["dataset_variant"].iloc[0],
                "protocol_scenario": frame["protocol_scenario"].iloc[0],
                "target_count": int(frame["target_count"].iloc[0]),
                "min_packets": int(per_destination.min()),
                "mean_packets": float(per_destination.mean()),
                "max_packets": int(per_destination.max()),
            }
        )
    return pd.DataFrame(rows).sort_values(["protocol_scenario", "target_count"])


def plot_distribution_summary(summary: pd.DataFrame, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    colors = {"UDP": "#D62728", "HTTP": "#1F77B4"}
    markers = {"UDP": "o", "HTTP": "s"}

    fig, ax = plt.subplots(figsize=(10, 5), constrained_layout=True)
    for protocol, group in summary.groupby("protocol_scenario", observed=True):
        group = group.sort_values("target_count")
        ax.plot(
            group["target_count"],
            group["mean_packets"],
            color=colors.get(protocol, "#333333"),
            marker=markers.get(protocol, "o"),
            markersize=7,
            linewidth=2.2,
            label=protocol,
        )
        ax.fill_between(group["target_count"], group["min_packets"], group["max_packets"], color=colors[protocol], alpha=0.16)

    ax.set_title("Comparaison de la charge par destination attaquée")
    ax.set_xlabel("Nombre de destinations attaquées")
    ax.set_ylabel("Paquets d'attaque par destination")
    ax.set_xticks([50, 100, 200])
    ax.grid(True, alpha=0.25)
    ax.legend(title="Scénario")

    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 02: target load comparison.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    summary = load_distribution_summary(args.input_dir)
    plot_distribution_summary(summary, args.output)
    print(summary.to_string(index=False))
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
