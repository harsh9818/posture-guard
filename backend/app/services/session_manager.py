"""
SessionManager
==============
Maintains one PostureService per WebSocket client (keyed by session_id).
Provides thread-safe creation / retrieval / removal.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Dict

from app.services.posture_service import PostureService

logger = logging.getLogger(__name__)


class SessionManager:
    def __init__(self) -> None:
        self._sessions: Dict[str, PostureService] = {}
        self._lock = asyncio.Lock()

    async def get_or_create(self, session_id: str) -> PostureService:
        async with self._lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = PostureService()
                logger.info("Session created: %s  (total active: %d)",
                            session_id, len(self._sessions))
            return self._sessions[session_id]

    async def remove(self, session_id: str) -> None:
        async with self._lock:
            svc = self._sessions.pop(session_id, None)
            if svc:
                svc.reset_state()
                logger.info("Session removed: %s  (remaining: %d)",
                            session_id, len(self._sessions))

    @property
    def active_count(self) -> int:
        return len(self._sessions)


# Global singleton
session_manager = SessionManager()
