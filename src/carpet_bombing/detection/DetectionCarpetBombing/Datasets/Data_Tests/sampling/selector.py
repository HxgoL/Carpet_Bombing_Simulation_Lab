"""Strategy dispatch and common postconditions for deterministic sampling."""

from collections.abc import Sequence
import logging
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from ..domain.archive import CsvMemberMetadata
from ..domain.errors import UnsupportedSamplingStrategyError
from ..domain.schema import DetectedSchema
from ..domain.status import SamplingStrategy
from .chronological_sampler import select_chronological_window
from .options import SamplingOptions
from .stratified_sampler import select_stratified_sample

LOGGER = logging.getLogger(__name__)


def select_sample(
    archive_path: Path,
    members: Sequence[CsvMemberMetadata],
    detected_schema: DetectedSchema,
    options: SamplingOptions,
) -> pd.DataFrame:
    """Select a bounded sample using the requested closed strategy."""
    with ZipFile(archive_path, mode="r") as archive:
        if options.strategy is SamplingStrategy.CHRONOLOGICAL_WINDOW:
            sample = select_chronological_window(
                archive,
                members,
                detected_schema,
                options.sample_size,
                options.candidate_factor,
            )
        elif options.strategy is SamplingStrategy.STRATIFIED:
            sample = select_stratified_sample(
                archive,
                members,
                detected_schema,
                options,
            )
        else:
            raise UnsupportedSamplingStrategyError(str(options.strategy))
    if sample.empty:
        raise ValueError("Sampling produced no rows")
    if len(sample) < options.sample_size:
        LOGGER.warning(
            "Only %d rows are available; requested sample size was %d",
            len(sample),
            options.sample_size,
        )
    LOGGER.info(
        "Loaded deterministic %s sample: %d rows x %d columns",
        options.strategy.value,
        len(sample),
        len(sample.columns),
    )
    return sample.head(options.sample_size).copy()
