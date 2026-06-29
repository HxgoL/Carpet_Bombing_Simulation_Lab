"""Bounded-memory deterministic equal-quota sampling across observed labels."""

from collections import Counter
from collections.abc import Sequence
from zipfile import ZipFile

import pandas as pd

from ..domain.archive import CsvMemberMetadata
from ..domain.errors import SchemaDetectionError
from ..domain.schema import DetectedSchema
from ..loading.csv_chunk_reader import iter_member_chunks
from .options import SamplingOptions


def _label_quotas(labels: Sequence[str], sample_size: int) -> dict[str, int]:
    """Return stable near-equal quotas over sorted unique non-missing labels."""
    ordered_labels = sorted(set(labels))
    if not ordered_labels:
        return {}
    base_quota, remainder = divmod(sample_size, len(ordered_labels))
    return {
        label: base_quota + (1 if index < remainder else 0)
        for index, label in enumerate(ordered_labels)
    }


def _collect_chunk_labels(
    chunk: pd.DataFrame,
    label_column: str,
    quotas: dict[str, int],
    counts: Counter[str],
    seed_base: int,
) -> dict[str, pd.DataFrame]:
    """Return deterministic selections needed from one parsed chunk."""
    normalized_labels = chunk[label_column].astype("string").str.strip()
    selected: dict[str, pd.DataFrame] = {}
    for label_index, label in enumerate(sorted(quotas)):
        needed = quotas[label] - counts[label]
        if needed <= 0:
            continue
        matches = chunk.loc[normalized_labels == label]
        take = min(needed, len(matches))
        if take:
            selected[label] = matches.sample(n=take, random_state=seed_base + label_index)
    return selected


def select_stratified_sample(
    archive: ZipFile,
    members: Sequence[CsvMemberMetadata],
    detected_schema: DetectedSchema,
    options: SamplingOptions,
) -> pd.DataFrame:
    """Return a reproducible label-balanced sample without loading full CSVs."""
    if detected_schema.label is None:
        raise SchemaDetectionError("Stratified sampling requires a label column")
    observed_labels = [
        label
        for member in members
        for label in member.label_counts
        if label != "<MISSING>"
    ]
    quotas = _label_quotas(observed_labels, options.sample_size)
    collected: dict[str, list[pd.DataFrame]] = {label: [] for label in quotas}
    counts: Counter[str] = Counter()
    for member_index, member in enumerate(members):
        for chunk_index, chunk in enumerate(
            iter_member_chunks(archive, member, options.chunk_size)
        ):
            label_column = next(
                column
                for column in chunk.columns
                if str(column).strip() == detected_schema.label
            )
            seed_base = (
                options.random_state
                + member_index * 100_003
                + chunk_index * 1_009
            )
            selected = _collect_chunk_labels(
                chunk, label_column, quotas, counts, seed_base
            )
            for label, selected_rows in selected.items():
                collected[label].append(selected_rows)
                counts[label] += len(selected_rows)
            if all(counts[label] >= quota for label, quota in quotas.items()):
                break
        if all(counts[label] >= quota for label, quota in quotas.items()):
            break
    frames = [frame for label in sorted(collected) for frame in collected[label]]
    if not frames:
        return pd.DataFrame()
    combined = pd.concat(frames, ignore_index=True, sort=False)
    return combined.sample(frac=1.0, random_state=options.random_state).reset_index(
        drop=True
    )
