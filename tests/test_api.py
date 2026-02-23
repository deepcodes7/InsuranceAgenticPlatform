"""
Tests for the FastAPI endpoints.

Uses httpx AsyncClient for async endpoint testing.
"""

import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_root_endpoint():
    """Root should return service info."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "Insurance Fraud Detection API"
    assert "endpoints" in data


@pytest.mark.anyio
async def test_health_endpoint():
    """Health check should return healthy status."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "model_version" in data


@pytest.mark.anyio
async def test_predict_endpoint():
    """Predict should return a fraud prediction."""
    payload = {
        "claim_id": "TEST-001",
        "Age": 25,
        "Year": 2020,
        "Deductible": 400,
        "WeekOfMonthClaimed": 4,
        "Fault": "Third Party",
        "Make": "Honda",
        "Sex": "Male",
        "MaritalStatus": "Single",
        "PolicyType": "Sedan - Liability",
        "BasePolicy": "Liability",
        "VehicleCategory": "Sedan",
        "VehiclePrice": 15000,
        "Month": "Dec",
        "DayOfWeek": "Friday",
        "DayOfWeekClaimed": "Friday",
        "MonthClaimed": "Dec",
        "WeekOfMonth": 4,
        "AccidentArea": "Urban",
        "PoliceReportFiled": "No",
        "WitnessPresent": "No",
        "AgentType": "External",
        "NumberOfSuppliments": 0,
        "AddressChange_Claim": "2 to 3 years",
        "NumberOfCars": 1,
        "PastNumberOfClaims": 0,
        "AgeOfVehicle": 5,
        "AgeOfPolicyHolder": 22,
        "DriverRating": 2,
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/predict", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["claim_id"] == "TEST-001"
    assert 0 <= data["fraud_probability"] <= 1
    assert data["risk_level"] in ("high", "medium", "low")
    assert data["prediction"] in ("fraud", "suspicious", "legitimate")
