"""Figure 01: packet rate over time for the packet-level dataset."""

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
DEFAULT_OUTPUT = Path("docs/figures/pcap_dataset/01_packets_per_second_timeline.png")


def load_packets(input_csv: Path) -> pd.DataFrame:
    columns = ["relative_time_seconds", "label"]
    packets = pd.read_csv(input_csv, usecols=columns)
    return packets


def packet_rate(packets: pd.DataFrame, bin_seconds: float) -> pd.DataFrame:
    rate_source = packets.copy()
    rate_source["time_bin"] = (rate_source["relative_time_seconds"] // bin_seconds) * bin_seconds
    counts = rate_source.groupby("time_bin", observed=True).size()

    end = float(rate_source["time_bin"].max())
    full_index = pd.Index(
        [round(value, 10) for value in pd.Series(range(int(end // bin_seconds) + 1)) * bin_seconds],
        name="time_bin",
    )
    counts = counts.reindex(full_index, fill_value=0)

    return pd.DataFrame(
        {
            "time_bin": counts.index.astype(float),
            "packet_count": counts.to_numpy(),
        }
    )


def plot_packet_rate(packets: pd.DataFrame, output: Path, bin_seconds: float) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    attack_start = float(packets.loc[packets["label"] == "CARPET_BOMBING", "relative_time_seconds"].min())
    rate = packet_rate(packets, bin_seconds)

    fig, ax = plt.subplots(figsize=(12, 5), constrained_layout=True)
    ax.plot(
        rate["time_bin"],
        rate["packet_count"],
        color="#D62728",
        marker="o",
        markersize=4.5,
        linewidth=2,
        label=f"Paquets / {bin_seconds:g}s",
    )
    ax.fill_between(rate["time_bin"], rate["packet_count"], color="#D62728", alpha=0.16)
    ax.axvline(attack_start, color="#222222", linestyle="--", linewidth=1.2, label="Début attaque")
    ax.set_title("Évolution du débit de paquets dans le temps")
    ax.set_xlabel("Temps depuis le début de la capture (s)")
    ax.set_ylabel(f"Paquets / {bin_seconds:g}s")
    ax.set_yscale("symlog", linthresh=1)
    ax.grid(True, alpha=0.25)
    ax.legend(loc="upper left")

    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 01: packet rate over time.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Packet-level CSV.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output PNG path.")
    parser.add_argument("--bin-seconds", type=float, default=60.0, help="Aggregation bin size in seconds.")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    packets = load_packets(args.input)
    plot_packet_rate(packets, args.output, args.bin_seconds)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
