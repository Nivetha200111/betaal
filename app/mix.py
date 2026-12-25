"""Split a mixed Tamil-English telling into its two languages."""

import re
from dataclasses import dataclass

# A run of Tamil script, or an English word (with an inner apostrophe, as in "day's").
_PIECE = re.compile(r"[\u0B80-\u0BFF]+|[A-Za-z]+(?:['’][A-Za-z]+)*")


@dataclass(frozen=True)
class Piece:
    text: str
    lang: str  # "en" or "ta"
    start: int
    end: int
    # False for a Tamil ending stuck to an English word, as in "Wolf-ஓட".
    counts: bool = True


def pieces(heard: str) -> list[Piece]:
    """Every word in the telling, tagged by language, in order."""
    found: list[Piece] = []
    for match in _PIECE.finditer(heard):
        lang = "en" if match[0][0].isascii() else "ta"
        previous = found[-1] if found else None
        suffix = (
            lang == "ta"
            and previous is not None
            and previous.lang == "en"
            and heard[previous.end : match.start()] in ("", "-")
        )
        found.append(Piece(match[0], lang, match.start(), match.end(), not suffix))
    return found


def english_share(heard: str) -> float | None:
    """How much of the telling was in English, from 0 to 1. None if nothing was said."""
    words = [piece for piece in pieces(heard) if piece.counts]
    if not words:
        return None
    return sum(piece.lang == "en" for piece in words) / len(words)
