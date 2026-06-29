"""Aggregate scenario flows into prefix-level temporal detection features."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = {
    "source_ip": "source ip",
    "destination_ip": "destination ip",
    "protocol": "protocol",
    "timestamp": "timestamp",
    "forward_packets": "total fwd packets",
    "backward_packets": "total backward packets",
    "forward_bytes": "total length of fwd packets",
    "backward_bytes": "total length of bwd packets",
}


def find_columns(frame: pd.DataFrame) -> dict[str, str]:
    normalized = {str(column).strip().lower(): str(column) for column in frame.columns}
    missing = [name for name in REQUIRED_COLUMNS.values() if name not in normalized]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    return {key: normalized[name] for key, name in REQUIRED_COLUMNS.items()}


def shannon_entropy(counts: pd.Series) -> float:
    if counts.empty:
        return 0.0
    probabilities = counts / counts.sum()
    return float(-(probabilities * np.log2(probabilities)).sum())


def aggregate_windows(
    frame: pd.DataFrame,
    *,
    window_seconds: int = 60,
    scenario_start: str | pd.Timestamp | None = None,
    duration_seconds: int | None = None,
) -> pd.DataFrame:
    """Aggregate flows into model-ready temporal features for each window."""
    if window_seconds <= 0:
        raise ValueError("window_seconds must be positive")
    if "is_carpet_bombing" not in frame.columns:
        raise ValueError("Missing required column: is_carpet_bombing")

    columns = find_columns(frame)
    working = frame.copy()
    working[columns["timestamp"]] = pd.to_datetime(
        working[columns["timestamp"]], errors="raise"
    )
    start = (
        pd.Timestamp(scenario_start)
        if scenario_start is not None
        else working[columns["timestamp"]].min().floor("s")
    )
    working["window_id"] = (
        (working[columns["timestamp"]] - start).dt.total_seconds()
        // window_seconds
    ).astype(int)

    numeric_keys = (
        "forward_packets",
        "backward_packets",
        "forward_bytes",
        "backward_bytes",
    )
    for key in numeric_keys:
        working[columns[key]] = pd.to_numeric(working[columns[key]], errors="coerce")
    working["_packet_count"] = working[columns["forward_packets"]].fillna(0) + working[
        columns["backward_packets"]
    ].fillna(0)
    working["_byte_count"] = working[columns["forward_bytes"]].fillna(0) + working[
        columns["backward_bytes"]
    ].fillna(0)

    rows = []
    previous_destinations: set[str] = set()
    grouped_windows = {
        int(window_id): group
        for window_id, group in working.groupby("window_id", sort=True)
    }
    window_ids = (
        range(int(np.ceil(duration_seconds / window_seconds)))
        if duration_seconds is not None
        else sorted(grouped_windows)
    )
    empty_group = working.iloc[0:0]
    for window_id in window_ids:
        group = grouped_windows.get(int(window_id), empty_group)
        destination_counts = group[columns["destination_ip"]].astype(str).value_counts()
        destinations = set(destination_counts.index)
        source_fanout = group.groupby(columns["source_ip"])[
            columns["destination_ip"]
        ].nunique()
        protocol = pd.to_numeric(group[columns["protocol"]], errors="coerce")

        added_destinations = destinations - previous_destinations
        removed_destinations = previous_destinations - destinations
        union = destinations | previous_destinations
        jaccard = (
            len(destinations & previous_destinations) / len(union) if union else 1.0
        )

        window_start = start + pd.to_timedelta(
            int(window_id) * window_seconds, unit="s"
        )
        attack_present = bool(group["is_carpet_bombing"].astype(bool).any())
        rows.append(
            {
                "window_id": int(window_id),
                "window_start": window_start,
                "window_end": window_start
                + pd.to_timedelta(window_seconds, unit="s"),
                "flow_count": len(group),
                "packet_count": float(group["_packet_count"].sum()),
                "byte_count": float(group["_byte_count"].sum()),
                "flows_per_second": len(group) / window_seconds,
                "packets_per_second": group["_packet_count"].sum() / window_seconds,
                "bytes_per_second": group["_byte_count"].sum() / window_seconds,
                "unique_source_count": group[columns["source_ip"]].nunique(),
                "unique_destination_count": len(destinations),
                "source_destination_pair_count": group[
                    [columns["source_ip"], columns["destination_ip"]]
                ].drop_duplicates().shape[0],
                "destination_entropy": shannon_entropy(destination_counts),
                "flows_per_destination_mean": (
                    float(destination_counts.mean())
                    if not destination_counts.empty
                    else 0.0
                ),
                "flows_per_destination_std": (
                    float(destination_counts.std(ddof=0))
                    if not destination_counts.empty
                    else 0.0
                ),
                "flows_per_destination_max": (
                    int(destination_counts.max())
                    if not destination_counts.empty
                    else 0
                ),
                "source_fanout_mean": (
                    float(source_fanout.mean()) if not source_fanout.empty else 0.0
                ),
                "source_fanout_max": (
                    int(source_fanout.max()) if not source_fanout.empty else 0
                ),
                "new_destination_count": len(added_destinations),
                "removed_destination_count": len(removed_destinations),
                "destination_jaccard_previous": jaccard,
                "udp_flow_count": int(protocol.eq(17).sum()),
                "udp_flow_ratio": (
                    float(protocol.eq(17).mean()) if not protocol.empty else 0.0
                ),
                "scenario_label": "CARPET_BOMBING" if attack_present else "BENIGN",
            }
        )
        previous_destinations = destinations

    result = pd.DataFrame(rows)
    numeric = result.select_dtypes(include="number")
    if not np.isfinite(numeric.to_numpy()).all():
        raise ValueError("Aggregated features contain non-finite values")
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Aggregate carpet bombing flows into temporal features."
    )
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--window-seconds", type=int, default=60)
    parser.add_argument("--scenario-start")
    parser.add_argument("--duration-seconds", type=int)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    frame = pd.read_csv(args.input, low_memory=False)
    features = aggregate_windows(
        frame,
        window_seconds=args.window_seconds,
        scenario_start=args.scenario_start,
        duration_seconds=args.duration_seconds,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    features.to_csv(args.output, index=False)
    print(f"Created {args.output} with {len(features)} windows")
    print(features["scenario_label"].value_counts().to_string())


if __name__ == "__main__":
    main()
