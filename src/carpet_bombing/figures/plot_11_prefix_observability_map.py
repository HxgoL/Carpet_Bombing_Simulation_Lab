"""Figure 11: illustrative AUR/PVR map on the targeted /24 prefixes."""

from __future__ import annotations

import argparse
import ipaddress
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "carpet_bombing_matplotlib"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt

from carpet_bombing.figures.observability_utils import (
    DEFAULT_FIGURE_DIR,
    DEFAULT_RAW_DATASET_DIR,
    deterministic_subset,
    load_target_list,
    stable_hash,
)


DEFAULT_OUTPUT = DEFAULT_FIGURE_DIR / "11_prefix_observability_map.png"
PREFIXES = {"UDP": "18.218.83.0/24", "HTTP": "18.217.21.0/24"}
COLORS = {
    "inactive": "#F1F1F1",
    "active": "#DCEBFF",
    "attacked": "#F4A3A3",
    "attacked_observable": "#2CA02C",
}


def build_prefix_state(prefix: str, attacked_targets: list[str], aur: float, pvr: float, seed: str) -> dict[str, str]:
    addresses = [str(ip) for ip in ipaddress.ip_network(prefix).hosts()]
    attacked = set(attacked_targets)
    active_count = max(len(attacked), min(len(addresses), round(len(addresses) * aur)))
    extra_active_pool = [ip for ip in addresses if ip not in attacked]
    extra_active = sorted(extra_active_pool, key=lambda ip: stable_hash(ip, f"{seed}:active"))[: max(0, active_count - len(attacked))]
    active = attacked | set(extra_active)
    attacked_observable = deterministic_subset(sorted(attacked), pvr, f"{seed}:observable")

    states = {}
    for ip in addresses:
        if ip in attacked_observable:
            states[ip] = "attacked_observable"
        elif ip in attacked:
            states[ip] = "attacked"
        elif ip in active:
            states[ip] = "active"
        else:
            states[ip] = "inactive"
    return states


def plot_prefix_map(raw_dataset_dir: Path, output: Path, aur: float, pvr: float, target_count: int) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(12, 7))
    fig.subplots_adjust(top=0.82, bottom=0.16, left=0.04, right=0.98, wspace=0.08)

    for ax, protocol in zip(axes, ["UDP", "HTTP"], strict=True):
        targets = load_target_list(raw_dataset_dir, protocol, target_count)
        states = build_prefix_state(PREFIXES[protocol], targets, aur, pvr, protocol.lower())
        for index, ip in enumerate(states):
            x = index % 16
            y = 15 - (index // 16)
            ax.add_patch(mpatches.Rectangle((x, y), 1, 1, facecolor=COLORS[states[ip]], edgecolor="#FFFFFF", linewidth=0.45))
        ax.set_title(f"{protocol} - {PREFIXES[protocol]}")
        ax.set_xlim(0, 16)
        ax.set_ylim(0, 16)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlabel(f"{target_count} destinations attaquees - PVR={pvr:.2f}")

    legend_handles = [
        mpatches.Patch(color=COLORS["attacked_observable"], label="Attaquee et observable"),
        mpatches.Patch(color=COLORS["attacked"], label="Attaquee non observable"),
        mpatches.Patch(color=COLORS["active"], label="Active non attaquee"),
        mpatches.Patch(color=COLORS["inactive"], label="Inactive / non utilisee"),
    ]
    fig.legend(handles=legend_handles, loc="lower center", bbox_to_anchor=(0.5, 0.03), ncol=4, frameon=False)
    fig.suptitle(f"Carte d'observabilite du prefixe - scenario controle AUR={aur:.2f}", y=0.96)
    fig.savefig(output, dpi=300)
    fig.savefig(output.with_suffix(".pdf"))
    plt.close(fig)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Figure 11: prefix observability map.")
    parser.add_argument("--raw-dataset-dir", type=Path, default=DEFAULT_RAW_DATASET_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--aur", type=float, default=0.9)
    parser.add_argument("--pvr", type=float, default=0.2)
    parser.add_argument("--target-count", type=int, default=200)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    plot_prefix_map(args.raw_dataset_dir, args.output, args.aur, args.pvr, args.target_count)
    print(f"Wrote {args.output}")
    print(f"Wrote {args.output.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
