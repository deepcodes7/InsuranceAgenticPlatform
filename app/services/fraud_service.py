"""
Fraud prediction service.

Loads model artifacts on initialization and provides preprocessing + inference
for incoming insurance claims.
"""

import json
import pickle
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from app.core.config import settings, REGISTRY_PATH
from app.core.logging import get_logger

logger = get_logger(__name__)


class FraudService:
    """Encapsulates model loading, preprocessing, and fraud prediction."""

    def __init__(self) -> None:
        self.model = None
        self.feature_columns: List[str] = []
        self.preprocessing_info: Dict[str, Any] = {}
        self.metadata: Dict[str, Any] = {}
        self.version: str = ""
        self._prediction_count: int = 0

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def load_model(self) -> None:
        """Load all model artifacts for the active version."""
        self.version = settings.active_model_version
        model_dir = settings.model_dir

        logger.info("Loading model artifacts (version: %s) ...", self.version)

        # 1. Trained model
        with open(settings.model_path, "rb") as f:
            self.model = pickle.load(f)
        logger.info("  Model loaded from %s", settings.model_path)

        # 2. Feature columns
        with open(settings.feature_columns_path, "rb") as f:
            self.feature_columns = pickle.load(f)
        logger.info("  Feature columns loaded (%d features)", len(self.feature_columns))

        # 3. Preprocessing info
        with open(settings.preprocessing_info_path, "rb") as f:
            self.preprocessing_info = pickle.load(f)
        logger.info("  Preprocessing info loaded")

        # 4. Metadata
        with open(settings.metadata_path, "r") as f:
            self.metadata = json.load(f)
        logger.info("  Metadata loaded")

        logger.info(
            "Model ready | version=%s | roc_auc=%.4f | features=%d",
            self.version,
            self.metadata.get("performance", {}).get("roc_auc", 0),
            len(self.feature_columns),
        )

    # ------------------------------------------------------------------
    # Preprocessing (mirrors training pipeline encoding)
    # ------------------------------------------------------------------

    def _preprocess(self, claim_dict: Dict[str, Any]) -> pd.DataFrame:
        """
        One-hot encode a single claim dict and align columns to match
        the feature set the model was trained on.
        """
        logger.debug(
            "[fraud_preprocess] INPUT keys=%s",
            sorted(claim_dict.keys()),
        )
        df = pd.DataFrame([claim_dict])

        # One-hot encode categorical columns.
        # NOTE: drop_first=False is intentional for single-row inference.
        # With drop_first=True a single row's only value per category is
        # treated as the "first" and dropped, zeroing out every categorical
        # feature.  The reindex step below already limits columns to those
        # the model expects (which excluded the reference categories during
        # training), so the result is correct.
        df_encoded = pd.get_dummies(df, drop_first=False)
        logger.debug(
            "[fraud_preprocess] AFTER get_dummies shape=%s columns=%d",
            df_encoded.shape,
            len(df_encoded.columns),
        )

        # Add any missing columns (categories not present in this claim)
        missing_cols = [c for c in self.feature_columns if c not in df_encoded.columns]
        if missing_cols:
            logger.debug("[fraud_preprocess] Filled %d missing feature columns with 0", len(missing_cols))
        for col in self.feature_columns:
            if col not in df_encoded.columns:
                df_encoded[col] = 0

        # Keep only required columns in the trained order
        df_encoded = df_encoded[self.feature_columns]
        logger.debug(
            "[fraud_preprocess] OUTPUT shape=%s feature_count=%d",
            df_encoded.shape,
            len(self.feature_columns),
        )
        return df_encoded

    # ------------------------------------------------------------------
    # Risk assessment business rules
    # ------------------------------------------------------------------

    @staticmethod
    def _assess_risk(fraud_prob: float) -> Tuple[str, str, str, str]:
        """
        Apply multi-tier risk rules.

        Returns (prediction, risk_level, recommendation, confidence).
        """
        if fraud_prob >= 0.7:
            return (
                "fraud",
                "high",
                "URGENT: Assign to senior investigator immediately. High fraud indicators detected.",
                "high",
            )
        elif fraud_prob >= 0.5:
            return (
                "fraud",
                "medium",
                "Flag for investigation within 24 hours. Multiple fraud signals present.",
                "medium",
            )
        elif fraud_prob >= 0.3:
            return (
                "suspicious",
                "low",
                "Monitor claim. Review if claim value exceeds $10,000.",
                "low",
            )
        else:
            return (
                "legitimate",
                "low",
                "Auto-approve with standard audit trail. Low fraud risk.",
                "high",
            )

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------

    def predict(self, claim_dict: Dict[str, Any], claim_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Run fraud prediction on a single claim.

        Args:
            claim_dict: Claim fields (excluding claim_id).
            claim_id: Optional claim id for logging (not used in model).

        Returns:
            Dict with fraud_probability, prediction, risk_level,
            recommendation, and confidence.
        """
        log_ref = claim_id or claim_dict.get("claim_id", "(no claim_id)")
        logger.info(
            "[fraud_predict] START claim_id=%s model_version=%s input_fields=%d",
            log_ref,
            self.version,
            len(claim_dict),
        )
        logger.debug(
            "[fraud_predict] INPUT claim_dict keys=%s",
            sorted(claim_dict.keys()),
        )

        df_encoded = self._preprocess(claim_dict)
        logger.info(
            "[fraud_predict] PREPROCESS done shape=(%d,%d) feature_count=%d",
            df_encoded.shape[0],
            df_encoded.shape[1],
            len(self.feature_columns),
        )

        fraud_prob = float(self.model.predict_proba(df_encoded)[0, 1])
        logger.info(
            "[fraud_predict] RAW_PROBABILITY=%.6f (fraud class probability)",
            fraud_prob,
        )

        prediction, risk_level, recommendation, confidence = self._assess_risk(fraud_prob)
        logger.info(
            "[fraud_predict] RISK_ASSESSMENT prediction=%s risk_level=%s confidence=%s",
            prediction,
            risk_level,
            confidence,
        )
        logger.info(
            "[fraud_predict] RECOMMENDATION %s",
            recommendation,
        )

        self._prediction_count += 1
        result = {
            "fraud_probability": round(fraud_prob, 4),
            "prediction": prediction,
            "risk_level": risk_level,
            "recommendation": recommendation,
            "confidence": confidence,
        }
        logger.info(
            "[fraud_predict] END claim_id=%s prediction=%s risk_level=%s fraud_probability=%.4f total_predictions=%d",
            log_ref,
            result["prediction"],
            result["risk_level"],
            result["fraud_probability"],
            self._prediction_count,
        )
        return result

    # ------------------------------------------------------------------
    # Info helpers
    # ------------------------------------------------------------------

    @property
    def prediction_count(self) -> int:
        return self._prediction_count

    def get_available_versions(self) -> List[Dict[str, Any]]:
        """Return all versions listed in registry.json."""
        if not REGISTRY_PATH.exists():
            return []
        with open(REGISTRY_PATH, "r") as f:
            registry = json.load(f)
        return registry.get("versions", [])


# Module-level singleton — initialised at app startup via main.py
fraud_service = FraudService()
