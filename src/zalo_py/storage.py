from __future__ import annotations

import time
from typing import Protocol

from zalo_py.models import Session

SESSION_SWEEP_INTERVAL = 60


class SessionStorage(Protocol):
    """Async store for conversation sessions.

    Implement this protocol to keep sessions in Redis, a database, or any other
    backend. Pass an instance to `Bot(session_storage=...)`.

    `get` must return `None` when the session is missing or expired. `save` upserts,
    and a backend may use `Session.expires_at` to set its own TTL. `Bot` calls `save`
    once after a matching handler finishes, so handler changes are persisted.
    """

    async def get(self, session_id: str) -> Session | None:
        """Returns the live session, or None when missing or expired."""
        ...

    async def save(self, session: Session) -> None:
        """Stores the session, replacing any existing value for its id."""
        ...

    async def delete(self, session_id: str) -> None:
        """Removes the session if it exists."""
        ...

    async def close(self) -> None:
        """Releases backend resources. Called by Bot only for the default storage."""
        ...


class MemorySessionStorage:
    """Default storage that keeps sessions in a dict on the running process.

    Expired sessions are dropped when read and during a sweep that runs at most once
    per `SESSION_SWEEP_INTERVAL` seconds.
    """

    def __init__(self) -> None:
        self.sessions: dict[str, Session] = {}
        self._last_sweep = time.time()

    async def get(self, session_id: str) -> Session | None:
        """Returns the session, or None when it is missing or expired."""
        self._sweep()

        session = self.sessions.get(session_id)
        if session is None or session.is_expired:
            self.sessions.pop(session_id, None)
            return None

        return session

    async def save(self, session: Session) -> None:
        """Stores the session in memory."""
        self.sessions[session.id] = session

    async def delete(self, session_id: str) -> None:
        """Removes the session from memory."""
        self.sessions.pop(session_id, None)

    async def close(self) -> None:
        """Drops every session."""
        self.sessions.clear()

    def _sweep(self) -> None:
        """Deletes expired sessions, at most once per `SESSION_SWEEP_INTERVAL`."""
        now = time.time()
        if now - self._last_sweep < SESSION_SWEEP_INTERVAL:
            return

        self._last_sweep = now
        for session_id in [
            sid for sid, session in self.sessions.items() if session.is_expired
        ]:
            del self.sessions[session_id]
