"""
Chat endpoints for conversational claim intake.
"""

import uuid

from fastapi import APIRouter, HTTPException

from app.agents.claim_intake_agent import ClaimIntakeAgent
from app.core.logging import get_logger
from app.models.chat import ChatRequest, ChatResponse

logger = get_logger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])
claim_agent = ClaimIntakeAgent()


def _session_id(request: ChatRequest) -> str:
    if request.session_id and request.session_id.strip():
        return request.session_id.strip()
    return str(uuid.uuid4())


@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest):
    """
    Send a message in the claim intake conversation.

    The agent will extract claim details from natural language, ask for
    missing information (e.g. day of week, accident area, police report,
    witness), and run fraud prediction when the claim is complete.
    """
    session_id = _session_id(request)
    if not (request.message and request.message.strip()):
        raise HTTPException(status_code=400, detail="Message is required")

    logger.debug(
        "[chat] POST /message session_id=%s message_len=%d",
        session_id,
        len(request.message.strip()),
    )
    result = await claim_agent.process_message(session_id, request.message.strip())
    logger.debug(
        "[chat] response status=%s reply_len=%d has_prediction=%s",
        result["status"],
        len(result["reply"]),
        result.get("prediction") is not None,
    )
    return ChatResponse(
        session_id=result["session_id"],
        reply=result["reply"],
        status=result["status"],
        prediction=result.get("prediction"),
    )


@router.get("/state/{session_id}")
async def get_chat_state(session_id: str):
    """Get current state of a chat session (collected fields, missing fields, etc.)."""
    from app.services.chat_service import chat_service

    session = chat_service.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "session_id": session.session_id,
        "status": session.status,
        "collected_fields": session.collected_fields,
        "missing_fields": session.missing_fields,
        "message_count": len(session.messages),
    }


@router.post("/reset/{session_id}")
async def reset_chat(session_id: str):
    """Reset a chat session and start over."""
    from app.services.chat_service import chat_service

    chat_service.reset_session(session_id)
    return {"session_id": session_id, "status": "reset"}
