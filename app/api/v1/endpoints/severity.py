"""
Claims severity prediction endpoints -- single, batch, and sample.
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.core.logging import get_logger
from app.models.severity import (
    SeverityBatchInput,
    SeverityBatchOutput,
    SeverityClaimInput,
    SeverityModelInfoOutput,
    SeverityPredictionOutput,
    SeveritySampleOutput,
)
from app.services.severity_service import severity_service

logger = get_logger(__name__)

router = APIRouter(prefix="/severity", tags=["Severity"])


@router.post("/predict", response_model=SeverityPredictionOutput)
async def predict_severity(claim: SeverityClaimInput):
    """
    Predict claim severity (dollar amount) for a single insurance claim.

    ### Process
    1. Validate input features
    2. Label-encode categorical features
    3. Predict in log-space using XGBoost regressor
    4. Inverse-transform to dollar amount
    5. Apply severity tiers and priority routing

    ### Severity Tiers
    - **Critical (>=$25K)**: Senior adjuster, urgent handling
    - **High ($10-25K)**: Experienced adjuster, 24h assignment
    - **Medium ($5-10K)**: Standard adjuster, routine review
    - **Low ($2-5K)**: Streamlined review process
    - **Minimal (<$2K)**: Fast-track, auto-approval eligible
    """
    try:
        logger.info(
            "[severity] POST /severity/predict claim_id=%s",
            claim.claim_id,
        )

        result = severity_service.predict(
            claim.features, claim_id=claim.claim_id
        )

        logger.info(
            "[severity] response claim_id=%s amount=$%.2f severity=%s",
            claim.claim_id,
            result["predicted_amount"],
            result["severity_level"],
        )

        return SeverityPredictionOutput(
            claim_id=claim.claim_id,
            model_version=severity_service.metadata.get("model_version", "1.0"),
            timestamp=datetime.now().isoformat(),
            **result,
        )

    except Exception as e:
        logger.error(
            "[severity] FAILED claim_id=%s error=%s",
            claim.claim_id,
            e,
            exc_info=True,
        )
        raise HTTPException(
            status_code=500, detail=f"Severity prediction error: {e}"
        )


@router.post("/predict/batch", response_model=SeverityBatchOutput)
async def predict_severity_batch(batch: SeverityBatchInput):
    """
    Batch severity prediction for multiple claims (max 100).

    ### Use Cases
    - Batch triage of incoming claims
    - Reserve allocation for pending claims portfolio
    - Workload planning for adjuster teams
    """
    try:
        logger.info(
            "[severity] POST /severity/predict/batch count=%d",
            len(batch.claims),
        )

        if len(batch.claims) > 100:
            raise HTTPException(
                status_code=400,
                detail="Batch size limited to 100 claims.",
            )

        predictions = []
        severity_counts: dict = {}
        total_amount = 0.0

        for claim in batch.claims:
            result = severity_service.predict(
                claim.features, claim_id=claim.claim_id
            )
            pred = SeverityPredictionOutput(
                claim_id=claim.claim_id,
                model_version=severity_service.metadata.get(
                    "model_version", "1.0"
                ),
                timestamp=datetime.now().isoformat(),
                **result,
            )
            predictions.append(pred)
            total_amount += pred.predicted_amount
            severity_counts[pred.severity_level] = (
                severity_counts.get(pred.severity_level, 0) + 1
            )

        avg_amount = total_amount / len(predictions) if predictions else 0

        return SeverityBatchOutput(
            predictions=predictions,
            total_processed=len(predictions),
            average_predicted_amount=round(avg_amount, 2),
            severity_distribution=severity_counts,
            timestamp=datetime.now().isoformat(),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Severity batch prediction failed: %s", e, exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"Batch severity error: {e}"
        )


@router.get("/sample", response_model=SeveritySampleOutput)
async def get_sample_predictions(
    n: Optional[int] = Query(
        default=5, ge=1, le=20, description="Number of sample claims (1-20)"
    ),
):
    """
    Predict severity on random sample claims from the dataset.

    Returns predictions alongside actual claim amounts for comparison.
    Useful for demos and model evaluation.
    """
    try:
        logger.info("[severity] GET /severity/sample n=%d", n)

        sample_claims = severity_service.get_sample_claims(n=n)
        results = severity_service.predict_batch(sample_claims)

        predictions = []
        total_predicted = 0.0
        total_actual = 0.0
        total_error = 0.0
        total_error_pct = 0.0
        count_with_actual = 0

        for i, result in enumerate(results):
            pred = SeverityPredictionOutput(
                claim_id=f"SAMPLE-{i + 1:04d}",
                model_version=severity_service.metadata.get(
                    "model_version", "1.0"
                ),
                timestamp=datetime.now().isoformat(),
                **result,
            )
            predictions.append(pred)
            total_predicted += pred.predicted_amount
            if pred.actual_amount is not None:
                total_actual += pred.actual_amount
                total_error += pred.error or 0
                total_error_pct += pred.error_pct or 0
                count_with_actual += 1

        avg_predicted = total_predicted / len(predictions) if predictions else 0
        avg_actual = (
            total_actual / count_with_actual if count_with_actual else None
        )
        avg_error = (
            total_error / count_with_actual if count_with_actual else None
        )
        avg_error_pct = (
            total_error_pct / count_with_actual if count_with_actual else None
        )

        return SeveritySampleOutput(
            predictions=predictions,
            total_processed=len(predictions),
            average_predicted_amount=round(avg_predicted, 2),
            average_actual_amount=(
                round(avg_actual, 2) if avg_actual is not None else None
            ),
            average_error=(
                round(avg_error, 2) if avg_error is not None else None
            ),
            average_error_pct=(
                round(avg_error_pct, 1) if avg_error_pct is not None else None
            ),
            model_info=severity_service.get_model_info(),
            timestamp=datetime.now().isoformat(),
        )

    except Exception as e:
        logger.error("Sample prediction failed: %s", e, exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"Sample prediction error: {e}"
        )


@router.get("/model-info", response_model=SeverityModelInfoOutput)
async def get_severity_model_info():
    """Return severity model metadata, performance metrics, and top features."""
    return SeverityModelInfoOutput(**severity_service.get_model_info())
