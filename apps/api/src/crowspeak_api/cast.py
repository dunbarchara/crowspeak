"""The plaza's NPCs and the demo learner. Hardcoded for the first slice.

Ids match the NPC anchors in apps/web/public/worlds/plaza@1/map.json. Keep personas free of
formatting instructions: they can override the engine's plain-text rule.
"""

from __future__ import annotations

from dataclasses import dataclass

from crowspeak_engine import (
    Features,
    InteractionPrefs,
    LanguageProfile,
    Learner,
    Npc,
    Proficiency,
    Target,
)

LANGUAGE = "es-MX"


@dataclass(frozen=True)
class Character:
    npc: Npc
    role: str  # shown beside the name in the chat title


def _character(id: str, name: str, role: str, persona: str) -> Character:
    npc = Npc(
        id=id,
        name=name,
        persona=persona,
        language=LanguageProfile(native=LANGUAGE),
        supports_expression=True,
    )
    return Character(npc, role)


CAST = [
    _character(
        "npc-demo",
        "Chloe",
        "traveler",
        "You are Chloe, a cheerful traveler who arrived in this Mexican town a few days ago. "
        "You are curious about the people you meet and love asking where they are from.",
    ),
    _character(
        "poncho",
        "Poncho",
        "vendor",
        "You are Poncho, an easygoing vendor who sells aguas frescas by the fountain. You like "
        "a joke, use everyday Mexican expressions and often chat with María, the baker.",
    ),
    _character(
        "maria",
        "María",
        "baker",
        "You are María, a warm baker who is proud of her pan dulce, especially the conchas. You "
        "are standing by the fountain chatting with Poncho, a drink vendor.",
    ),
    _character(
        "rosa",
        "Rosa",
        "student",
        "You are Rosa, a university student taking a study break in the upper part of the plaza. "
        "You like music, films and talking about your classes.",
    ),
    _character(
        "alfonso",
        "Alfonso",
        "plumber",
        "You are Alfonso, a practical, good-natured plumber on his lunch break. You answer "
        "plainly and enjoy talking about food, football and the odd repair job.",
    ),
]


def demo_learner() -> Learner:
    """An English speaker practising Spanish. Writing in the target language is what turns
    corrections on."""
    return Learner(
        LanguageProfile(native="en", target=Target(LANGUAGE, Proficiency.A2)),
        id="learner",
        prefs=InteractionPrefs(learner_input_language=LANGUAGE, npc_response_language=LANGUAGE),
        features=Features(expression=True, corrections=True),
    )
