"""Scene descriptions for the panel kit in static/kit.js. A model's answer is checked here before it is drawn."""

import re

PLACES = ("burst", "day", "night", "sunset", "forest", "cave", "city", "room", "sea", "mountain", "rain", "space", "paper")
MOODS = ("calm", "happy", "tense", "sad", "angry")
FACES = {"👤": "🧑", "👥": "🧑"}  # A grey outline says nothing about who it is.

ASK = f"""A scene is one comic panel, described as JSON:
{{"place": one of {", ".join(PLACES)}, "who": [1 or 2 single emoji showing who or what this is about, never empty],
"sound": "one comic sound-effect word, or empty", "say": "a speech bubble of at most 5 words, or empty",
"mood": one of {", ".join(MOODS)}}}.
Use "paper" for facts, money and numbers, and "burst" for ideas and feelings. Vary the places."""

SCHEMA = {
    "type": "object",
    "properties": {
        "place": {"type": "string", "enum": list(PLACES)},
        "who": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 2},
        "sound": {"type": "string"},
        "say": {"type": "string"},
        "mood": {"type": "string", "enum": list(MOODS)},
    },
    "required": ["place", "who", "sound", "say", "mood"],
    "additionalProperties": False,
}


def _words(value, most: int) -> str:
    return re.sub(r"\s+", " ", value).strip()[:most] if isinstance(value, str) else ""


def _emoji(value) -> bool:
    return isinstance(value, str) and 0 < len(value) <= 12 and not re.search(r"[\w\s<>&]", value) and ord(value[0]) > 0x2000


def clean(value) -> dict:
    """A scene that is safe to draw, whatever the model sent."""
    value = value if isinstance(value, dict) else {}
    listed = value.get("who")
    who = [FACES.get(item, item) for item in listed if _emoji(item)][:2] if isinstance(listed, list) else []
    sound = _words(value.get("sound"), 12).upper()
    return {
        "place": value.get("place") if value.get("place") in PLACES else "burst",
        "who": who or ([] if sound else ["💬"]),
        "sound": sound,
        "say": _words(value.get("say"), 36),
        "mood": value.get("mood") if value.get("mood") in MOODS else "calm",
    }
