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


# The next page of "Mowgli's Brothers" by Rudyard Kipling (1894), in the public domain, a little shortened.
STORY_TWO = [
    "“Enter, then, and look,” said Father Wolf stiffly, “but there is no food here.”",
    "“For a wolf, no,” said Tabaqui, “but for so mean a person as myself a dry bone is a good feast.” He scuttled to the back "
    "of the cave, where he found the bone of a buck with some meat on it, and sat cracking the end merrily.",
    "“All thanks for this good meal,” he said, licking his lips. “How beautiful are the noble children! How large are their "
    "eyes!”",
    "Now, Tabaqui knew as well as anyone else that there is nothing so unlucky as to compliment children to their faces. "
    "It pleased him to see Mother and Father Wolf look uncomfortable.",
    "Then he said spitefully: “Shere Khan, the Big One, has shifted his hunting grounds. He will hunt among these hills for "
    "the next moon, so he has told me.”",
]
_MOMENTS = [
    ("Father Wolf let Tabaqui in but said there was no food.", "Father Wolf said there was no food.",
     "What did Father Wolf tell Tabaqui?",
     {"place": "cave", "who": ["🐺", "🦊"], "mood": "tense"}),
    ("Tabaqui found a bone at the back of the cave and ate it.", "Tabaqui found a bone.",
     "What did Tabaqui find in the cave?", {"place": "cave", "who": ["🦊", "🦴"], "sound": "CRUNCH!", "mood": "happy"}),
    ("Tabaqui said the wolf cubs were beautiful.", "Tabaqui praised the cubs.",
     "What did Tabaqui say about the cubs?", {"place": "burst", "who": ["🦊", "🐶"], "mood": "happy"}),
    ("Tabaqui praised the cubs on purpose, because it brings bad luck.", "Praising them was bad luck.",
     "Why did Tabaqui praise the cubs?", {"place": "night", "who": ["🦊", "😈"], "sound": "HEH HEH!", "mood": "tense"}),
    ("Tabaqui said Shere Khan was coming to hunt in their hills.", "Shere Khan is coming to hunt here.",
     "Who is coming to hunt in the hills?", {"place": "mountain", "who": ["🐯"], "sound": "GRRR!", "mood": "angry"}),
]  # fmt: skip


def story_two() -> list[Part]:
    return [Part(text, {**scenes.clean(scene), "cap": gist}, ask, gist=gist) for text, gist, ask, scene in _MOMENTS]


# The same page for the demo that runs with no key: what is heard, what counts, what is made up, and what each line means.
TWO_HEARD = [
    "Father Wolf let him in but said there's no food.",
    "The jackal found a bone.",
    "He said the cubs are beautiful.",
    "And he says Shere Khan is coming.",
]
TWO_KEYS = ["food|let him", "bones?", "beautiful|eyes|praised|cute", "unlucky|luck|purpose|uncomfortable", "shere|khan|tiger"]
TWO_MADE_UP = [
    ("And then Father Wolf ordered a pizza!", {"place": "cave", "who": ["🐺", "🍕"], "sound": "DING DONG!"}),
    ("And then Tabaqui found a robot!", {"place": "cave", "who": ["🦊", "🤖"], "sound": "BEEP!"}),
    ("And then Tabaqui sold the cubs a kite!", {"place": "day", "who": ["🦊", "🪁"], "mood": "happy"}),
    ("And then a penguin taught them to dance!", {"place": "burst", "who": ["🐧", "🐺"], "sound": "CHA CHA!"}),
    ("And then a giraffe moved in next door!", {"place": "mountain", "who": ["🦒"], "sound": "HELLO!"}),
]
TWO_EXPLAINED = [
    ("Fine, come in and look. But he's not happy about it, and there's nothing to eat.", "stiffly", "in a cold way",
     "He can't stand Tabaqui, but he is still being polite to a guest."),
    ("He says he's a nobody, so an old bone is dinner for him. Then he finds one.", "scuttled", "ran with quick little steps",
     "He acts humble, but he goes straight for the food."),
    ("Thanks for the food! And wow, what gorgeous kids you have.", "noble", "grand, like royalty",
     "It sounds sweet. With Tabaqui, that is a reason to be careful."),
    ("Everyone there thinks praising children brings bad luck. He knows it, and he did it to annoy them.", "compliment",
     "say something nice about", "It shows that kind words can be meant to hurt."),
    ("A big, scary hunter is moving into their hills, and Tabaqui loves telling them.", "spitefully", "wanting to hurt",
     "He saved the worst news for last, to enjoy their faces."),
]  # fmt: skip
