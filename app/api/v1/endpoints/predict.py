"""
Fraud prediction endpoints -- single and batch.
"""

from datetime import datetime

from fastapi import APIRouter, HTTPException

from app.core.logging import get_logger
from app.models.claim import (
    BatchClaimInput,
    BatchPredictionOutput,
    ClaimInput,
    PredictionOutput,
)
from app.services.fraud_service import fraud_service

logger = get_logger(__name__)

router = APIRouter(prefix="/predict", tags=["Prediction"])


@router.post("", response_model=PredictionOutput)
async def predict_single(claim: ClaimInput):
    """
    Predict fraud probability for a single insurance claim.

    ### Process
    1. Validate input data
    2. Preprocess features (one-hot encoding)
    3. Generate fraud probability
    4. Apply business rules for risk assessment
    5. Return prediction with recommendation

    ### Risk Levels
    - **High (>=70%)**: Urgent investigation required
    - **Medium (50-70%)**: Flag for review within 24 h
    - **Low (<50%)**: Standard processing or auto-approve
    """
    try:
        logger.info(
            "[predict] POST /predict request claim_id=%s",
            claim.claim_id,
        )
        # Exclude claim_id -- not a model feature
        claim_dict = claim.model_dump(exclude={"claim_id"})
        logger.debug("[predict] claim validated, calling fraud_service.predict")

        result = fraud_service.predict(claim_dict, claim_id=claim.claim_id)

        logger.info(
            "[predict] response claim_id=%s fraud_probability=%.4f risk_level=%s prediction=%s",
            claim.claim_id,
            result["fraud_probability"],
            result["risk_level"],
            result["prediction"],
        )

        return PredictionOutput(
            claim_id=claim.claim_id,
            model_version=fraud_service.version,
            timestamp=datetime.now().isoformat(),
            **result,
        )

    except Exception as e:
        logger.error(
            "[predict] FAILED claim_id=%s error=%s",
            claim.claim_id,
            e,
            exc_info=True,
        )
        raise HTTPException(status_code=500, detail=f"Prediction error: {e}")


@router.post("/batch", response_model=BatchPredictionOutput)
async def predict_batch(batch: BatchClaimInput):
    """
    Batch prediction for multiple claims (max 100).

    ### Use Cases
    - Nightly batch processing of submitted claims
    - Bulk rescoring of historical claims
    - Performance testing
    """
    try:
        logger.info("[predict] POST /predict/batch request count=%d", len(batch.claims))

        if len(batch.claims) > 100:
            raise HTTPException(
                status_code=400,
                detail="Batch size limited to 100 claims. Please split into smaller batches.",
            )

        predictions = []
        fraud_count = 0
        total_prob = 0.0

        for claim in batch.claims:
            pred = await predict_single(claim)
            predictions.append(pred)
            if pred.prediction in ("fraud", "suspicious"):
                fraud_count += 1
            total_prob += pred.fraud_probability

        avg_prob = total_prob / len(batch.claims)

        logger.info(
            "[predict] batch complete processed=%d fraud_flagged=%d avg_probability=%.4f",
            len(predictions),
            fraud_count,
            avg_prob,
        )

        return BatchPredictionOutput(
            predictions=predictions,
            total_processed=len(predictions),
            total_fraud_flagged=fraud_count,
            average_fraud_probability=round(avg_prob, 4),
            timestamp=datetime.now().isoformat(),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Batch prediction failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Batch prediction error: {e}")
