"""Readable orchestration of independent, non-I/O cleaning transformations."""

import logging

import pandas as pd

from ..domain.cleaning import FilteredRowsSummary
from ..schema.detector import detect_schema
from .column_names import strip_column_names
from .column_pruner import prune_columns
from .infinity_replacer import replace_infinities
from .network_row_validator import validate_network_rows
from .numeric_converter import convert_numeric_columns
from .result import CleaningResult
from .timestamp_converter import convert_timestamp

LOGGER = logging.getLogger(__name__)


class CleaningPipeline:
    """Sequence explicit cleaning steps without implementing their algorithms."""

    def __init__(self, mixed_numeric_threshold: float = 0.90) -> None:
        self._mixed_numeric_threshold = mixed_numeric_threshold

    def clean(self, raw_sample: pd.DataFrame) -> CleaningResult:
        """Return a cleaned copy and complete typed audit evidence."""
        normalized, original_names = strip_column_names(raw_sample)
        detected_schema = detect_schema(normalized.columns)
        infinity_replacement = replace_infinities(normalized)
        numeric_conversion = convert_numeric_columns(
            infinity_replacement.dataframe,
            detected_schema,
            self._mixed_numeric_threshold,
        )
        timestamp_conversion = convert_timestamp(
            numeric_conversion.dataframe, detected_schema.timestamp
        )
        row_validation = validate_network_rows(
            timestamp_conversion.dataframe, detected_schema
        )
        protected = detected_schema.protected_columns() | frozenset(
            {"__source_file", "__source_row"}
        )
        pruning = prune_columns(row_validation.dataframe, protected, original_names)
        invalid_conversions = dict(numeric_conversion.invalid_conversions)
        invalid_conversions[detected_schema.timestamp] = (
            timestamp_conversion.invalid_conversion_count
        )
        summary = FilteredRowsSummary(
            initial_rows=len(normalized),
            final_rows=len(pruning.dataframe),
            by_reason=row_validation.counts,
            invalid_type_conversions=invalid_conversions,
            mixed_numeric_columns=numeric_conversion.mixed_numeric_columns,
            infinite_values_replaced=infinity_replacement.replacement_count,
        )
        LOGGER.info(
            "Cleaned sample: %d -> %d rows; %d columns removed",
            summary.initial_rows,
            summary.final_rows,
            len(pruning.removed_columns),
        )
        cleaned = pruning.dataframe.reset_index(drop=True)
        return CleaningResult(
            dataframe=cleaned,
            detected_schema=detect_schema(cleaned.columns),
            removed_columns=pruning.removed_columns,
            filtered_rows=summary,
        )
