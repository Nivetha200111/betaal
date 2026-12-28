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


# How the same story ends: Leo Tolstoy, translated by Louise and Aylmer Maude (1906), in the public domain, a little shortened.
STORY_TWO = [
    "“The further one goes, the better the land seems,” he thought. He went straight on for a while, and when he looked round, "
    "the people on the hillock looked like black ants.",
    "The sun waits for no man, and it was sinking lower and lower. He began running, threw away his coat, his boots, his flask, "
    "and his cap, and kept only the spade.",
    "He took a long breath and ran up the hillock. There sat the Chief, laughing and holding his sides. Pahom uttered a cry: "
    "his legs gave way beneath him, and he fell forward.",
    "“Ah, what a fine fellow!” exclaimed the Chief. “He has gained much land!” Pahom's servant came running up and tried to "
    "raise him. But Pahom was dead!",
    "His servant picked up the spade and dug a grave long enough for Pahom to lie in, and buried him in it. Six feet from his "
    "head to his heels was all he needed.",
]
_MOMENTS = [
    ("Pahom kept walking, because the land looked better the further he went.", "The land kept looking better.",
     "Why did Pahom keep walking?", {"place": "day", "who": ["👨‍🌾"], "mood": "happy"}),
    ("The sun was going down, so Pahom ran and threw away his coat and boots.", "He ran as the sun went down.",
     "What did Pahom do when the sun was sinking?",
     {"place": "sunset", "who": ["🏃", "🥾"], "sound": "HUFF PUFF!", "mood": "tense"}),
    ("Pahom reached the top of the hill and fell.", "He reached the top and fell.",
     "What happened at the top of the hill?", {"place": "mountain", "who": ["🧔", "😂"], "sound": "THUD!", "mood": "tense"}),
    ("Pahom died at the end of his run.", "Pahom was dead.",
     "What happened to Pahom in the end?", {"place": "burst", "who": ["💀"], "mood": "angry"}),
    ("His servant dug a grave, and six feet of land was all he needed.", "Six feet of land was all he needed.",
     "How much land did he need?", {"place": "night", "who": ["🪦"], "mood": "sad"}),
]  # fmt: skip


def story_two() -> list[Part]:
    return [Part(text, {**scenes.clean(scene), "cap": gist}, ask, gist=gist) for text, gist, ask, scene in _MOMENTS]


# The same page for the demo that runs with no key: what is heard, what counts, what is made up, and what each line means.
TWO_HEARD = [
    "The further he went, the better the land looked.",
    "Then the sun went down, so he ran.",
    "He got to the top and fell over.",
    "And now he's dead.",
]
TWO_KEYS = ["better|further|greedy", "ran|runs?|boots|coat|sun", "fell|falls|top|hill", "dead|dies|died", "buried|grave|six|feet"]
TWO_MADE_UP = [
    ("And then Pahom stopped to feed a llama!", {"place": "day", "who": ["🦙"], "sound": "MUNCH!"}),
    ("And then Pahom called a taxi!", {"place": "sunset", "who": ["🚕"], "sound": "HONK!"}),
    ("And then the Chief gave him a medal!", {"place": "mountain", "who": ["🧔", "🏅"], "mood": "happy"}),
    ("And then Pahom took a very short nap!", {"place": "day", "who": ["👨‍🌾", "💤"], "sound": "ZZZ!"}),
    ("And then he built a hotel on it!", {"place": "city", "who": ["🏨"], "sound": "TA-DA!"}),
]
TWO_EXPLAINED = [
    ("With every step the land looks nicer, so he can't make himself turn back.", "hillock", "a small hill",
     "He has stopped asking how he will get back in time."),
    ("It's late and he's far away, so he drops everything and runs.", "flask", "a small bottle for water",
     "He throws away what he needs to win what he doesn't."),
    ("He makes it to the top. The Chief is laughing. Then his legs stop working and he drops.", "gave way", "stopped holding him up",
     "It's the dream again. The Chief laughs just like the Devil did."),
    ("The Chief says well done, look at all your land. But Pahom is dead.", "exclaimed", "said loudly",
     "It's a cruel joke. He won all that land, and he can't use any of it."),
    ("They bury him. A grave is about six feet long, and that's all the land he got.", "heels", "the backs of his feet",
     "It answers the title: how much land does a man need?"),
]  # fmt: skip
