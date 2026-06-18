from __future__ import annotations

import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from carpet_bombing.detection.features import FEATURE_COLUMNS, TARGET_COLUMN


def evaluate_model(
    model,
    test_df: pd.DataFrame,
    feature_cols: list[str] | None = None,
    target_col: str = TARGET_COLUMN,
) -> dict[str, float]:
    feature_cols = feature_cols or FEATURE_COLUMNS
    y_true = test_df[target_col]
    y_pred = model.predict(test_df[feature_cols])

    metrics = {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1_score": f1_score(y_true, y_pred, zero_division=0),
    }

    for name, value in metrics.items():
        print(f"{name}: {value:.3f}")

    print("confusion matrix:")
    print(confusion_matrix(y_true, y_pred))
    return metrics


def print_feature_importances(model, feature_cols: list[str] | None = None) -> None:
    feature_cols = feature_cols or FEATURE_COLUMNS
    importances = pd.DataFrame(
        {
            "feature": feature_cols,
            "importance": model.feature_importances_,
        }
    ).sort_values("importance", ascending=False)

    print("feature importances:")
    print(importances.to_string(index=False))
