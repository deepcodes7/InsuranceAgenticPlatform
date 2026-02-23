"""
Claims Severity Training Pipeline
==================================
Trains an XGBoost regressor to predict insurance claim severity (dollar amount)
using the Allstate Claims dataset.

Run with:
    python -m training.train_severity

Artifacts saved to: artifacts/models/severity_v1/
"""

import json
import os
import pickle
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBRegressor

# -----------------------------------------------------------------
# Paths
# -----------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "raw"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts" / "models" / "severity_v1"

ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("INSURANCE CLAIMS SEVERITY PREDICTION - TRAINING PIPELINE")
print("=" * 70)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Artifacts dir: {ARTIFACTS_DIR}\n")

# -----------------------------------------------------------------
# 1. Load data
# -----------------------------------------------------------------

csv_path = DATA_DIR / "allstate_claims.csv"
print(f"Loading data from {csv_path} ...")
df = pd.read_csv(csv_path)
print(f"  Shape: {df.shape[0]:,} rows x {df.shape[1]} columns")

target = df["loss"]
skewness = target.skew()
print(f"\n  Target 'loss': min=${target.min():,.2f}  max=${target.max():,.2f}  "
      f"mean=${target.mean():,.2f}  skewness={skewness:.2f}")

# -----------------------------------------------------------------
# 2. Log transform
# -----------------------------------------------------------------

print("\nApplying log1p transformation to target ...")
df["log_loss"] = np.log1p(df["loss"])
log_target = df["log_loss"]
print(f"  Transformed skewness: {log_target.skew():.2f}")

# -----------------------------------------------------------------
# 3. Feature preparation
# -----------------------------------------------------------------

features_to_drop = ["id", "loss", "log_loss"] if "id" in df.columns else ["loss", "log_loss"]
X = df.drop(features_to_drop, axis=1)
y = df["log_loss"]

cat_cols = X.select_dtypes(include=["object"]).columns.tolist()
num_cols = X.select_dtypes(include=["int64", "float64"]).columns.tolist()
print(f"\nFeatures: {len(cat_cols)} categorical, {len(num_cols)} numerical = {X.shape[1]} total")

# -----------------------------------------------------------------
# 4. Label encoding
# -----------------------------------------------------------------

print(f"Label encoding {len(cat_cols)} categorical features ...")
label_encoders = {}
X_encoded = X.copy()

for col in cat_cols:
    le = LabelEncoder()
    X_encoded[col] = le.fit_transform(X[col].astype(str))
    label_encoders[col] = le

print(f"  Encoded shape: {X_encoded.shape}")

# -----------------------------------------------------------------
# 5. Train/test split
# -----------------------------------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X_encoded, y, test_size=0.2, random_state=42
)
print(f"\nTrain: {X_train.shape[0]:,}  Test: {X_test.shape[0]:,}")

# -----------------------------------------------------------------
# 6. Baseline - Linear Regression
# -----------------------------------------------------------------

print("\nTraining baseline (Linear Regression) ...")
lr_model = LinearRegression()
lr_model.fit(X_train, y_train)

y_pred_lr = np.expm1(lr_model.predict(X_test))
y_test_actual = np.expm1(y_test)

mae_lr = mean_absolute_error(y_test_actual, y_pred_lr)
rmse_lr = np.sqrt(mean_squared_error(y_test_actual, y_pred_lr))
r2_lr = r2_score(y_test_actual, y_pred_lr)
mape_lr = mean_absolute_percentage_error(y_test_actual, y_pred_lr) * 100

print(f"  MAE=${mae_lr:,.2f}  RMSE=${rmse_lr:,.2f}  R²={r2_lr:.4f}  MAPE={mape_lr:.1f}%")

# -----------------------------------------------------------------
# 7. XGBoost Regressor
# -----------------------------------------------------------------

hyperparameters = {
    "objective": "reg:squarederror",
    "n_estimators": 100,
    "max_depth": 5,
    "learning_rate": 0.1,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "reg_alpha": 0,
    "reg_lambda": 1.0,
    "random_state": 42,
    "n_jobs": -1,
}

print("\nTraining XGBoost Regressor ...")
for k, v in hyperparameters.items():
    print(f"  {k}: {v}")

xgb_model = XGBRegressor(**hyperparameters)
xgb_model.fit(X_train, y_train)

y_pred_xgb = np.expm1(xgb_model.predict(X_test))

