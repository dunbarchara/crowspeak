"""Offline: a fake model stands in for the provider."""

import json

import pytest
from crowspeak_engine import Providers
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from crowspeak_api.app import create_app
from crowspeak_api.config import build_providers, job_configs

ORIGIN = "http://localhost:5173"


class FakeLLM:
    async def stream(self, messages):
        for part in ["[happy] ¡Hola! ", "¿Qué tal?"]:
            yield part

    async def complete_json(self, messages, schema):
        return json.dumps({"corrected": "Estoy bien.", "items": [], "praise": "¡Muy bien!"})


def client() -> TestClient:
    return TestClient(create_app(Providers(default=FakeLLM()), {ORIGIN}))


def turn(socket) -> list[dict]:
    """Events of one turn, through the corrections that end it."""
    events = []
    while not events or events[-1]["type"] not in ("corrections_ready", "analyzer_error"):
        events.append(socket.receive_json())
    return events


@pytest.mark.parametrize(
    ("npc_ids", "group_id", "speaker"),
    [(["rosa"], None, "rosa"), (["poncho", "maria"], "fountain-chat", "maria")],
)
def test_a_turn(npc_ids, group_id, speaker):
    with client().websocket_connect("/ws", headers={"origin": ORIGIN}) as socket:
        started = socket.receive_json()
        assert started["type"] == "session_started"
        assert {"id": "rosa", "name": "Rosa", "role": "student"} in started["npcs"]
        for _ in range(2):  # the second send reuses the conversation
            socket.send_json(
                {"type": "send_text", "npcIds": npc_ids, "groupId": group_id, "text": "María, hola"}
            )
            events = turn(socket)
            assert events[0]["type"] == "learner_message"
            done = next(e for e in events if e["type"] == "turn_completed")
            assert done["speakerId"] == speaker
            assert done["message"]["content"] == "¡Hola! ¿Qué tal?"
            assert events[-1]["type"] == "corrections_ready", events[-1]
            assert events[-1]["messageId"] == events[0]["messageId"]


def test_bad_messages_get_an_error():
    with client().websocket_connect("/ws") as socket:
        socket.receive_json()
        for bad in ["nope", {"type": "send_text", "npcIds": ["nobody"], "text": "hola"}]:
            socket.send_json(bad)
            assert socket.receive_json()["type"] == "engine_error"


def test_foreign_origin_is_refused():
    with pytest.raises(WebSocketDisconnect):
        with client().websocket_connect("/ws", headers={"origin": "https://evil.example"}):
            pass


def test_model_defaults():
    env = {"AZURE_OPENAI_ENDPOINT": "https://x.example/", "AZURE_OPENAI_API_KEY": "k"}
    jobs = job_configs(env)
    assert (jobs["npc"].model, jobs["npc"].reasoning_effort) == ("gpt-6-luna", "none")
    assert (jobs["corrections"].model, jobs["corrections"].reasoning_effort) == (
        "gpt-6-luna",
        "medium",
    )
    assert jobs["npc"].api_version is None
    build_providers(env)
    with pytest.raises(ValueError, match="AZURE_OPENAI_API_KEY"):
        job_configs({})
