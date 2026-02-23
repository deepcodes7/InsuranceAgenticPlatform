"""
Claim orchestration: validate collected fields and run fraud prediction.
Ensures LLM output matches ClaimInput types and categorical values so fraud prediction API works.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.core.logging import get_logger
from app.models.claim import ClaimInput
from app.services.fraud_service import fraud_service

logger = get_logger(__name__)

# Defaults for demo when LLM or user does not provide a value
CLAIM_DEFAULTS = {
    "DriverRating": 2,
    "PastNumberOfClaims": 0,
    "NumberOfCars": 1,
    "AgentType": "External",
    "NumberOfSuppliments": 0,
    "AddressChange_Claim": "No change",
}

# Canonical example: same types and categorical values as training / predict API
CLAIM_EXAMPLE = {
    "claim_id": "CLM-2025-00123",
    "Age": 25,
    "Year": 2020,
    "Deductible": 400.0,
    "WeekOfMonthClaimed": 4,
    "Fault": "Third Party",
    "Make": "Honda",
    "Sex": "Male",
    "MaritalStatus": "Single",
    "PolicyType": "Sedan - Liability",
    "BasePolicy": "Liability",
    "VehicleCategory": "Sedan",
    "VehiclePrice": 15000.0,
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

# Normalize LLM string values to match training categories (one-hot encoding)
MONTH_ABBREV = {
    "january": "Jan", "february": "Feb", "march": "Mar", "april": "Apr",
    "may": "May", "june": "Jun", "july": "Jul", "august": "Aug",
    "september": "Sep", "october": "Oct", "november": "Nov", "december": "Dec",
    "jan": "Jan", "feb": "Feb", "mar": "Mar", "apr": "Apr", "jun": "Jun",
    "jul": "Jul", "aug": "Aug", "sep": "Sep", "oct": "Oct", "nov": "Nov", "dec": "Dec",
}
YES_NO = {"yes": "Yes", "no": "No", "y": "Yes", "n": "No"}
URBAN_RURAL = {"urban": "Urban", "rural": "Rural", "city": "Urban", "suburban": "Urban"}
EXTERNAL_INTERNAL = {"external": "External", "internal": "Internal"}


class ClaimService:
    """Orchestrates claim intake and fraud prediction."""

    def __init__(self) -> None:
        self._claims_backlog: List[Dict[str, Any]] = []

    def get_claims_backlog(self) -> List[Dict[str, Any]]:
        """Return all completed claims, most recent first."""
        return list(reversed(self._claims_backlog))

    def _ensure_claim_id(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        if not fields.get("claim_id"):
            new_id = f"CLM-2025-{uuid.uuid4().hex[:8].upper()}"
            fields = {**fields, "claim_id": new_id}
            logger.debug("[claim_flow] step=ensure_claim_id generated claim_id=%s", new_id)
        else:
            logger.debug("[claim_flow] step=ensure_claim_id existing claim_id=%s", fields["claim_id"])
        return fields

    def _apply_defaults(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        out = {**fields}
        applied = []
        for key, default in CLAIM_DEFAULTS.items():
            if out.get(key) is None:
                out[key] = default
                applied.append(f"{key}={default}")
        if out.get("AgeOfPolicyHolder") is None and out.get("Age") is not None:
            out["AgeOfPolicyHolder"] = out["Age"]
            applied.append("AgeOfPolicyHolder=Age")
        if out.get("Age") is None and out.get("AgeOfPolicyHolder") is not None:
            out["Age"] = out["AgeOfPolicyHolder"]
            applied.append("Age=AgeOfPolicyHolder")
        if applied:
            logger.debug("[claim_flow] step=apply_defaults applied=%s", applied)
        return out

    def _coerce_types(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        """Coerce to ClaimInput types: int/float as required so predict API works."""
        out = {}
        int_keys = {
            "Age", "Year", "WeekOfMonthClaimed", "WeekOfMonth",
            "NumberOfSuppliments", "NumberOfCars", "PastNumberOfClaims",
            "AgeOfVehicle", "AgeOfPolicyHolder", "DriverRating",
        }
        float_keys = {"Deductible", "VehiclePrice"}
        for k, v in fields.items():
            if v is None:
                out[k] = v
                continue
            if k in int_keys:
                if isinstance(v, (str, float)):
                    try:
                        out[k] = int(float(v))
                    except (ValueError, TypeError):
                        out[k] = v
                else:
                    out[k] = int(v) if isinstance(v, int) else v
            elif k in float_keys:
                if isinstance(v, (str, int, float)):
                    try:
                        out[k] = float(v)
                    except (ValueError, TypeError):
                        out[k] = v
                else:
                    out[k] = v
            else:
                out[k] = v
        logger.debug("[claim_flow] step=coerce_types done (int/float normalized)")
        return out

    def _normalize_categoricals(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize string values to match training categories (same as example claim)."""
        out = {**fields}
        if out.get("AccidentArea") and isinstance(out["AccidentArea"], str):
            out["AccidentArea"] = URBAN_RURAL.get(out["AccidentArea"].strip().lower(), out["AccidentArea"].strip().title())
        if out.get("PoliceReportFiled") and isinstance(out["PoliceReportFiled"], str):
            out["PoliceReportFiled"] = YES_NO.get(out["PoliceReportFiled"].strip().lower(), out["PoliceReportFiled"].strip().title())
        if out.get("WitnessPresent") and isinstance(out["WitnessPresent"], str):
            out["WitnessPresent"] = YES_NO.get(out["WitnessPresent"].strip().lower(), out["WitnessPresent"].strip().title())
        if out.get("AgentType") and isinstance(out["AgentType"], str):
            out["AgentType"] = EXTERNAL_INTERNAL.get(out["AgentType"].strip().lower(), out["AgentType"].strip().title())
        for key in ("Month", "MonthClaimed"):
            if out.get(key) and isinstance(out[key], str):
                out[key] = MONTH_ABBREV.get(out[key].strip().lower(), out[key].strip().title()[:3])
        for key in ("DayOfWeek", "DayOfWeekClaimed"):
            if out.get(key) and isinstance(out[key], str):
                out[key] = out[key].strip().title()
        for key in ("Fault", "Make", "Sex", "MaritalStatus", "BasePolicy", "VehicleCategory", "PolicyType", "AddressChange_Claim"):
            if out.get(key) and isinstance(out[key], str):
                out[key] = out[key].strip().title() if key != "PolicyType" else out[key].strip()
        logger.debug("[claim_flow] step=normalize_categoricals done (AccidentArea, Yes/No, Month, etc.)")
        return out

    def _fill_missing_from_example(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        """Fill any remaining None with example values so ClaimInput validates."""
        out = {**fields}
        filled = [k for k in CLAIM_EXAMPLE if k != "claim_id" and out.get(k) is None]
        for key in filled:
            out[key] = CLAIM_EXAMPLE[key]
        if filled:
            logger.debug("[claim_flow] step=fill_missing_from_example filled=%s", filled)
        return out

    def process_claim(self, claim_fields: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply defaults, validate against ClaimInput, run fraud prediction.

        Args:
            claim_fields: Dict of claim fields (from LLM or form).

        Returns:
            Fraud prediction result plus claim_id.
        """
        logger.info("[claim_flow] START process_claim input_keys=%d", len(claim_fields))

        fields = self._ensure_claim_id(claim_fields)
        fields = self._apply_defaults(fields)
        fields = self._coerce_types(fields)
        fields = self._normalize_categoricals(fields)
        fields = self._fill_missing_from_example(fields)

        try:
            claim = ClaimInput.model_validate(fields)
            logger.info("[claim_flow] step=validate SUCCESS claim_id=%s", claim.claim_id)
        except Exception as e:
            logger.warning("[claim_flow] step=validate FAILED: %s", e)
            raise ValueError(f"Invalid claim data: {e}") from e

        claim_dict = claim.model_dump(exclude={"claim_id"})
        logger.info(
            "[claim_flow] CALLING fraud_service.predict claim_id=%s",
            claim.claim_id,
        )
        result = fraud_service.predict(claim_dict, claim_id=claim.claim_id)
        result["claim_id"] = claim.claim_id
        logger.info(
            "[claim_flow] END process_claim claim_id=%s prediction=%s risk_level=%s fraud_probability=%.4f",
            claim.claim_id,
            result["prediction"],
            result["risk_level"],
            result["fraud_probability"],
        )

        self._claims_backlog.append({
            "claim_id": claim.claim_id,
            "filed_at": datetime.now(timezone.utc).isoformat(),
            "result": result["prediction"],
            "risk_level": result["risk_level"],
            "fraud_probability": result["fraud_probability"],
            "recommendation": result.get("recommendation", ""),
            "details": fields,
        })

        return result


claim_service = ClaimService()
