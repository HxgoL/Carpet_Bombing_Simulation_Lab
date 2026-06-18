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


def evaluate_models(
    models: dict[str, object],
    test_df: pd.DataFrame,
    feature_cols: list[str] | None = None,
    target_col: str = TARGET_COLUMN,
) -> pd.DataFrame:
    feature_cols = feature_cols or FEATURE_COLUMNS
    rows = []

    for name, model in models.items():
        y_true = test_df[target_col]
        y_pred = model.predict(test_df[feature_cols])
        rows.append(
            {
                "model": name,
                "accuracy": accuracy_score(y_true, y_pred),
                "precision": precision_score(y_true, y_pred, zero_division=0),
                "recall": recall_score(y_true, y_pred, zero_division=0),
                "f1_score": f1_score(y_true, y_pred, zero_division=0),
            }
        )

    results = pd.DataFrame(rows).sort_values("f1_score", ascending=False)
    print("model comparison:")
    print(results.to_string(index=False, float_format=lambda value: f"{value:.3f}"))
    return results


def evaluate_by_window_size(
    model,
    test_df: pd.DataFrame,
    feature_cols: list[str] | None = None,
    target_col: str = TARGET_COLUMN,
) -> pd.DataFrame:
    feature_cols = feature_cols or FEATURE_COLUMNS
    rows = []

    for window_size, window_df in test_df.groupby("window_size_seconds"):
        y_true = window_df[target_col]
        y_pred = model.predict(window_df[feature_cols])
        rows.append(
            {
                "window_size_seconds": window_size,
                "precision": precision_score(y_true, y_pred, zero_division=0),
                "recall": recall_score(y_true, y_pred, zero_division=0),
                "f1_score": f1_score(y_true, y_pred, zero_division=0),
            }
        )

    results = pd.DataFrame(rows).sort_values("window_size_seconds")
    print("random forest by window size:")
    print(results.to_string(index=False, float_format=lambda value: f"{value:.3f}"))
    return results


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
