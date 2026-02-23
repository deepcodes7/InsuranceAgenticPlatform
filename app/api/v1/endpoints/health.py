"""
Health and model information endpoints.
"""

from datetime import datetime

from fastapi import APIRouter

from app.models.common import HealthResponse, ModelInfoResponse, ModelVersionInfo
from app.services.fraud_service import fraud_service

router = APIRouter(tags=["General"])

# Track startup time for uptime calculation
_startup_time = datetime.now()


@router.get("/")
async def root():
    """Root endpoint -- API information."""
    return {
        "service": "Insurance Fraud Detection API",
        "version": fraud_service.version,
        "status": "running",
        "endpoints": {
            "/docs": "Interactive API documentation (Swagger UI)",
            "/redoc": "Alternative API documentation (ReDoc)",
            "/health": "Health check endpoint",
            "/model-info": "Model metadata and performance",
            "/api/v1/predict": "Single claim prediction (POST)",
            "/api/v1/predict/batch": "Batch claim prediction (POST)",
        },
        "timestamp": datetime.now().isoformat(),
    }


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for load balancers and monitoring."""
    uptime = (datetime.now() - _startup_time).total_seconds()

    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        model_version=fraud_service.version,
        predictions_served=fraud_service.prediction_count,
        uptime_seconds=round(uptime, 2),
    )


@router.get("/model-info", response_model=ModelInfoResponse)
async def get_model_info():
    """Detailed model metadata, performance metrics, and available versions."""
    versions_raw = fraud_service.get_available_versions()
    versions = [ModelVersionInfo(**v) for v in versions_raw]

    return ModelInfoResponse(
        active_version=fraud_service.version,
        available_versions=versions,
        model_metadata=fraud_service.metadata,
        preprocessing={
            "n_features": len(fraud_service.feature_columns),
            "dropped_columns": fraud_service.preprocessing_info.get("dropped_columns", []),
            "encoding": "one-hot with drop_first=True",
        },
    )