mae_xgb = mean_absolute_error(y_test_actual, y_pred_xgb)
rmse_xgb = np.sqrt(mean_squared_error(y_test_actual, y_pred_xgb))
r2_xgb = r2_score(y_test_actual, y_pred_xgb)
mape_xgb = mean_absolute_percentage_error(y_test_actual, y_pred_xgb) * 100

print(f"\n  MAE=${mae_xgb:,.2f}  RMSE=${rmse_xgb:,.2f}  R²={r2_xgb:.4f}  MAPE={mape_xgb:.1f}%")

# -----------------------------------------------------------------
# 8. Comparison
# -----------------------------------------------------------------

mae_improvement = ((mae_lr - mae_xgb) / mae_lr) * 100
rmse_improvement = ((rmse_lr - rmse_xgb) / rmse_lr) * 100
r2_improvement = ((r2_xgb - r2_lr) / r2_lr) * 100 if r2_lr != 0 else 0

print(f"\nXGBoost vs Baseline:")
print(f"  MAE  improved by {mae_improvement:.1f}%")
print(f"  RMSE improved by {rmse_improvement:.1f}%")
print(f"  R²   improved by {r2_improvement:.1f}%")

# Feature importance
feature_importance = pd.DataFrame({
    "feature": X_train.columns,
    "importance": xgb_model.feature_importances_,
}).sort_values("importance", ascending=False)

top_10_features = feature_importance.head(10)["feature"].tolist()
print(f"\nTop 5 features: {top_10_features[:5]}")

# -----------------------------------------------------------------
# 9. Save artifacts
# -----------------------------------------------------------------

print(f"\nSaving artifacts to {ARTIFACTS_DIR} ...")

# XGBoost model
with open(ARTIFACTS_DIR / "xgboost_regressor.pkl", "wb") as f:
    pickle.dump(xgb_model, f)
print("  xgboost_regressor.pkl")

# Label encoders
with open(ARTIFACTS_DIR / "label_encoders.pkl", "wb") as f:
    pickle.dump(label_encoders, f)
print(f"  label_encoders.pkl ({len(label_encoders)} encoders)")

# Feature names
feature_names = X_encoded.columns.tolist()
with open(ARTIFACTS_DIR / "feature_names.pkl", "wb") as f:
    pickle.dump(feature_names, f)
print(f"  feature_names.pkl ({len(feature_names)} features)")

# Feature importance CSV
feature_importance.to_csv(ARTIFACTS_DIR / "feature_importance.csv", index=False)
print("  feature_importance.csv")

# Metadata
metadata = {
    "model_version": "1.0",
    "trained_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "dataset_size": len(df),
    "training_samples": len(X_train),
    "test_samples": len(X_test),
    "n_features": X_train.shape[1],
    "categorical_features": len(cat_cols),
    "numerical_features": len(num_cols),
    "target_transformation": "log1p",
    "encoding_method": "label_encoding",
    "original_target_skewness": float(skewness),
    "transformed_target_skewness": float(log_target.skew()),
    "baseline_performance": {
        "model": "Linear Regression",
        "mae": float(mae_lr),
        "rmse": float(rmse_lr),
        "r2": float(r2_lr),
        "mape": float(mape_lr),
    },
    "xgboost_performance": {
        "model": "XGBoost Regressor",
        "hyperparameters": hyperparameters,
        "mae": float(mae_xgb),
        "rmse": float(rmse_xgb),
        "r2": float(r2_xgb),
        "mape": float(mape_xgb),
    },
    "improvement": {
        "mae_improvement_pct": float(mae_improvement),
        "rmse_improvement_pct": float(rmse_improvement),
        "r2_improvement_pct": float(r2_improvement),
        "mae_reduction_dollars": float(mae_lr - mae_xgb),
    },
    "top_10_features": top_10_features,
}

with open(ARTIFACTS_DIR / "metadata.json", "w") as f:
    json.dump(metadata, f, indent=2)
print("  metadata.json")

# -----------------------------------------------------------------
# Summary
# -----------------------------------------------------------------

print("\n" + "=" * 70)
print("TRAINING COMPLETE")
print("=" * 70)
print(f"""
  Dataset:    {len(df):,} claims
  Features:   {X_train.shape[1]} ({len(cat_cols)} cat + {len(num_cols)} num)
  
  Baseline:   MAE=${mae_lr:,.2f}  R²={r2_lr:.4f}
  XGBoost:    MAE=${mae_xgb:,.2f}  R²={r2_xgb:.4f}
  Improvement: {mae_improvement:.1f}% MAE reduction

  Artifacts saved to: {ARTIFACTS_DIR}
  
  Next: Start the API with
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
""")
