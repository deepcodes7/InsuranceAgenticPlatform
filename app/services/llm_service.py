"""
LLM client service for claim field extraction and conversational reply.
Uses OpenAI GPT-4o.
"""

import json
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMService:
    """Wraps OpenAI for claim intake: conversation and structured claim extraction."""

    def __init__(self) -> None:
        self._client = None

    @property
    def client(self):
        if self._client is None and settings.OPENAI_API_KEY:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception as e:
                logger.warning("OpenAI client init failed: %s", e)
        return self._client

    def _parse_claim_json_from_response(self, content: str) -> Optional[Dict[str, Any]]:
        """Extract CLAIM_JSON: {...} from assistant response."""
        if "CLAIM_JSON:" not in content:
            return None
        after = content.split("CLAIM_JSON:", 1)[1].strip()
        start = after.find("{")
        if start == -1:
            return None
        depth = 0
        end = -1
        for i in range(start, len(after)):
            if after[i] == "{":
                depth += 1
            elif after[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i
                    break
        if end == -1:
            return None
        try:
            return json.loads(after[start : end + 1])
        except json.JSONDecodeError:
            return None

    async def chat_turn(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """
        Send conversation to GPT-4o and get reply plus optional extracted claim.

        Args:
            system_prompt: System instruction for the assistant.
            messages: List of {"role": "user"|"assistant", "content": "..."}.

        Returns:
            {
                "reply": str,  # natural language reply (without CLAIM_JSON line)
                "collected_fields": dict | None,  # if CLAIM_JSON was present and valid
            }
        """
        if not self.client:
            logger.warning("[llm] chat_turn skipped: no OpenAI client (OPENAI_API_KEY not set)")
            return {
                "reply": "Chat is not available. Please set OPENAI_API_KEY in your environment.",
                "collected_fields": None,
            }

        openai_messages: List[Dict[str, str]] = [
            {"role": "system", "content": system_prompt},
            *[{"role": m["role"], "content": m["content"]} for m in messages],
        ]
        logger.debug(
            "[llm] chat_turn START model=%s message_count=%d",
            settings.OPENAI_MODEL,
            len(messages),
        )

        try:
            response = await self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=openai_messages,
                temperature=0.4,
                max_tokens=1024,
            )
            content = (response.choices[0].message.content or "").strip()
            logger.debug(
                "[llm] chat_turn response received content_len=%d has_CLAIM_JSON=%s",
                len(content),
                "CLAIM_JSON:" in content,
            )
        except Exception as e:
            logger.exception("[llm] OpenAI API error: %s", e)
            return {
                "reply": "Sorry, I couldn't process that. Please try again.",
                "collected_fields": None,
            }

        collected = self._parse_claim_json_from_response(content)
        if collected:
            logger.debug(
                "[llm] claim JSON parsed successfully extracted_keys=%d",
                len(collected),
            )
        else:
            logger.debug("[llm] no CLAIM_JSON in response or parse failed")
        reply = content
        if "CLAIM_JSON:" in content:
            reply = content.split("CLAIM_JSON:")[0].strip()
            if not reply:
                reply = "I've collected the claim details and will run the fraud check."

        return {"reply": reply or content, "collected_fields": collected}


llm_service = LLMService()
