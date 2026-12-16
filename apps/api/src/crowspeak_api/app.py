"""One WebSocket connection is one engine session with one learner.

Client messages: {"type": "send_text", "npcIds": [...], "groupId": str | null, "text": str}.
Server messages: see protocol.py.

History lives in memory and is lost when the connection closes. There is no auth, so this is
for local development only.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping

from crowspeak_engine import (
    Conversation,
    Engine,
    Feed,
    Providers,
    Session,
    SpeakerSelector,
)
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from .cast import CAST, demo_learner
from .protocol import encode, error

log = logging.getLogger("crowspeak_api")

MAX_TEXT = 1000


class Connection:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.learner = session.join(demo_learner())
        for character in CAST:
            session.add_npc(character.npc)
        self._groups: dict[str, Conversation] = {}

    def started(self) -> dict:
        return {
            "type": "session_started",
            "sessionId": self.session.session_id,
            "learnerId": self.learner.id,
            "npcs": [{"id": c.npc.id, "name": c.npc.name, "role": c.role} for c in CAST],
        }

    def conversation(self, npc_ids: list[str], group_id: str | None) -> Conversation:
        if group_id is None:
            if len(npc_ids) != 1:
                raise ValueError("without a groupId, name exactly one NPC")
            return self.session.converse(self.learner.id, npc_ids[0])
        conv = self._groups.get(group_id)
        if conv is None:
            conv = self._groups[group_id] = self.session.create_conversation(npc_ids)
            conv.add_participant(self.learner.id)
        return conv

    async def handle(self, data: object) -> dict | None:
        """Act on one client message. Returns an error event to send back, if any."""
        npc_ids: list[str] = []
        try:
            if not isinstance(data, dict) or data.get("type") != "send_text":
                raise ValueError("unknown message")
            npc_ids, group_id, text = data.get("npcIds"), data.get("groupId"), data.get("text")
            if not (isinstance(npc_ids, list) and all(isinstance(i, str) for i in npc_ids)):
                raise ValueError("npcIds must be a list of strings")
            if not (group_id is None or isinstance(group_id, str)):
                raise ValueError("groupId must be a string or null")
            if not (isinstance(text, str) and 0 < len(text.strip()) <= MAX_TEXT):
                raise ValueError(f"text must be 1 to {MAX_TEXT} characters")
            conv = self.conversation(npc_ids, group_id)
            await conv.send_text(self.learner.id, text.strip())
        except (ValueError, KeyError, RuntimeError) as e:
            log.warning("rejected message: %s", e)
            speaker = npc_ids[0] if npc_ids and isinstance(npc_ids, list) else self.learner.id
            return error(self.session.session_id, "", str(speaker), str(e))
        return None


async def _forward(feed: Feed, socket: WebSocket, lock: asyncio.Lock) -> None:
    async for event in feed:
        wire = encode(event)
        if wire is None:
            continue
        if wire["type"] in ("engine_error", "analyzer_error"):
            log.warning("%s: %s", wire["type"], wire["message"])
        async with lock:
            await socket.send_json(wire)


def create_app(
    providers: Providers,
    origins: set[str],
    speaker_selector: SpeakerSelector | None = None,
) -> FastAPI:
    app = FastAPI(title="crowspeak-api")
    engine = Engine(providers=providers)

    @app.get("/health")
    def health() -> Mapping[str, str]:
        return {"status": "ok"}

    @app.websocket("/ws")
    async def ws(socket: WebSocket) -> None:
        # Browsers do not apply CORS to WebSockets, so check the origin here: any web page
        # the user visits could otherwise spend their API key through localhost.
        origin = socket.headers.get("origin")
        if origin is not None and origin not in origins:
            await socket.close(code=1008)
            return
        await socket.accept()
        session = engine.start_session(speaker_selector=speaker_selector)
        connection = Connection(session)
        feed = session.subscribe(connection.learner.id)
        lock = asyncio.Lock()
        await socket.send_json(connection.started())
        forwarding = asyncio.create_task(_forward(feed, socket, lock))
        try:
            while True:
                try:
                    data = await socket.receive_json()
                except ValueError:
                    data = None
                reply = await connection.handle(data)
                if reply is not None:
                    async with lock:
                        await socket.send_json(reply)
        except WebSocketDisconnect:
            pass
        finally:
            forwarding.cancel()
            await session.close()

    return app
