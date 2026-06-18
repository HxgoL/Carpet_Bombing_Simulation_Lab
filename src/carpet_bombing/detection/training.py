from __future__ import annotations

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from carpet_bombing.detection.features import FEATURE_COLUMNS, TARGET_COLUMN


def split_by_scenario(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    scenarios = df[["scenario_id", "scenario_type"]].drop_duplicates()
    train_scenarios, test_scenarios = train_test_split(
        scenarios["scenario_id"],
        test_size=test_size,
        random_state=random_state,
        stratify=scenarios["scenario_type"],
    )

    train_df = df[df["scenario_id"].isin(train_scenarios)].copy()
    test_df = df[df["scenario_id"].isin(test_scenarios)].copy()
    return train_df, test_df


def train_model(
    train_df: pd.DataFrame,
    feature_cols: list[str] | None = None,
    target_col: str = TARGET_COLUMN,
) -> RandomForestClassifier:
    feature_cols = feature_cols or FEATURE_COLUMNS
    model = RandomForestClassifier(
        n_estimators=200,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(train_df[feature_cols], train_df[target_col])
    return model


def build_models(random_state: int = 42) -> dict[str, object]:
    return {
        "random_forest": RandomForestClassifier(
            n_estimators=200,
            class_weight="balanced",
            random_state=random_state,
            n_jobs=-1,
        ),
        "logistic_regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(
                class_weight="balanced",
                max_iter=1000,
                random_state=random_state,
            ),
        ),
        "decision_tree": DecisionTreeClassifier(
            max_depth=6,
            class_weight="balanced",
            random_state=random_state,
        ),
    }


def train_models(
    train_df: pd.DataFrame,
    feature_cols: list[str] | None = None,
    target_col: str = TARGET_COLUMN,
) -> dict[str, object]:
    feature_cols = feature_cols or FEATURE_COLUMNS
    models = build_models()
    for model in models.values():
        model.fit(train_df[feature_cols], train_df[target_col])
    return models
