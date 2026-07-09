"""Visibility-aware statistical evaluation used for Figures 07-10.

The implementation is intentionally lightweight: it evaluates simple,
reproducible statistical detectors on packet-level CSV exports while varying
which attacked destinations are observable.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from carpet_bombing.figures.observability_utils import DEFAULT_PACKET_CSV_DIR, deterministic_subset, packet_csv_paths


PVR_LEVELS = [1.0, 0.5, 0.2, 0.1, 0.05, 0.01]
AUR_LEVELS = [1.0, 0.5, 0.2, 0.1]
DETECTORS = ["Host-level", "Prefix-level", "Visibility-aware fusion"]


@dataclass(frozen=True)
class EvaluationConfig:
    input_dir: Path = DEFAULT_PACKET_CSV_DIR
    bin_seconds: float = 1.0
    host_dispersion_threshold: float = 0.08
    prefix_packet_threshold: int = 100
    prefix_size: int = 256


def f1_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    if tp == 0:
        return 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def detection_delay_seconds(y_true: np.ndarray, y_pred: np.ndarray, bin_seconds: float) -> float:
    attack_bins = np.flatnonzero(y_true == 1)
    if len(attack_bins) == 0:
        return 0.0
    first_attack = int(attack_bins[0])
    detected_bins = np.flatnonzero((y_pred == 1) & (np.arange(len(y_pred)) >= first_attack))
    if len(detected_bins) == 0:
        return float((int(attack_bins[-1]) - first_attack + 1) * bin_seconds)
    return float((int(detected_bins[0]) - first_attack) * bin_seconds)


def load_binned_dataset(path: Path, bin_seconds: float) -> pd.DataFrame:
    frame = pd.read_csv(
        path,
        usecols=[
            "dataset_variant",
            "protocol_scenario",
            "target_count",
            "label",
            "relative_time_seconds",
            "dst_ip",
            "is_target_destination",
        ],
    )
    frame["time_bin"] = (frame["relative_time_seconds"] // bin_seconds).astype(int)
    return frame


def select_observable_targets(targets: list[str], pvr: float, aur: float, prefix_size: int, seed: str) -> set[str]:
    active_target_budget = min(len(targets), max(1, round(prefix_size * aur)))
    active_targets = deterministic_subset(targets, active_target_budget / len(targets), f"{seed}:aur")
    return deterministic_subset(sorted(active_targets), pvr, f"{seed}:pvr")


def evaluate_frame(frame: pd.DataFrame, pvr: float, aur: float, config: EvaluationConfig, seed: str) -> list[dict[str, float | int | str]]:
    variant = str(frame["dataset_variant"].iloc[0])
    protocol = str(frame["protocol_scenario"].iloc[0])
    target_count = int(frame["target_count"].iloc[0])
    targets = sorted(frame.loc[frame["is_target_destination"] == True, "dst_ip"].dropna().astype(str).unique())  # noqa: E712
    observable_targets = select_observable_targets(targets, pvr, aur, config.prefix_size, seed)

    max_bin = int(frame["time_bin"].max())
    bins = pd.DataFrame({"time_bin": np.arange(max_bin + 1)})

    labels = frame.groupby("time_bin", observed=True)["label"].apply(lambda values: int((values == "CARPET_BOMBING").any()))
    prefix_packets = frame[frame["is_target_destination"] == True].groupby("time_bin", observed=True).size()  # noqa: E712
    visible = frame[(frame["is_target_destination"] == True) & (frame["dst_ip"].astype(str).isin(observable_targets))]  # noqa: E712
    visible_targets = visible.groupby("time_bin", observed=True)["dst_ip"].nunique()

    bins = bins.join(labels.rename("y_true"), on="time_bin").join(prefix_packets.rename("prefix_packets"), on="time_bin")
    bins = bins.join(visible_targets.rename("visible_target_count"), on="time_bin").fillna(0)

    y_true = bins["y_true"].to_numpy(dtype=int)
    host_score = bins["visible_target_count"].to_numpy(dtype=float) / max(target_count, 1)
    prefix_score = bins["prefix_packets"].to_numpy(dtype=float)

    alpha = min(1.0, max(0.0, (pvr - 0.05) / 0.45))
    host_pred = (host_score >= config.host_dispersion_threshold).astype(int)
    prefix_pred = (prefix_score >= config.prefix_packet_threshold).astype(int)
    fusion_score = alpha * (host_score / config.host_dispersion_threshold) + (1.0 - alpha) * (
        prefix_score / config.prefix_packet_threshold
    )
    fusion_pred = (fusion_score >= 1.0).astype(int)

    rows = []
    for detector, y_pred in [
        ("Host-level", host_pred),
        ("Prefix-level", prefix_pred),
        ("Visibility-aware fusion", fusion_pred),
    ]:
        rows.append(
            {
                "dataset_variant": variant,
                "protocol_scenario": protocol,
                "target_count": target_count,
                "detector": detector,
                "aur": aur,
                "pvr": pvr,
                "effective_observable_targets": len(observable_targets),
                "f1_score": f1_score(y_true, y_pred),
                "detection_delay_seconds": detection_delay_seconds(y_true, y_pred, config.bin_seconds),
            }
        )
    return rows


def run_pvr_evaluation(config: EvaluationConfig, aur: float = 1.0) -> pd.DataFrame:
    rows = []
    for path in packet_csv_paths(config.input_dir):
        frame = load_binned_dataset(path, config.bin_seconds)
        for pvr in PVR_LEVELS:
            rows.extend(evaluate_frame(frame, pvr, aur, config, f"{path.stem}:{pvr}:{aur}"))
    return pd.DataFrame(rows)


def run_aur_pvr_evaluation(config: EvaluationConfig, detector: str = "Host-level") -> pd.DataFrame:
    rows = []
    for path in packet_csv_paths(config.input_dir):
        frame = load_binned_dataset(path, config.bin_seconds)
        for aur in AUR_LEVELS:
            for pvr in PVR_LEVELS:
                evaluated = evaluate_frame(frame, pvr, aur, config, f"{path.stem}:{pvr}:{aur}")
                rows.extend(row for row in evaluated if row["detector"] == detector)
    return pd.DataFrame(rows)


def observability_thresholds(results: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (detector, protocol), group in results.groupby(["detector", "protocol_scenario"], observed=True):
        full_visibility = group[group["pvr"] == 1.0]["f1_score"].mean()
        target_score = 0.9 * full_visibility
        eligible = group.groupby("pvr", observed=True)["f1_score"].mean().reset_index()
        eligible = eligible[eligible["f1_score"] >= target_score]
        threshold = float(eligible["pvr"].min()) if not eligible.empty else float("nan")
        rows.append(
            {
                "detector": detector,
                "protocol_scenario": protocol,
                "threshold_pvr": threshold,
                "full_visibility_f1": full_visibility,
            }
        )
    return pd.DataFrame(rows)
