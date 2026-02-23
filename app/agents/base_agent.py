"""
Abstract base agent for the agentic layer.

TODO: Implement when building the agentic layer.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseAgent(ABC):
    """Abstract base class for all agents."""

    @abstractmethod
    async def process_message(self, session_id: str, message: str) -> Dict[str, Any]:
        """
        Process an incoming user message and return a response.

        Args:
            session_id: Chat session identifier.
            message: User's text input.

        Returns:
            Dict with at least {"reply": str, "status": str}.
        """
        ...
