
import asyncio
import time

from dataclasses import dataclass, field


@dataclass
class AgentSession:

    history: list = field(default_factory=list)

    pending_preview: dict | None = None

    high_total_pending: bool = False

    last_order_id: str | None = None

    updated_at: float = field(
        default_factory=time.time
    )

    lock: asyncio.Lock = field(
        default_factory=asyncio.Lock
    )


SESSIONS: dict[str, AgentSession] = {}

SESSION_TTL = 3600

MAX_SESSIONS = 1000


def get_session(user_id: str):

    now = time.time()

    expired = [
        key
        for key, session in SESSIONS.items()
        if now - session.updated_at > SESSION_TTL
        and not session.lock.locked()
    ]

    for key in expired:
        SESSIONS.pop(key, None)

    if user_id not in SESSIONS:

        if len(SESSIONS) >= MAX_SESSIONS:
            raise RuntimeError(
                "Agent session capacity reached"
            )

        SESSIONS[user_id] = AgentSession()

    session = SESSIONS[user_id]

    session.updated_at = now

    return session
