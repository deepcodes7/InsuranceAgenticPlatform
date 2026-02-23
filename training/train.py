"""
Model training pipeline.

Trains XGBoost (and optionally Random Forest for comparison), evaluates,
saves versioned artifacts, and updates the model registry.

Usage:
    python -m training.train
    python -m training.train --data data/raw/fraud_oracle.csv
"""

import argparse
import json
import os
import pickle
from datetime import datetime
from pathlib import Path

import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier

from training.preprocessing import run_preprocessing
from training.evaluate import evaluate_model, compare_models
from training.visualize import plot_feature_importance

# Project root (one level up from training/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "models"
OUTPUTS_DIR = ARTIFACTS_DIR / "outputs"
REGISTRY_PATH = ARTIFACTS_DIR / "registry.json"
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "fraud_oracle.csv"


# ------------------------------------------------------------------
# Versioning helpers
# ------------------------------------------------------------------

def _next_version() -> str:
    """Determine the next version string (v1, v2, ...) from registry."""
    if not REGISTRY_PATH.exists():
        return "v1"
    with open(REGISTRY_PATH, "r") as f:
        registry = json.load(f)
    existing = [v["version"] for v in registry.get("versions", [])]
    if not existing:
        return "v1"
    nums = [int(v.lstrip("v")) for v in existing if v.startswith("v")]
    return f"v{max(nums) + 1}"


def _update_registry(version: str, roc_auc: float, description: str) -> None:
    """Add a version entry and set it as active in registry.json."""
    if REGISTRY_PATH.exists():
        with open(REGISTRY_PATH, "r") as f:
            registry = json.load(f)
    else:
        registry = {"active_version": None, "versions": []}

    registry["active_version"] = version
    registry["versions"].append(
        {
            "version": version,
            "trained_date": datetime.now().strftime("%Y-%m-%d"),
            "roc_auc": round(roc_auc, 4),
            "description": description,
        }
    )

    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    with open(REGISTRY_PATH, "w") as f:
        json.dump(registry, f, indent=2)
    print(f"\nRegistry updated: {REGISTRY_PATH}")


# ------------------------------------------------------------------
# Save artifacts
# ------------------------------------------------------------------

def _save_artifacts(
    version: str,
    model,
    feature_columns: list,
    df,
    scale_pos_weight: float,
    metrics: dict,
    X_train,
    X_test,
) -> None:
    """Save all model artifacts into artifacts/models/<version>/."""
    version_dir = MODELS_DIR / version
    os.makedirs(version_dir, exist_ok=True)

    # 1. Model
    model_path = version_dir / "fraud_model.pkl"
    with open(model_path, "wb") as f:
        pickle.dump(model, f)
    print(f"  Model saved: {model_path}")

    # 2. Feature columns
    feat_path = version_dir / "feature_columns.pkl"
    with open(feat_path, "wb") as f:
        pickle.dump(feature_columns, f)
    print(f"  Feature columns saved: {feat_path} ({len(feature_columns)} features)")

    # 3. Preprocessing info
    preproc_path = version_dir / "preprocessing_info.pkl"
    preproc_info = {
        "original_columns": list(df.columns),
        "dropped_columns": ["FraudFound_P", "PolicyNumber", "RepNumber"],
        "n_encoded_features": len(feature_columns),
        "encoding_method": "one-hot with drop_first=True",
    }
    with open(preproc_path, "wb") as f:
        pickle.dump(preproc_info, f)
    print(f"  Preprocessing info saved: {preproc_path}")

    # 4. Metadata JSON
    meta_path = version_dir / "metadata.json"
    metadata = {
        "model_version": version,
        "trained_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "training_samples": len(X_train),
        "test_samples": len(X_test),
        "scale_pos_weight": float(scale_pos_weight),
        "n_features": len(feature_columns),
        "performance": metrics,
        "hyperparameters": {
            "n_estimators": 100,
            "max_depth": 5,
            "learning_rate": 0.1,
            "scale_pos_weight": float(scale_pos_weight),
            "random_state": 42,
        },
        "dataset": {
            "source": "Kaggle - Vehicle Claim Fraud Detection",
            "total_samples": len(df),
            "fraud_ratio": f"{(df['FraudFound_P'].sum() / len(df)):.2%}",
            "class_balance": f"{scale_pos_weight:.2f}:1",
        },
    }
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"  Metadata saved: {meta_path}")


