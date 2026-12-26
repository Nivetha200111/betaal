"""A second sample, so the diagrams and the argument can be tried in one tap. Our own words, drawn ahead of time."""

from . import scenes
from .game import Part

TECH_TITLE = "How a web page loads"
TECH = [
    "When you type a web address, the browser first looks in its own cache, a small store of places it has already been.",
    "If you visited the site recently, its address is still saved there, so the browser skips the search and goes straight "
    "to the site.",
    "If not, it asks a DNS resolver, which works like a phone book for the internet and is usually run by your internet "
    "provider.",
    "The resolver asks one server after another until it finds the site's IP address, a number that says where the site lives.",
    "Now the browser can connect to that address and ask for the page, and all of this usually takes less than a second.",
]
# What each box says, a looser way to say it, a question for it, and how it is drawn.
_BOXES = [
    ("The browser looks in its own cache first.", "It checks its cache first.", "Where does the browser look first?",
     {"label": "Check the cache", "icon": "🔍"}),
    ("If you visited the site recently, the browser goes straight to it.", "If it's saved, it goes straight there.",
     "What if you were on that site recently?",
     {"label": "Been there recently?", "icon": "💾", "exit": "Go straight to the site", "when": "yes"}),
    ("If the address isn't saved, the browser asks a DNS resolver.", "Otherwise it asks the DNS.",
     "Who does the browser ask next?", {"label": "Ask the DNS resolver", "icon": "📖"}),
    ("The resolver asks server after server until it finds the site's IP address.", "The resolver finds the IP address.",
     "What does the resolver do?", {"label": "Find the IP address", "icon": "📍"}),
    ("The browser connects to that address and asks for the page.", "The browser gets the page.",
     "What happens once it has the address?", {"label": "Connect, get the page", "icon": "🌐"}),
]  # fmt: skip


def tech_diagram() -> tuple[dict, list[Part]]:
    kinds = ["choice" if "exit" in node else "step" for *_, node in _BOXES]
    parts = []
    for text, gist, ask, node in _BOXES:
        paper = scenes.clean({"place": "paper", "who": [node["icon"]]})
        parts.append(Part(text, {**paper, "cap": gist, "node": dict(node)}, ask, gist=gist))
    return {"type": "steps", "title": TECH_TITLE, "kinds": kinds}, parts
