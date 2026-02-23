"""
In-memory session store for chat conversations.

TODO: Implement when building the agentic layer.
      Manages per-session conversation history and state.
"""

from typing import Dict, Optional

from app.core.logging import get_logger
from app.models.chat import ChatState

logger = get_logger(__name__)


class ChatService:
    """In-memory chat session management."""

    def __init__(self) -> None:
        self._sessions: Dict[str, ChatState] = {}

    def get_session(self, session_id: str) -> Optional[ChatState]:
        """Retrieve an existing session."""
        return self._sessions.get(session_id)

    def create_session(self, session_id: str) -> ChatState:
        """Create a new chat session."""
        state = ChatState(session_id=session_id)
        self._sessions[session_id] = state
        logger.debug("Created chat session: %s", session_id)
        return state

    def reset_session(self, session_id: str) -> None:
        """Delete a session."""
        self._sessions.pop(session_id, None)
        logger.info("Reset chat session: %s", session_id)


chat_service = ChatService()
