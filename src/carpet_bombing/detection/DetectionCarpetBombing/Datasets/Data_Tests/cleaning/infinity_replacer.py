"""Detection and replacement of textual and numeric infinite values."""

from dataclasses import dataclass
import re

import numpy as np
import pandas as pd


@dataclass(slots=True)
class InfinityReplacement:
    """Copied DataFrame and number of values replaced by missing values."""

    dataframe: pd.DataFrame
    replacement_count: int


def _count_infinities(dataframe: pd.DataFrame) -> int:
    """Count numeric and recognized textual infinity representations."""
    tokens = {"inf", "+inf", "-inf", "infinity", "+infinity", "-infinity"}
    count = 0
    for column in dataframe.columns:
        series = dataframe[column]
        if pd.api.types.is_numeric_dtype(series):
            count += int(
                np.isinf(series.to_numpy(dtype=float, na_value=np.nan)).sum()
            )
        elif pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
            count += int(
                series.astype("string").str.strip().str.casefold().isin(tokens).sum()
            )
    return count


def replace_infinities(dataframe: pd.DataFrame) -> InfinityReplacement:
    """Return a copy where positive/negative infinities become ``NaN``."""
    replacement_count = _count_infinities(dataframe)
    infinity_pattern = re.compile(r"^[+-]?(?:inf|infinity)$", re.IGNORECASE)
    replaced = dataframe.replace(infinity_pattern, np.nan, regex=True)
    replaced = replaced.replace([np.inf, -np.inf], np.nan)
    return InfinityReplacement(replaced, replacement_count)
