"""The wire format: JSON in the shape of apps/web/src/engine/types.ts.

This is a stand-in until crowspeak-core defines a versioned protocol.
"""

from __future__ import annotations

from crowspeak_engine import (
    AnalyzerError,
    ConversationEvent,
    CorrectionItem,
    Corrections,
    CorrectionsReady,
    EngineError,
    Event,
    ExpressionChange,
    LearnerMessage,
    SelectorError,
    TranscriptDelta,
    TurnCompleted,
    TurnSkipped,
    TurnStarted,
)


def _item(item: CorrectionItem) -> dict:
    data = item.to_dict()
    data["explanationLanguage"] = data.pop("explanation_language")
    return data


def _corrections(c: Corrections) -> dict:
    return {
        "language": c.language,
        "original": c.original,
        "corrected": c.corrected,
        "isCorrect": c.is_correct,
        "items": [_item(i) for i in c.items],
        "praise": c.praise,
        "more": [_item(i) for i in c.more],
    }


def error(session_id: str, conversation_id: str, speaker_id: str, message: str) -> dict:
    return {
        "type": "engine_error",
        "sessionId": session_id,
        "conversationId": conversation_id,
        "speakerId": speaker_id,
        "message": message,
        "recoverable": True,
    }


def encode(event: Event) -> dict | None:
    """The event as the client expects it, or None if the client has no use for it."""
    if not isinstance(event, ConversationEvent):
        return None
    base = {
        "sessionId": event.session_id,
        "conversationId": event.conversation_id,
        "speakerId": event.speaker_id,
    }
    match event:
        case LearnerMessage():
            extra = {
                "type": "learner_message",
                "messageId": event.message.id,
                "text": event.message.content,
            }
        case TurnStarted():
            extra = {"type": "turn_started"}
        case TurnSkipped():
            # `speakerId` is the learner here: the engine skips a message, not an NPC.
            extra = {"type": "turn_skipped", "reason": "no_reply"}
        case TranscriptDelta():
            extra = {
                "type": "transcript_delta",
                "text": event.text,
                "role": event.role,
                "final": event.final,
            }
        case ExpressionChange():
            extra = {"type": "expression_change", "label": event.label}
        case TurnCompleted():
            m = event.message
            extra = {
                "type": "turn_completed",
                "message": {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "interrupted": m.interrupted,
                },
            }
        case CorrectionsReady():
            extra = {
                "type": "corrections_ready",
                "messageId": event.message_id,
                "corrections": _corrections(event.corrections),
            }
        case AnalyzerError():
            extra = {
                "type": "analyzer_error",
                "analyzer": event.analyzer,
                "messageId": event.message_id,
                "message": event.message,
            }
        case EngineError() | SelectorError():
            return error(**_ids(event), message=event.message)
        case _:
            return None
    return {**base, **extra}


def _ids(event: ConversationEvent) -> dict:
    return {
        "session_id": event.session_id,
        "conversation_id": event.conversation_id,
        "speaker_id": event.speaker_id,
    }
