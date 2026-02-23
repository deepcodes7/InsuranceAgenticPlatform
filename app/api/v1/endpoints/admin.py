"""
Admin endpoints for the claims backlog.
"""

from fastapi import APIRouter

from app.services.claim_service import claim_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/claims")
async def list_claims():
    """Return all completed claims for the admin case backlog."""
    return {"claims": claim_service.get_claims_backlog()}
