"""
Claims severity prediction service.

Loads XGBoost regressor artifacts and provides preprocessing + inference
for predicting insurance claim severity (dollar amount).
"""

import json
import pickle
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from app.core.config import settings, DATA_DIR
from app.core.logging import get_logger

logger = get_logger(__name__)


class SeverityService:
    """Encapsulates model loading, preprocessing, and severity prediction."""

    def __init__(self) -> None:
        self.model = None
        self.label_encoders: Dict[str, Any] = {}
        self.feature_names: List[str] = []
        self.metadata: Dict[str, Any] = {}
        self._prediction_count: int = 0
        self._sample_data: Optional[pd.DataFrame] = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def load_model(self) -> None:
        """Load all severity model artifacts."""
        model_dir = settings.severity_model_dir
        logger.info("Loading severity model artifacts from %s ...", model_dir)

        # 1. Trained XGBoost regressor
        with open(settings.severity_model_path, "rb") as f:
            self.model = pickle.load(f)
        logger.info("  Severity model loaded from %s", settings.severity_model_path)

        # 2. Label encoders (for categorical features)
        with open(settings.severity_label_encoders_path, "rb") as f:
            self.label_encoders = pickle.load(f)
        logger.info(
            "  Label encoders loaded (%d encoders)", len(self.label_encoders)
        )

        # 3. Feature names (correct column order)
        with open(settings.severity_feature_names_path, "rb") as f:
            self.feature_names = pickle.load(f)
        logger.info(
            "  Feature names loaded (%d features)", len(self.feature_names)
        )

        # 4. Metadata
        with open(settings.severity_metadata_path, "r") as f:
            self.metadata = json.load(f)
        logger.info("  Severity metadata loaded")

        perf = self.metadata.get("xgboost_performance", {})
        logger.info(
            "Severity model ready | MAE=$%.2f | R²=%.4f | features=%d",
            perf.get("mae", 0),
            perf.get("r2", 0),
            len(self.feature_names),
        )

    # ------------------------------------------------------------------
    # Sample data loading (for demo / try-it-out)
    # ------------------------------------------------------------------

    def _load_sample_data(self) -> pd.DataFrame:
        """Load the raw allstate claims CSV for sampling."""
        if self._sample_data is None:
            csv_path = DATA_DIR / "raw" / "allstate_claims.csv"
            logger.info("Loading sample data from %s", csv_path)
            self._sample_data = pd.read_csv(csv_path)
            logger.info(
                "Sample data loaded: %d rows × %d columns",
                self._sample_data.shape[0],
                self._sample_data.shape[1],
            )
        return self._sample_data

    def get_sample_claims(self, n: int = 5) -> List[Dict[str, Any]]:
        """
        Return n random claims from the dataset for demo predictions.
        Each dict includes the raw features plus the actual loss amount.
        """
        df = self._load_sample_data()
        samples = df.sample(n=min(n, len(df)), random_state=None)
        results = []
        for _, row in samples.iterrows():
            claim = row.to_dict()
            actual_loss = claim.pop("loss", None)
            claim.pop("id", None)
            results.append(
                {"features": claim, "actual_loss": actual_loss}
            )
        return results

    # ------------------------------------------------------------------
    # Preprocessing (mirrors training pipeline)
    # ------------------------------------------------------------------

    def _preprocess(self, claim_dict: Dict[str, Any]) -> pd.DataFrame:
        """
        Label-encode categorical features and align columns to match
        the feature set the model was trained on.
        """
        df = pd.DataFrame([claim_dict])

        # Apply label encoding to categorical features
        for col, encoder in self.label_encoders.items():
            if col in df.columns:
                try:
                    df[col] = encoder.transform(df[col].astype(str))
                except ValueError:
                    # Unseen category: default to 0 (first known category)
                    logger.warning(
                        "Unseen category in column '%s', defaulting to 0", col
                    )
                    df[col] = 0

        # Ensure all features present and in correct order
        for col in self.feature_names:
            if col not in df.columns:
                df[col] = 0

        df = df[self.feature_names]
        return df

    # ------------------------------------------------------------------
    # Severity assessment business rules
    # ------------------------------------------------------------------

    @staticmethod
    def _assess_severity(predicted_amount: float) -> Tuple[str, str, str]:
        """
        Apply severity tier rules.

        Returns (severity_level, priority, recommendation).
        """
        if predicted_amount >= 25000:
            return (
                "critical",
                "urgent",
                "URGENT: Route to senior adjuster immediately. "
                "High-value claim requires expedited handling and detailed investigation.",
            )
        elif predicted_amount >= 10000:
            return (
                "high",
                "high",
                "Assign to experienced adjuster within 24 hours. "
                "Significant claim value warrants thorough review.",
            )
        elif predicted_amount >= 5000:
            return (
                "medium",
                "standard",
                "Standard processing queue. "
                "Assign to mid-level adjuster for routine evaluation.",
            )
        elif predicted_amount >= 2000:
            return (
                "low",
                "standard",
                "Standard processing. "
                "Eligible for streamlined review process.",
            )
        else:
            return (
                "minimal",
                "low",
                "Fast-track processing. "
                "Eligible for auto-approval with standard audit trail.",
            )

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------

    def predict(
        self, claim_dict: Dict[str, Any], claim_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Predict severity (dollar amount) for a single claim.

        The model predicts in log-space; we inverse-transform to dollars.
        """
        log_ref = claim_id or "(no claim_id)"
        logger.info(
            "[severity_predict] START claim_id=%s input_fields=%d",
            log_ref,
            len(claim_dict),
        )

        df_encoded = self._preprocess(claim_dict)

        # Predict in log-space
        log_prediction = float(self.model.predict(df_encoded)[0])

        # Inverse transform: exp(log_prediction) - 1
        predicted_amount = float(np.expm1(log_prediction))
        predicted_amount = max(predicted_amount, 0)  # floor at $0

        severity_level, priority, recommendation = self._assess_severity(
            predicted_amount
        )

        self._prediction_count += 1

        result = {
            "predicted_amount": round(predicted_amount, 2),
            "log_prediction": round(log_prediction, 4),
            "severity_level": severity_level,
            "priority": priority,
            "recommendation": recommendation,
        }

        logger.info(
            "[severity_predict] END claim_id=%s amount=$%.2f severity=%s priority=%s total=%d",
            log_ref,
            predicted_amount,
            severity_level,
            priority,
            self._prediction_count,
        )
        return result

    def predict_batch(
        self, claims: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Predict severity for multiple claims."""
        results = []
        for i, claim_data in enumerate(claims):
            features = claim_data.get("features", claim_data)
            actual_loss = claim_data.get("actual_loss")
            result = self.predict(features, claim_id=f"sample-{i + 1}")
            if actual_loss is not None:
                result["actual_amount"] = round(float(actual_loss), 2)
                error = abs(actual_loss - result["predicted_amount"])
                result["error"] = round(error, 2)
                error_pct = (error / actual_loss * 100) if actual_loss > 0 else 0
                result["error_pct"] = round(error_pct, 1)
            results.append(result)
        return results

    # ------------------------------------------------------------------
    # Info helpers
    # ------------------------------------------------------------------

    @property
    def prediction_count(self) -> int:
        return self._prediction_count

    def get_model_info(self) -> Dict[str, Any]:
        """Return model metadata and performance metrics."""
        perf = self.metadata.get("xgboost_performance", {})
        baseline = self.metadata.get("baseline_performance", {})
        improvement = self.metadata.get("improvement", {})
        return {
            "model": "XGBoost Regressor",
            "version": self.metadata.get("model_version", "1.0"),
            "target_transformation": self.metadata.get(
                "target_transformation", "log1p"
            ),
            "encoding_method": self.metadata.get(
                "encoding_method", "label_encoding"
            ),
            "n_features": len(self.feature_names),
            "dataset_size": self.metadata.get("dataset_size", 0),
            "xgboost_performance": {
                "mae": perf.get("mae", 0),
                "rmse": perf.get("rmse", 0),
                "r2": perf.get("r2", 0),
                "mape": perf.get("mape", 0),
            },
            "baseline_performance": {
                "model": baseline.get("model", "Linear Regression"),
                "mae": baseline.get("mae", 0),
                "r2": baseline.get("r2", 0),
            },
            "improvement": {
                "mae_improvement_pct": improvement.get(
                    "mae_improvement_pct", 0
                ),
                "r2_improvement_pct": improvement.get(
                    "r2_improvement_pct", 0
                ),
            },
            "top_features": self.metadata.get("top_10_features", []),
            "predictions_served": self._prediction_count,
        }


# Module-level singleton — initialised at app startup via main.py
severity_service = SeverityService()
