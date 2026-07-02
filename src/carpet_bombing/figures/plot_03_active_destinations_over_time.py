"""Figure 03: active destination count over time."""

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
DEFAULT_OUTPUT = Path("docs/figures/pcap_dataset/03_active_destinations_over_time.png")


def load_active_destinations(input_csv: Path, bin_seconds: float) -> tuple[pd.DataFrame, float]:
    columns = ["relative_time_seconds", "label", "dst_ip", "is_ipv4"]
    packets = pd.read_csv(input_csv, usecols=columns)
    packets = packets[(packets["is_ipv4"] == True) & packets["dst_ip"].notna()].copy()  # noqa: E712
    packets["time_bin"] = (packets["relative_time_seconds"] // bin_seconds) * bin_seconds

    active = (
        packets.groupby("time_bin", observed=True)["dst_ip"]
        .nunique()
        .rename("active_destination_count")
    )
    start = 0.0
    end = float(packets["time_bin"].max())
    full_index = pd.Index(
        [round(value, 10) for value in pd.Series(range(int(end // bin_seconds) + 1)) * bin_seconds],
        name="time_bin",
    )
    active = active.reindex(full_index, fill_value=0)

    attack_start = float(packets.loc[packets["label"] == "CARPET_BOMBING", "relative_time_seconds"].min())
    return active.reset_index(), attack_start


def plot_active_destinations(active: pd.DataFrame, attack_start: float, output: Path, bin_seconds: float) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(12, 5), constrained_layout=True)
    ax.plot(
        active["time_bin"],
        active["active_destination_count"],
        color="#1F77B4",
        marker="o",
        markersize=4.5,
        linewidth=2,
        label=f"Destinations actives / {bin_seconds:g}s",
    )
    ax.fill_between(active["time_bin"], active["active_destination_count"], color="#1F77B4", alpha=0.16)
    ax.axvline(attack_start, color="#222222", linestyle="--", linewidth=1.2, label="Début attaque")
    ax.axhline(254, color="#D62728", linestyle=":", linewidth=1.2, label="254 destinations du /24")

    ax.set_title("Évolution du nombre de destinations actives")
    ax.set_xlabel("Temps depuis le début de la capture (s)")
    ax.set_ylabel(f"Destinations actives / {bin_seconds:g}s")
    ax.set_ylim(0, 270)
    ax.grid(True, alpha=0.25)
    ax.legend(loc="upper left")

    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 03: active destinations over time.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Packet-level CSV.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output PNG path.")
    parser.add_argument("--bin-seconds", type=float, default=60.0, help="Aggregation bin size in seconds.")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    active, attack_start = load_active_destinations(args.input, args.bin_seconds)
    plot_active_destinations(active, attack_start, args.output, args.bin_seconds)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
