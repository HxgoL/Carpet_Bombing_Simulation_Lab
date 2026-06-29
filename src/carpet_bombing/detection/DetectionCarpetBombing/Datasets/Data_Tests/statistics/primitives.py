"""Small reusable statistical primitives with no domain orchestration."""

import numpy as np
import pandas as pd


def describe_numeric(series: pd.Series) -> dict[str, object]:
    """Return standard numeric distribution statistics as Python floats."""
    values = pd.to_numeric(series, errors="coerce").dropna()
    if values.empty:
        return {"count": 0}
    description = values.describe(percentiles=[0.05, 0.25, 0.5, 0.75, 0.95])
    return {str(key): float(value) for key, value in description.items()}


def column_quality(dataframe: pd.DataFrame) -> dict[str, dict[str, object]]:
    """Return dtype, missingness, and cardinality for every column."""
    denominator = max(len(dataframe), 1)
    return {
        str(column): {
            "dtype": str(dataframe[column].dtype),
            "missing_values": int(dataframe[column].isna().sum()),
            "missing_percentage": round(
                100.0 * float(dataframe[column].isna().sum()) / denominator, 4
            ),
            "unique_values": int(dataframe[column].nunique(dropna=True)),
        }
        for column in dataframe.columns
    }


def numeric_infinity_count(dataframe: pd.DataFrame) -> int:
    """Return positive and negative infinities remaining in numeric columns."""
    return sum(
        int(np.isinf(dataframe[column].to_numpy(dtype=float, na_value=np.nan)).sum())
        for column in dataframe.select_dtypes(include=[np.number]).columns
    )


def top_counts(series: pd.Series, top_n: int) -> dict[str, int]:
    """Return the most frequent non-null values with string keys."""
    return {
        str(key): int(value)
        for key, value in series.value_counts(dropna=True).head(top_n).items()
    }
