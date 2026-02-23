"""
Conversational claim intake agent: LLM collects fields, then we run fraud prediction.
"""

from typing import Any, Dict

from app.agents.base_agent import BaseAgent
from app.core.logging import get_logger
from app.models.chat import Message
from app.prompts.system_prompts import CLAIM_INTAKE_SYSTEM_PROMPT
from app.services.claim_service import claim_service
from app.services.chat_service import chat_service
from app.services.llm_service import llm_service

logger = get_logger(__name__)


class ClaimIntakeAgent(BaseAgent):
    """
    Manages the conversational flow: collect claim info via LLM,
    then validate and run fraud prediction when complete.
    """

    async def process_message(self, session_id: str, message: str) -> Dict[str, Any]:
        """
        1. Get or create session, append user message.
        2. Call LLM with full conversation; LLM asks for missing info or returns CLAIM_JSON.
        3. If CLAIM_JSON returned, validate and run prediction.
        4. Return reply, status, and optional prediction.
        """
        session = chat_service.get_session(session_id)
        is_first = session is None
        if is_first:
            session = chat_service.create_session(session_id)
            logger.info("[claim_agent] new conversation session_id=%s message_len=%d", session_id, len(message))
        else:
            logger.debug("[claim_agent] message received session_id=%s message_len=%d message_count=%d", session_id, len(message), len(session.messages))

        session.messages.append(Message(role="user", content=message))
        openai_messages = [{"role": m.role, "content": m.content} for m in session.messages]
        logger.debug("[claim_agent] calling LLM message_count=%d", len(openai_messages))

        result = await llm_service.chat_turn(
            system_prompt=CLAIM_INTAKE_SYSTEM_PROMPT,
            messages=openai_messages,
        )
        reply = result["reply"]
        collected = result.get("collected_fields")
        logger.debug(
            "[claim_agent] LLM returned reply_len=%d claim_extracted=%s",
            len(reply),
            collected is not None,
        )

        session.messages.append(Message(role="assistant", content=reply))
        if collected:
            session.collected_fields = {**session.collected_fields, **collected}
            logger.debug("[claim_agent] merged collected_fields keys=%d", len(collected))

        status = "collecting"
        prediction = None

        if collected:
            logger.info("[claim_agent] claim complete, calling claim_service.process_claim")
            try:
                prediction = claim_service.process_claim(collected)
                status = "complete"
                session.status = "complete"
                claim_id = prediction.get("claim_id", "N/A")
                logger.info(
                    "[claim_agent] prediction done session_id=%s claim_id=%s prediction=%s",
                    session_id,
                    claim_id,
                    prediction.get("prediction"),
                )
                reply = (
                    "Thank you for sharing the details of your claim. "
                    "We understand this may be a difficult time, and we want "
                    "you to know that we're here to help.\n\n"
                    "Your claim has been filed successfully. "
                    "Your claim reference number is **" + claim_id + "**. "
                    "Please keep this for your records.\n\n"
                    "Our team will review your claim and reach out to you "
                    "shortly with next steps. If you have any questions in "
                    "the meantime, don't hesitate to contact us."
                )
            except ValueError as e:
                logger.warning("Claim validation failed after LLM: %s", e)
                reply = reply + "\n\nI couldn't validate the claim data. Please provide any missing details."
            except Exception as e:
                logger.exception("Prediction failed: %s", e)
                reply = reply + "\n\nThe fraud check failed. Please try again later."

        return {
            "reply": reply,
            "status": status,
            "prediction": prediction,
            "session_id": session_id,
        }
