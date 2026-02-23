"""
Visualization utilities for model analysis.
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import xgboost as xgb


def plot_feature_importance(
    model: xgb.XGBClassifier,
    feature_names: list,
    output_path: str,
    top_n: int = 15,
) -> None:
    """
    Plot and save feature importance chart.

    Args:
        model: Trained XGBoost model.
        feature_names: List of feature column names.
        output_path: File path to save the PNG.
        top_n: Number of top features to display.
    """
    print("\n" + "=" * 50)
    print("FEATURE IMPORTANCE")
    print("=" * 50)

    # Print top features as table
    importance_df = pd.DataFrame(
        {"feature": feature_names, "importance": model.feature_importances_}
    ).sort_values("importance", ascending=False)
    print(f"\nTop 20 Most Important Features:")
    print(importance_df.head(20).to_string(index=False))

    # Plot
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    plt.figure(figsize=(10, 8))
    xgb.plot_importance(model, max_num_features=top_n, importance_type="weight")
    plt.title(f"Top {top_n} Features for Fraud Detection", fontsize=14, fontweight="bold")
    plt.xlabel("Number of times used in splits (F score)", fontsize=12)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"\nFeature importance plot saved: {output_path}")
