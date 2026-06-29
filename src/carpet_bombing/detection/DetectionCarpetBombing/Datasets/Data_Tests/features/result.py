"""Pandas-bearing output of carpet-bombing feature calculation."""

from dataclasses import dataclass

import pandas as pd


@dataclass(slots=True)
class CarpetFeatureResult:
    """Window features and explicit reasons for unavailable metric families."""

    dataframe: pd.DataFrame
    unavailable_metrics: dict[str, str]
