"""
Hyperparameter tuning via GridSearchCV.

Reuses the shared preprocessing pipeline and evaluates the best
parameter combination against the default model.

Usage:
    python -m training.tune_hyperparameters
    python -m training.tune_hyperparameters --data data/raw/fraud_oracle.csv
"""

import argparse
import time
from pathlib import Path

import pandas as pd
import xgboost as xgb
from sklearn.model_selection import GridSearchCV
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score

from training.preprocessing import run_preprocessing
from training.evaluate import evaluate_model

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "fraud_oracle.csv"


def tune(data_path: str = None) -> None:
    """
    Run grid search hyperparameter tuning.

    1. Preprocess data (shared pipeline)
    2. Define parameter grid
    3. Run GridSearchCV with 3-fold CV
    4. Evaluate best model on test set
    5. Show top 5 parameter combinations
    """
    if data_path is None:
        data_path = str(DEFAULT_DATA_PATH)

    # --- Preprocessing (shared) ---
    data = run_preprocessing(data_path)
    X_train = data["X_train"]
    X_test = data["X_test"]
    y_train = data["y_train"]
    y_test = data["y_test"]
    scale_pos_weight = data["scale_pos_weight"]

    # --- Train default model for baseline ---
    print("\n" + "=" * 50)
    print("TRAINING DEFAULT MODEL (BASELINE)")
    print("=" * 50)

    default_model = xgb.XGBClassifier(
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        scale_pos_weight=scale_pos_weight,
        random_state=42,
        eval_metric="logloss",
    )
    default_model.fit(X_train, y_train)
    default_proba = default_model.predict_proba(X_test)[:, 1]
    default_roc_auc = roc_auc_score(y_test, default_proba)
    print(f"Default model ROC-AUC: {default_roc_auc:.4f}")

    # --- Define parameter grid ---
    print("\n" + "=" * 50)
    print("HYPERPARAMETER TUNING")
    print("=" * 50)

    param_grid = {
        "max_depth": [3, 5, 7],
        "learning_rate": [0.01, 0.1, 0.3],
        "n_estimators": [50, 100, 200],
    }

    total_combos = 1
    print("Parameter grid:")
    for param, values in param_grid.items():
        print(f"  {param}: {values}")
        total_combos *= len(values)
    print(f"\nTotal combinations: {total_combos}")
    print(f"Each with 3-fold CV = {total_combos * 3} models to train\n")

    # --- Grid search ---
    base_model = xgb.XGBClassifier(
        scale_pos_weight=scale_pos_weight,
        random_state=42,
        eval_metric="logloss",
    )

    grid_search = GridSearchCV(
        estimator=base_model,
        param_grid=param_grid,
        cv=3,
        scoring="roc_auc",
        n_jobs=-1,
        verbose=2,
        return_train_score=True,
    )

    print("Starting grid search...")
    start_time = time.time()
    grid_search.fit(X_train, y_train)
    elapsed = time.time() - start_time
    print(f"\nGrid search complete! Time: {elapsed / 60:.2f} minutes")

    # --- Best parameters ---
    print("\n" + "=" * 50)
    print("BEST PARAMETERS FOUND")
    print("=" * 50)
    print(f"Best parameters: {grid_search.best_params_}")
    print(f"Best CV ROC-AUC:  {grid_search.best_score_:.4f}")

    # --- Compare ---
    print("\n" + "=" * 50)
    print("PERFORMANCE COMPARISON")
    print("=" * 50)
    print(f"Default model (manual params): {default_roc_auc:.4f}")
    print(f"Tuned model (grid search):     {grid_search.best_score_:.4f}")
    improvement = grid_search.best_score_ - default_roc_auc
    print(f"Improvement: {improvement:+.4f} ({improvement / default_roc_auc * 100:+.2f}%)")

    # --- Evaluate best model on test set ---
    best_model = grid_search.best_estimator_
    best_pred = best_model.predict(X_test)
    best_pred_proba = best_model.predict_proba(X_test)[:, 1]

    evaluate_model("Tuned XGBoost", y_test, best_pred, best_pred_proba)

    # --- Top 5 combinations ---
    print("\n" + "=" * 50)
    print("TOP 5 PARAMETER COMBINATIONS")
    print("=" * 50)
    results_df = pd.DataFrame(grid_search.cv_results_)
    top_5 = results_df.nlargest(5, "mean_test_score")[
        ["params", "mean_test_score", "std_test_score", "mean_train_score"]
    ]
    for rank, (idx, row) in enumerate(top_5.iterrows(), 1):
        print(f"\nRank {rank}:")
        print(f"  Parameters:   {row['params']}")
        print(f"  CV ROC-AUC:   {row['mean_test_score']:.4f} (+/-{row['std_test_score']:.4f})")
        print(f"  Train ROC-AUC: {row['mean_train_score']:.4f}")
        gap = row["mean_train_score"] - row["mean_test_score"]
        if gap > 0.05:
            print(f"  WARNING: Overfitting detected (train-val gap: {gap:.4f})")

    print("\n" + "=" * 50)
    print("HYPERPARAMETER TUNING COMPLETE!")
    print("=" * 50)
    print("\nTo train a model with the best params, update training/train.py")
    print(f"Best params: {grid_search.best_params_}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hyperparameter tuning for fraud model")
    parser.add_argument(
        "--data",
        type=str,
        default=None,
        help="Path to fraud_oracle.csv (default: data/raw/fraud_oracle.csv)",
    )
    args = parser.parse_args()
    tune(data_path=args.data)
