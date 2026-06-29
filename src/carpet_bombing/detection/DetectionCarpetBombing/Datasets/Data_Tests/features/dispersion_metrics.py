"""Pure destination-distribution metrics used by carpet-bombing windows."""

import numpy as np
import pandas as pd


def destination_entropy(destination_counts: pd.Series) -> float:
    """Return base-two Shannon entropy for positive destination flow counts."""
    positive_counts = destination_counts[destination_counts > 0].astype(float)
    if positive_counts.empty:
        return float("nan")
    shares = positive_counts / positive_counts.sum()
    return float(-(shares * np.log2(shares)).sum())


def destination_concentration(destination_counts: pd.Series) -> float:
    """Return the Herfindahl concentration of destination flow shares."""
    shares = destination_counts.astype(float) / destination_counts.sum()
    return float((shares**2).sum())


def top_destination_shares(destination_counts: pd.Series) -> tuple[float, float]:
    """Return shares held by the top one and top five destinations."""
    shares = destination_counts.astype(float) / destination_counts.sum()
    return float(shares.iloc[0]), float(shares.head(5).sum())