# ------------------------------------------------------------------
# Main training pipeline
# ------------------------------------------------------------------

def train(data_path: str = None, description: str = "") -> None:
    """
    End-to-end training pipeline.

    1. Preprocess data
    2. Train XGBoost
    3. Train Random Forest (comparison)
    4. Evaluate both
    5. Save winning model artifacts as new version
    6. Update registry
    """
    if data_path is None:
        data_path = str(DEFAULT_DATA_PATH)

    # --- Preprocessing ---
    data = run_preprocessing(data_path)
    X_train = data["X_train"]
    X_test = data["X_test"]
    y_train = data["y_train"]
    y_test = data["y_test"]
    scale_pos_weight = data["scale_pos_weight"]
    feature_columns = data["feature_columns"]
    df = data["df"]

    # --- Train XGBoost ---
    print("\n" + "=" * 50)
    print("TRAINING XGBOOST MODEL")
    print("=" * 50)

    xgb_model = xgb.XGBClassifier(
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        scale_pos_weight=scale_pos_weight,
        random_state=42,
        eval_metric="logloss",
    )
    print("Training XGBoost...")
    xgb_model.fit(X_train, y_train)
    print("XGBoost training complete!")

    xgb_pred = xgb_model.predict(X_test)
    xgb_pred_proba = xgb_model.predict_proba(X_test)[:, 1]
    xgb_metrics = evaluate_model("XGBoost", y_test, xgb_pred, xgb_pred_proba)

    # --- Train Random Forest (comparison) ---
    print("\n" + "=" * 50)
    print("TRAINING RANDOM FOREST (COMPARISON)")
    print("=" * 50)

    rf_model = RandomForestClassifier(
        n_estimators=100,
        max_depth=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    print("Training Random Forest...")
    rf_model.fit(X_train, y_train)
    print("Random Forest training complete!")

    rf_pred = rf_model.predict(X_test)
    rf_pred_proba = rf_model.predict_proba(X_test)[:, 1]
    rf_metrics = evaluate_model("Random Forest", y_test, rf_pred, rf_pred_proba)

    # --- Compare ---
    best_name = compare_models({"XGBoost": xgb_metrics, "Random Forest": rf_metrics})

    # Use XGBoost as the production model (primary focus of this project)
    chosen_model = xgb_model
    chosen_metrics = xgb_metrics

    # --- Version & save ---
    version = _next_version()

    print("\n" + "=" * 50)
    print(f"SAVING ARTIFACTS (version: {version})")
    print("=" * 50)

    _save_artifacts(
        version=version,
        model=chosen_model,
        feature_columns=feature_columns,
        df=df,
        scale_pos_weight=scale_pos_weight,
        metrics=chosen_metrics,
        X_train=X_train,
        X_test=X_test,
    )

    # Feature importance plot
    output_dir = OUTPUTS_DIR / version
    plot_feature_importance(
        chosen_model,
        feature_columns,
        str(output_dir / "feature_importance.png"),
    )

    # Update registry
    if not description:
        description = f"XGBoost training run (ROC-AUC: {chosen_metrics['roc_auc']:.4f})"
    _update_registry(version, chosen_metrics["roc_auc"], description)

    print("\n" + "=" * 50)
    print(f"TRAINING COMPLETE! Model saved as {version}")
    print("=" * 50)
    print(f"\nArtifacts: {MODELS_DIR / version}/")
    print(f"Outputs:   {OUTPUTS_DIR / version}/")
    print(f"Registry:  {REGISTRY_PATH}")
    print(f"\nStart API: uvicorn app.main:app --reload")


# ------------------------------------------------------------------
# CLI
# ------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train the fraud detection model")
    parser.add_argument(
        "--data",
        type=str,
        default=None,
        help="Path to fraud_oracle.csv (default: data/raw/fraud_oracle.csv)",
    )
    parser.add_argument(
        "--description",
        type=str,
        default="",
        help="Description for this training run (stored in registry)",
    )
    args = parser.parse_args()
    train(data_path=args.data, description=args.description)
