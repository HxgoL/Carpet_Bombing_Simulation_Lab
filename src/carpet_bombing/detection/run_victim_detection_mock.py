from __future__ import annotations

from carpet_bombing.detection.evaluation import (
    evaluate_by_window_size,
    evaluate_model,
    evaluate_models,
    print_feature_importances,
)
from carpet_bombing.detection.features import FEATURE_COLUMNS
from carpet_bombing.detection.mock_dataset import generate_mock_dataset
from carpet_bombing.detection.prediction import predict_victims
from carpet_bombing.detection.training import split_by_scenario, train_model, train_models


def main() -> None:
    df = generate_mock_dataset()
    train_df, test_df = split_by_scenario(df)
    model = train_model(train_df)
    models = train_models(train_df)

    print(f"dataset rows: {len(df)}")
    print(f"train rows: {len(train_df)}")
    print(f"test rows: {len(test_df)}")
    print("scenario types:")
    print(df["scenario_type"].value_counts().to_string())
    print("window sizes:")
    print(df["window_size_seconds"].value_counts().sort_index().to_string())
    print()

    evaluate_model(model, test_df)
    print()
    evaluate_models(models, test_df)
    print()
    evaluate_by_window_size(model, test_df)
    print()
    print_feature_importances(model)
    print()

    victim_rows = test_df[test_df["label_is_victim"] == 1]
    window_start = victim_rows["window_start"].iloc[0]
    window_df = test_df[test_df["window_start"] == window_start]
    scores = predict_victims(model, window_df, FEATURE_COLUMNS)
    print("top suspected victims:")
    print(scores.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
