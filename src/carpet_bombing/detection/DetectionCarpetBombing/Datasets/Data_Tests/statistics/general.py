"""General DataFrame quality, distribution, and correlation statistics."""

import pandas as pd

from ..cleaning.result import CleaningResult
from ..domain.cleaning import RemovedColumn
from .primitives import column_quality, describe_numeric, numeric_infinity_count


def _removed_column_mapping(column: RemovedColumn) -> dict[str, object]:
    """Return the established JSON field names for a removed column."""
    return {
        "name": column.name,
        "reason": column.reason,
        "dtype": column.dtype,
        "unique_values": column.unique_count,
        "missing_values": column.missing_count,
        "missing_percentage": column.missing_percentage,
    }


def _quasi_constant_columns(
    dataframe: pd.DataFrame, ratio_threshold: float
) -> tuple[list[str], list[dict[str, object]]]:
    """Return constant names and dominant-ratio evidence for quasi constants."""
    constants: list[str] = []
    quasi_constants: list[dict[str, object]] = []
    denominator = max(len(dataframe), 1)
    for column in dataframe.columns:
        counts = dataframe[column].value_counts(dropna=False)
        if len(counts) <= 1:
            constants.append(str(column))
        if not counts.empty and float(counts.iloc[0]) / denominator >= ratio_threshold:
            quasi_constants.append(
                {
                    "column": str(column),
                    "dominant_ratio": round(float(counts.iloc[0]) / denominator, 6),
                }
            )
    return constants, quasi_constants


def general_statistics(
    raw_sample: pd.DataFrame,
    cleaning: CleaningResult,
    quasi_constant_ratio: float,
    max_correlation_columns: int,
) -> dict[str, object]:
    """Return dimensions, quality, duplicates, distributions, and correlations."""
    cleaned_flows = cleaning.dataframe
    constants, quasi_constants = _quasi_constant_columns(
        cleaned_flows, quasi_constant_ratio
    )
    numeric_columns = list(cleaned_flows.select_dtypes(include="number").columns)
    distributions = {
        str(column): describe_numeric(cleaned_flows[column])
        for column in numeric_columns
    }
    variable_columns = [
        column
        for column in numeric_columns
        if cleaned_flows[column].nunique(dropna=True) > 1
    ]
    correlation_columns = variable_columns[:max_correlation_columns]
    correlations = (
        cleaned_flows[correlation_columns].corr(numeric_only=True).round(6).to_dict()
        if len(correlation_columns) >= 2
        else {}
    )
    raw_business = raw_sample.drop(
        columns=["__source_file", "__source_row"], errors="ignore"
    )
    return {
        "dimensions_before_cleaning": {"rows": len(raw_sample), "columns": len(raw_sample.columns)},
        "dimensions_after_cleaning": {"rows": len(cleaned_flows), "columns": len(cleaned_flows.columns)},
        "column_quality_before": column_quality(raw_sample),
        "column_quality_after": column_quality(cleaned_flows),
        "exact_duplicate_rows_before": int(raw_business.duplicated().sum()),
        "exact_duplicate_rows_after": int(cleaned_flows.duplicated().sum()),
        "numeric_infinities_before": numeric_infinity_count(raw_sample),
        "numeric_infinities_after": numeric_infinity_count(cleaned_flows),
        "infinite_values_replaced": cleaning.filtered_rows.infinite_values_replaced,
        "constant_columns_after": constants,
        "quasi_constant_columns_after": quasi_constants,
        "removed_duplicate_columns": [
            _removed_column_mapping(column)
            for column in cleaning.removed_columns
            if column.reason.startswith("strict_duplicate_of:")
        ],
        "numeric_distributions": distributions,
        "correlations": correlations,
        "correlation_columns": [str(column) for column in correlation_columns],
    }
