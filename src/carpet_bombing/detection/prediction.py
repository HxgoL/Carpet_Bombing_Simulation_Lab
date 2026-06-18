from __future__ import annotations

import pandas as pd

from carpet_bombing.detection.features import FEATURE_COLUMNS


def predict_victims(
    model,
    window_df: pd.DataFrame,
    feature_cols: list[str] | None = None,
) -> pd.DataFrame:
    feature_cols = feature_cols or FEATURE_COLUMNS
    victim_class_index = list(model.classes_).index(1)
    scores = model.predict_proba(window_df[feature_cols])[:, victim_class_index]

    return (
        pd.DataFrame(
            {
                "dst_ip": window_df["dst_ip"].to_numpy(),
                "attack_score": scores,
            }
        )
        .sort_values("attack_score", ascending=False)
        .reset_index(drop=True)
    )
