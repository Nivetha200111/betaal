"""What Betaal understands, and what he says back."""

import asyncio
import json
import random
import re
from difflib import SequenceMatcher

from . import charts, scenes
from .asking import _DATA, _example, _items, _shape, _text
from .game import SURE, Game, Part, Quarrel
from .passage import fit, scraps, sentences, without
from .reader import Reader
from .samples import (
    STORY_TWO,
    TECH,
    TWO_EXPLAINED,
    TWO_HEARD,
    TWO_KEYS,
    TWO_MADE_UP,
    story_two,
    tech_diagram,
)
from .sarvam import ENGLISH, MOST_BORROWED, Sarvam, SarvamError

MOST_PARTS = 5
MOST_IDEAS = 4  # One panel fewer than a story, because the argument gets the last one.
FEWEST_PARTS = 3
MOST_SENTENCES = 8


PARTS = f"""Someone reading for pleasure is about to tell a friend about the bit they just read, and the friend draws it as a
comic.
Pick the moments worth telling, in the passage's order and true to it: what happens, who turns up, what is surprising.
Cover its beginning, middle and end.
"title" is the name of the piece, at most 5 words. For each part give:
"text": one thing that happened or is true, as a full plain English sentence of 5 to 10 words. Name who or what it is about.
Keep only the main point, with no dates, amounts or describing words such as "tiny" or "secretly" unless they are the point.
"gist": the same point the way a child would say it, as a sentence of 4 to 8 words. One single fact, with no numbers,
dates or describing words. Name who and what, so it could not be mistaken for any other moment in the passage:
"The railway changed the train times", never "The schedule changed" or "It changed". It is printed on the panel.
"ask": a short question whose answer is that sentence, without giving the answer away.
"there": who you would see if you walked in at that moment, then who you would not see, because they are only avoided, missing,
remembered, waited for or talked about: "the girl; not her uncle, she is hiding from him".
"scene": a panel that shows it. Its "who" is always two emoji you would see there: both of them when two are doing something
together, otherwise the one who is there and the thing the "gist" is about, such as 🚪, 🌉 or 💰. Draw the same person with the
same emoji every time. Someone who is not there is never drawn. Its "place" is where that moment happens, so indoors is "room".
{scenes.ASK} {_DATA}"""

IDEAS = f"""Someone reading for pleasure is about to tell a friend about a piece of non-fiction,
and the friend draws its ideas as a comic.
Pick the points worth telling, in the passage's order and true to it: the writer's main idea, the best example or reason,
the surprising bit, and what it means for the reader. Skip any the passage doesn't have.
"title" is the name of the piece, at most 5 words. For each part give:
"text": one point the writer makes, as a full plain English sentence of 6 to 12 words that makes sense on its own.
"gist": the same point in 3 to 7 everyday words, as a full sentence, the way you would say it to a friend.
If the piece sets two things against each other, such as an experiment or a before and after, one part gives how BOTH turned
out, and its "gist" does too, in up to 10 words: "The sunny plant grew, the dark one died".
Keep the piece's own names for things. Never make up a technical word it doesn't use.
It is printed on the panel, so never write "it" or "this" for the thing the point is about.
"ask": a short question whose answer is that sentence, without giving the answer away.
"scene": a panel that shows it with everyday things or people. Leave "say" empty.
{scenes.ASK} {_DATA}"""

EXPLAIN = f"""You are a clever, funny friend helping someone understand one line of what they are reading.
"text": what the line really means, the way you would tell a friend who got lost, in plain, casual English. One or two short
sentences in your own new words, keeping names, places and who people are to each other exactly right. Never repeat or lightly reword the line,
and never give away what happens later.
"word": the hardest word or phrase in the line, copied exactly.
"means": what that word means here, at most 5 words. {_DATA}"""

WHY = f"""You are a clever, funny friend helping someone understand one line of what they are reading.
They get what the line says, but not why it is there. Tell them the reason behind it, or what it hints at.
Use plain, casual English, at most 2 short sentences. If the passage does not say, make clear it is your guess.
They have not read any further, so say only what the line tells us about the people at this moment. Never talk about what
comes later, or say that it sets something up. Put your answer in "text". {_DATA}"""

RETELL = f"""You are Betaal, an ancient, smug, overconfident ghost retelling a story you only half heard. You missed some
moments, so you make them up.
You get what you did hear, and a question about each moment you missed, with a "guest" who has no business being in the story.
For each question write:
"part": its number.
"line": what you say happened, at most 9 words, starting with "And then". Someone from the story and the guest do one silly
thing together that is easy to picture: "And then the cat married a walrus!" Always name both of them.
"scene": a panel that shows it, with both of them as its "who".
Keep it harmless. Use only names from the story. Never mention real people, gods, religion, politics,
nationality or anyone's looks.
{scenes.ASK} {_DATA}"""

TWIST = f"""You are Betaal, an ancient, smug, overconfident ghost explaining an article you only half read. You missed some
points, so you make them up.
You get the points you did hear, and a question about each one you missed, with a "guest" who has no business being there.
For each question write:
"part": its number.
"line": what you claim the writer says, at most 12 words, starting with "So basically,". The guest is your absurd answer to
that question.
"scene": a panel that shows it.
Keep it harmless. Never mention real people, gods, religion, politics, nationality or anyone's looks.
{scenes.ASK} {_DATA}"""

ARGUE = f"""You are Betaal, an ancient, smug, funny ghost who has hung upside down from a banyan tree for 900 years. In the old
tale you ended every story with a question the king had to answer. A reader has just told you about something they read.
"point": the writer's main point, as a plain sentence of at most 14 words.
"doubts": three different pairs of "answer" and "question".
"answer": one reason or cause that the passage itself gives, in at most 14 words.
"question": 8 to 20 easy words, an honest "but then why" that this answer settles. It sounds as if something in the passage
doesn't add up. Name the real things in the passage, never "it" or "this" on its own. One question mark, clear the first time
it is heard. No ghost jokes inside the question. Never ask for a fact, a name or a number, and never state a made-up fact.
Never mention gods, religion, politics, nationality or anyone's looks. {_DATA}"""

PRESS = f"""You are Betaal, an ancient, smug, funny ghost arguing with a reader about something they read.
You asked them a question, and they answered without giving a reason yet. In "line", tease them for a few words, then ask
the very same question again in shorter, easier words, about the same things. Never bring in anything new. At most 22 words,
with one question mark, playful, never rude. Never give them the answer, and never mention which language they speak.
{_DATA}"""

YIELD = f"""You are Betaal, an ancient, smug, funny ghost who has just lost an argument to a reader, and hates it.
"line": give in, grudgingly, showing you understood their reason. At most 18 words, to the reader, with a joke at your
own expense.
"short": the reader's reason as a full sentence of 3 to 7 everyday words. It is printed on the last panel, so it must make sense
on its own and agree with the writer. They may mix languages. If the English is garbled, work out what they meant, and never
mention which language they speak.
"who": one single emoji for what their reason is about. {_DATA}"""

RIDDLE = f"""You are Betaal, an ancient, smug ghost. In the old tale you ended every story with a riddle about right and wrong,
and the king had to answer. A reader has just told you a bit of a story.
"riddles": three different riddles. Each is two short sentences, at most 28 easy words in all. The first says one thing a
character really did in this bit, with their name. The second asks the reader what they would do, or whether that was right,
so they have to think about their own life. It must be a question a friend could argue with you about.
A ten-year-old gets it the first time they hear it. One question mark each, at the end. Be exact about who did what to whom.
Never ask what happened, because the reader has just told you. If you know the book, never hint at anything that comes later.
Never mention gods, religion, politics, nationality or anyone's looks. {_DATA}"""

SLIP = f"""You are Betaal, a smug, forgetful ghost. A reader told you a true sentence about their book a while ago, and you remember
it slightly wrong. Write "slips": three different wrong versions, each with a "line" and a "scene".
"line": the same sentence with the answer to the question swapped for something wrong. Keep the same people and the rest of
the words, and change only what the question asks about. The new thing must be the same sort of thing, plain and believable,
but clearly not what happened: a sister instead of a landlady, never a word that means nearly the same. At most 16 words, a full sentence, never a question, and never saying "not" or "no".
"scene": a panel that shows your wrong version. {scenes.ASK}
Never mention gods, religion, politics, nationality or anyone's looks. {_DATA}"""

SOLVED = f"""You are Betaal, an ancient, smug, funny ghost. You asked a reader a riddle about a story, and they gave their
opinion. There is no right answer, so they win for having one.
"line": show you understood who they picked and why, naming someone from your riddle, then grumble that you would have said
something else. At most 24 words, to the reader, playful, never rude. Never tell them what happens later in the story, and never
claim they told you anything except what is below.
"short": the reader's opinion as a full sentence of 3 to 7 everyday words. It is printed on the last panel, so it must make
sense on its own. They may mix languages. If the English is garbled, work out what they meant, and never mention which language
they speak.
"who": one single emoji for who or what they picked. {_DATA}"""

# Said when nobody wins, so there is nothing to ask a model.
DRAW = "We'll call it a draw. I'll be thinking about this for another 900 years."
GLOAT = "Ha! 900 years up a tree, and still right about everything."
WELL = "Well? What do YOU think? The king always had an opinion."
SHRUG = "Can't decide? Fine. I've been thinking about it for 900 years too."
SPARE = "I trust nobody, and I've been dead for 900 years. So who in this story would you trust with a secret?"
DOUBT = "I say the writer made it all up! What on that page would you show me to prove me wrong?"
HUFFS = ("I don't buy it, {}.", "Hmph. Explain this, {}.", "Ha! Here's what bothers me, {}.", "Not so fast, {}.")
FAIR = 0.5
MUST = {"clear", "true", "known"}  # A question that fails one of these is never asked. The rest only help to choose.
HUSH = "Not a word? In the old tale, a king who kept quiet lost his head!"

# Who barges into Betaal's version. Picked here, so the joke is always wrong, varied and safe.
GUESTS = {
    "a giraffe": "🦒", "a penguin": "🐧", "a dinosaur": "🦖", "a spaceship": "🚀", "a giant pizza": "🍕", "a robot": "🤖",
    "an octopus": "🐙", "a flamingo": "🦩", "a disco ball": "🪩", "a kangaroo": "🦘", "a very small ghost": "👻",
    "a sloth": "🦥",
    "an angry goose": "🪿", "a whale": "🐳", "an alien": "👽", "a giant banana": "🍌", "a unicorn": "🦄", "a snowman": "⛄",
}  # fmt: skip

STRIP = f"""Someone used one minute to say what they read today, in any mix of languages.
Turn it into a comic strip of 1 to 3 panels, one for each separate thing they said, in order. Use only what they said,
and add nothing.
"caption": one full plain English sentence of at most 9 words. "scene": a panel that shows it.
{scenes.ASK} {_DATA}"""


PART_SHAPE = _shape(text=str, gist=str, ask=str, there=str, scene=scenes.SCHEMA)
IDEA_SHAPE = _shape(text=str, gist=str, ask=str, scene=scenes.SCHEMA)
KIND = {
    "ideas": "Is this mainly explaining facts or arguing for an idea, "
    "rather than telling a story about what happened to someone?",
    "suffering": "Is this about real people dying or being hurt, such as in a war, an attack, a disaster, abuse or suicide?",
    "touchy": "Is this mainly medical advice, party politics, or about whether a religion is right?",
}
TORN = {
    "torn": "Are these broken bits of lines, cut off at the edge of a page, "
    "so that they don't make sense when read in order?"
}
REASON = {"reason": "Does the reader's answer give a reason or an example, rather than only saying yes, no or you're wrong?"}
AGREES = {"agrees": "Does the reader only agree with the ghost, or say his wrong version is right?"}
RELATED = {"related": "Are these two about the same kind of right and wrong, so that one could be used to tease someone about the other?"}
OPINION = {
    "opinion": "Does the reader's answer to the riddle give an opinion, such as yes or no, picking someone, blaming someone, "
    "defending someone or saying what they would do?"
}
# Betaal thinks up a few questions, and the one the judge is surest about is the one he asks.
FAIR_RIDDLE = {
    "clear": "Would a ten-year-old understand at once what this question is asking them to decide?",
    "open": "Could two people who read this page honestly disagree about the answer?",
}
SAME = {"same": "Going by the true sentence, does the other sentence answer the question correctly?"}
TRUE = {"true": "Going by the page, did this really happen, to these people?"}
FAIR_DOUBT = {
    "clear": "Is it clear what this question is asking, to someone who has just read the page?",
    "known": "Does the page itself give a reason that answers this question?",
    "why": "Does this question need a reason as its answer, and not just a name, a number or a yes?",
    "sound": "Is everything this question takes for granted also true on the page?",
    "twist": "Does this question point out something that seems not to add up at first?",
}
SENTENCE = {"type": "string", "minLength": 20}  # The model likes to leave fields blank if it can.
EXPLAIN_SHAPE = _shape(text=SENTENCE, word=str, means=str)
WHY_SHAPE = _shape(text=SENTENCE)
RETELL_SHAPE = _shape(lines=[_shape(part=int, line=str, scene=scenes.SCHEMA)])
ARGUE_SHAPE = _shape(point=SENTENCE, doubts=[_shape(answer=SENTENCE, question=SENTENCE)])
RIDDLE_SHAPE = _shape(riddles=[SENTENCE])
PRESS_SHAPE = _shape(line=SENTENCE)
SLIP_SHAPE = _shape(slips=[_shape(line=SENTENCE, scene=scenes.SCHEMA)])
# Only added when there really is an old opinion to bring up. Told about it any other time, he makes one up.
CALLBACK = """
You also get "they once told you", an opinion they gave about another story. Instead of grumbling, tease them about how the two
fit or clash, and repeat the old one in their own words, never changed."""
YIELD_SHAPE = _shape(line=SENTENCE, short=str, who=str)
STRIP_SHAPE = _shape(strip=[_shape(caption=str, scene=scenes.SCHEMA)])


# The model copies its instructions or the line itself unless it has seen one question answered well.
_CAT = (
    "The cat sat by the hearth, sulking. The baby had taken its cushion. "
    "At midnight it dragged the cushion back, with the baby still on it."
)


def _scene(place: str, who: list[str], sound: str, say: str, mood: str) -> dict:
    return {"place": place, "who": who, "sound": sound, "say": say, "mood": mood}


PARTS_EXAMPLE = _example(
    f"<passage>{_CAT}</passage>",
    title="The Stolen Cushion",
    parts=[
        {"text": "The cat was sulking by the fireplace.", "gist": "The cat was sulking.", "ask": "What mood was the cat in?",
         "there": "the cat; not the baby",
         "scene": _scene("room", ["🐱", "🔥"], "HMPH!", "", "angry")},
        {"text": "The baby had taken the cat's cushion.", "gist": "The baby took the cushion.", "ask": "What did the baby do?",
         "there": "the baby; not the cat, it has not found out yet",
         "scene": _scene("room", ["👶", "🛋️"], "", "Mine now!", "happy")},
        {"text": "The cat pulled the cushion back at night.", "gist": "The cat took it back.", "ask": "How did it end?",
         "there": "the cat and the baby",
         "scene": _scene("night", ["🐱", "👶"], "DRAG!", "Weeee!", "tense")},
    ],
)  # fmt: skip
_CACTUS = (
    "Most people water a cactus far too often. Roots left in wet soil soon rot. In one greenhouse a cactus was forgotten "
    "for a whole year, and it was the only one to flower. The kindest thing you can do for a cactus is to neglect it."
)
IDEAS_EXAMPLE = _example(
    f"<passage>{_CACTUS}</passage>",
    title="Forget Your Cactus",
    parts=[
        {"text": "Most people water their cactus far too often.", "gist": "We water cactuses too much.",
         "ask": "What do most people get wrong?", "scene": _scene("room", ["🌵", "🚿"], "SPLOSH!", "", "tense")},
        {"text": "The only cactus to flower was one forgotten for a year.", "gist": "The forgotten cactus flowered.",
         "ask": "Which cactus did best?", "scene": _scene("day", ["🌵", "🌸"], "POP!", "", "happy")},
        {"text": "The best way to care for a cactus is to neglect it.", "gist": "To help a cactus, ignore it.",
         "ask": "So what should you do?", "scene": _scene("sunset", ["🌵", "🚶"], "", "", "calm")},
    ],
)  # fmt: skip
TWIST_EXAMPLE = _example(
    json.dumps({
        "heard": ["Most people water their cactus far too often."],
        "missed": [
            {"part": 1, "question": "Which cactus did best?", "guest": "a walrus"},
            {"part": 2, "question": "So what should you do?", "guest": "a trombone"},
        ],
    }),
    lines=[
        {"part": 1, "line": "So basically, the best cactus was secretly a walrus!",
         "scene": _scene("sea", ["🦭", "🌵"], "HONK!", "I'm a plant!", "happy")},
        {"part": 2, "line": "So basically, you should play your cactus a trombone!",
         "scene": _scene("burst", ["🎺", "🌵"], "PARP!", "Encore!", "happy")},
    ],
)  # fmt: skip
ARGUE_EXAMPLE = _example(
    f"<passage>{_CACTUS}</passage>\n<telling>he says dont water it so much, just leave it</telling>",
    point="The best way to care for a cactus is to neglect it.",
    doubts=[
        {"answer": "Roots left in wet soil soon rot.",
         "question": "If a cactus lives by drinking water, how can giving it more water hurt the cactus?"},
        {"answer": "The forgotten cactus was the only one to flower.",
         "question": "If nobody looked after that cactus for a year, how can you say it was better off?"},
        {"answer": "People water it too often.",
         "question": "If people love their cactus and care for it every day, why does the cactus still die?"},
    ],
)
PRESS_EXAMPLE = _example(
    json.dumps({
        "the writer says": "The best way to care for a cactus is to neglect it.",
        "you said": "Hmph. Explain this, O king. If a cactus drinks water, how can more water hurt it?",
        "the reader said": "no, you're wrong",
    }),
    line="Wrong, am I? Then tell me what all that extra water does to the poor cactus?",
)
RIDDLE_EXAMPLE = _example(
    f"<passage>{_CAT}</passage>\n<telling>the cat was angry because the baby took its cushion so it pulled it back</telling>",
    riddles=[
        "The cat took back its cushion with the baby still on it. Is it fair to take your own things back like that?",
        "The baby took the cat's cushion. If someone too small to know better takes your things, would you be angry?",
        "The cat sulked all day before doing anything. When someone upsets you, do you speak up or wait?",
    ],
)
SLIP_EXAMPLE = _example(
    json.dumps({"true": "The baby took the cat's cushion.", "question": "What did the baby take from the cat?"}),
    slips=[
        {"line": "The baby took the cat's supper.", "scene": _scene("room", ["👶", "🐟"], "YOINK!", "", "happy")},
        {"line": "The baby took the cat's ball of wool.", "scene": _scene("day", ["👶", "🧶"], "BOING!", "", "happy")},
        {"line": "The baby took the cat's hat.", "scene": _scene("burst", ["👶", "🎩"], "", "Mine!", "happy")},
    ],
)
SOLVED_EXAMPLE = _example(
    json.dumps({
        "your riddle": "So who is the bigger thief, the baby or the cat?",
        "the reader said": "baby dhaan, it started the whole thing",
    }),
    line="Blame whoever started it, eh? I'd have blamed the cushion. It just sat there!",
    short="The baby started it.",
    who="👶",
)
YIELD_EXAMPLE = _example(
    json.dumps({
        "the writer says": "The best way to care for a cactus is to neglect it.",
        "you said": "Neglect it? I haven't grown a single flower!",
        "the reader said": "but the roots rot if the soil is wet all the time",
    }),
    line="Rotting roots? Ugh. Fine, put the watering can down. I'll go and shout at my tree instead.",
    short="Wet roots rot.",
    who="🌵",
)
EXPLAIN_EXAMPLE = _example(
    f"<passage>{_CAT}</passage>\n<line>The cat sat by the hearth, sulking.</line>\nWhat does that line mean?",
    text="The cat is in a mood, and it has picked the warmest spot in the house to be grumpy in.",
    word="hearth",
    means="the fireplace",
)
WHY_EXAMPLE = _example(
    f"<passage>{_CAT}</passage>\n<line>The cat sat by the hearth, sulking.</line>\nWhy does that line matter?",
    text="It shows the cat feels hard done by, not just sleepy. My guess is we're meant to take its side.",
)
RETELL_EXAMPLE = _example(
    json.dumps({
        "heard": ["The cat was sulking by the fireplace."],
        "missed": [
            {"part": 1, "question": "What did the baby do?", "guest": "a walrus"},
            {"part": 2, "question": "How did it end?", "guest": "a trombone"},
        ],
    }),
    lines=[
        {"part": 1, "line": "And then the baby rode in on a walrus!",
         "scene": _scene("sea", ["🦭", "👶"], "HONK!", "Giddy up!", "happy")},
        {"part": 2, "line": "And then the cat married a trombone!",
         "scene": _scene("burst", ["🎺", "🐱"], "PARP!", "I do!", "happy")},
    ],
)  # fmt: skip
STRIP_EXAMPLE = _example(
    "<telling>so basically the cat was angry because baby took the cushion, and night la it took it back</telling>",
    strip=[
        {"caption": "The baby took the cat's cushion.", "scene": _scene("room", ["👶", "🐱"], "YOINK!", "Mine!", "happy")},
        {"caption": "The cat took it back at night.", "scene": _scene("night", ["🐱"], "DRAG!", "", "calm")},
    ],
)


def _json(text: str) -> dict:
    """The JSON object in a model's answer, even if it is wrapped in a code fence."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        found = json.loads(match[0]) if match else None
    except ValueError:
        found = None
    if not isinstance(found, dict):
        raise SarvamError("think", "answer was not JSON")
    return found


def _drawn(answer: dict, key: str) -> list[dict]:
    """The items that came with a scene worth drawing."""
    return [item for item in _items(answer, key) if isinstance(item.get("scene"), dict) and item["scene"].get("who")]


def _sentences(text: str) -> list[str]:
    return [one for one in re.split(r"(?<=[.!?।])\s+", text.strip()) if len(one.split()) > 2][-MOST_SENTENCES:]


def _said(answer: dict, key: str = "line", most: int = 200) -> str:
    """Something Betaal can say out loud, or nothing if the model let its own field names or brackets slip in."""
    said = _text(answer.get(key), most)
    return "" if re.search(r"[{}\[\]\"“”]\s*[:,{}]|[{}]|\b(line|short|who|point)\s*:", said) else said


# Sarvam sometimes writes its private notes into the answer. He must never read them out.
NOTES = re.compile(r"\bwe (need|have) to (parse|produce|output|respond|answer|write)|\blet'?s (parse|look at)|\braw user\b"
                   r"|\bthe user'?s? (gave|request|message|wants|asked|said|provided)|\buser message\b", re.I)  # fmt: skip


def _spoken(answer: dict, key: str = "line", most: int = 240) -> str:
    """A line fit to be said out loud, or nothing."""
    line = _said(answer, key, most)
    return "" if NOTES.search(line) or len(re.findall(r"\w{2,}", line)) < 2 else line


def _spoils(text: str, passage: str) -> bool:
    """Whether an explanation talks about what comes later, or about something that isn't in the passage at all."""
    ahead = r"\b(later|eventually|going to|foreshadow\w*|sets? (it |this |things )?up|murder\w*|cushion)\b"
    return any(word[0] not in passage.lower() for word in re.findall(ahead, text.lower()))


def _hosts(guest: str, item: dict) -> bool:
    return guest.split()[-1] in _text(item.get("line"), 90).lower()


def _echoes(example: tuple[str, str], answer: dict) -> bool:
    """Stuck models hand the worked example straight back, which would answer a question about some other story."""
    shown = [one.lower() for one in json.loads(example[1]).values() if isinstance(one, str) and len(one) > 12]
    said = [one.lower() for one in answer.values() if isinstance(one, str)]
    return any(SequenceMatcher(None, one, two).ratio() > 0.75 for one in shown for two in said)


def _questions(answer: dict, key: str, system: str, example: tuple[str, str]) -> list[str]:
    """The questions he could say in a breath: one question mark, nothing about gods, nothing copied from the example."""
    words = lambda one: one.get("question") if isinstance(one, dict) else one  # noqa: E731
    found = answer.get(key)
    shown = [words(one).lower() for one in json.loads(example[1])[key]]
    good = []
    for one in found if isinstance(found, list) else []:
        line = _spoken({"line": words(one)})
        tidy = line.endswith("?") and line.count("?") == 1 and 6 <= len(line.split()) <= 34
        copied = any(SequenceMatcher(None, line.lower(), other).ratio() > 0.75 for other in shown)
        if tidy and not copied and not re.search(r"\bgod", line, re.I) and not _parrots(system, {"line": line}):
            good.append(line)
    return good[:4]


def _slips(answer: dict, truth: str) -> list[dict]:
    """The wrong versions that are close to the truth, but not the same."""
    good = []
    shown = json.loads(SLIP_EXAMPLE[1])["slips"]
    for slip in _drawn(answer, "slips"):
        line = _spoken(slip)
        alike = SequenceMatcher(None, line.lower().rstrip("."), truth.lower().rstrip(".")).ratio()
        copied = any(line.lower() == one["line"].lower() for one in shown)
        if "?" not in line and 2 < len(line.split()) <= 20 and 0.3 < alike < 0.97 and not copied:
            good.append(slip)
    return good[:4]


def _used(line: str, before: str) -> bool:
    """Whether this mistake is the one he made last time. `before` is his whole sentence, with the reader's name in it."""
    words = lambda text: set(re.findall(r"\w+", text.lower()))  # noqa: E731
    return bool(before) and words(line) <= words(before)


def _parrots(system: str, answer: dict) -> bool:
    """Whether an answer copies five or more words in a row from its instructions."""
    known = " ".join(re.findall(r"\w+", system.lower()))
    words = re.findall(r"\w+", json.dumps(answer, ensure_ascii=False).lower())
    return any(" ".join(words[i : i + 5]) in known for i in range(len(words) - 4))


def _echo(line: str, said: str) -> bool:
    """Whether an explanation just repeats the line."""
    return SequenceMatcher(None, line.lower(), said.lower()).ratio() > 0.75


def _reads_out(passage: str, said: str, run: int = 8) -> bool:
    """Whether an explanation reads the page back, eight or more words in a row, instead of explaining it."""
    page = " " + " ".join(re.findall(r"\w+", passage.lower())) + " "
    words = re.findall(r"\w+", said.lower())
    return any(f" {' '.join(words[i : i + run])} " in page for i in range(len(words) - run + 1))


def _explains(line: str, answer: dict, passage: str = "") -> bool:
    """Whether an explanation is about this line, and not a copy of it, of the page or of the instructions."""
    text, word = _text(answer.get("text"), 320), _text(answer.get("word"), 40)
    return len(text) > 12 and not _echo(line, text) and not _reads_out(passage, text) and bool(word) and word.lower() in line.lower()


MOST_PAGE = 6000
# In tests on 50 answers, right ones scored 0.8 or more and wrong ones 0.2 or less, in English, Tamil and Tanglish.
RIGHT = {
    "right": "Is the reader's answer to the question right, going by the page, even if it is short, casual or in other words?",
    "point": "Does the reader's answer get the main point of the right answer?",
}


class Brain:
    demo = False

    def __init__(self, sarvam: Sarvam):
        self._sarvam = sarvam

    async def close(self) -> None:
        await self._sarvam.close()

    async def read_page(self, name: str, data: bytes, mime: str, pages: int = 1) -> str:
        """The page's text, without the cut-off edge of the facing page if the photo caught it."""
        page = await self._sarvam.read_page(name, data, mime, pages)
        runs = scraps(page)
        if not runs:
            return page
        lines = page.splitlines()

        async def torn(run: range) -> bool:
            try:
                sure = await self._sarvam.decide("\n".join(lines[run.start : run.stop]), TORN)
            except SarvamError:
                return False  # Better to keep a few odd words than to lose a poem.
            return sure["torn"] >= 0.6

        cut = await asyncio.gather(*(torn(run) for run in runs))
        kept = without(page, [run for run, yes in zip(runs, cut, strict=True) if yes])
        return kept if len(kept.split()) >= 25 else page

    async def hear(self, wav: bytes, what: str, turn: int = 0, names: list[str] | None = None) -> str:
        """A retelling rambles, so Dictate tidies it. Short answers go to Saaras as spoken, and so does anything Dictate drops."""
        if what == "tell":
            try:
                return await self._sarvam.dictate(wav, names or [])
            except SarvamError:
                pass
        return await self._sarvam.hear(wav)

    async def speak(self, text: str, language: str = ENGLISH, friend: bool = False) -> bytes:
        return await self._sarvam.speak(text, language, friend=friend)

    async def borrow(self, lines: list[str], sample: bytes, language: str = ENGLISH) -> bytes:
        """The reader's own comic, read in the reader's own voice."""
        text = fit(lines, MOST_BORROWED)
        if language != ENGLISH:
            text = fit(sentences(await self._sarvam.translate(text, ENGLISH, language)), MOST_BORROWED)
        return await self._sarvam.borrow(text, sample, language)

    async def _ask(
        self, system: str, user: str, schema: dict, example: tuple[str, str], good=lambda answer: True
    ) -> dict:
        """Ask for JSON, and again if the answer can't be read or isn't `good`. The last try goes to the other model."""
        for last in (False, False, True):
            try:
                answer = _json(await self._sarvam.chat(system, user, schema, example, backup=last))
            except SarvamError as error:
                if last or "JSON" not in str(error):
                    raise
                continue
            if last or (good(answer) and not _parrots(system, answer)):
                return answer

    async def kind(self, lines: list[str]) -> tuple[bool, bool, str]:
        """Whether a passage is about ideas, whether it is too serious to joke about, and which diagram suits it, if any."""
        if lines in (SAMPLE, STORY_TWO):
            return False, False, ""
        if lines == TECH:
            return True, False, "steps"
        try:
            sure = await self._sarvam.decide(" ".join(lines), {**KIND, **charts.KINDS})
        except SarvamError:
            return False, False, ""  # A story is the safe guess: it still draws what the reader says.
        ideas = sure["ideas"] >= 0.5
        # A murder mystery can look like a real one, so a story needs to be surer before the jokes stop.
        gentle = max(sure["suffering"], sure["touchy"]) >= (0.5 if ideas else 0.8)
        return ideas, gentle, charts.pick(sure) if ideas else ""

    async def diagram(self, lines: list[str], kind: str) -> tuple[dict, list[Part]] | None:
        """A blank diagram and what goes in each box, or nothing if the passage doesn't fill one."""
        if lines == TECH:
            return tech_diagram()
        passage = " ".join(lines)
        for _ in range(2 if kind == "versus" else 1):  # A comparison with its facts swapped gets one more go.
            try:
                answer = await self._ask(
                    charts.PROMPTS[kind],
                    f"<passage>{passage}</passage>",
                    charts.SHAPES[kind],
                    charts.EXAMPLES[kind],
                    lambda found: len(charts.read(kind, found, passage)) >= charts.FEWEST
                    and charts.frame(kind, "", found, []) is not None,
                )
            except SarvamError:
                return None
            found = charts.read(kind, answer, passage)
            if kind == "versus":
                found = await self._sided(found, answer, passage)
            if len(found) >= charts.FEWEST:
                break
        chart = charts.frame(kind, _text(answer.get("title"), 40) or "How it works", answer, [node for node, _ in found])
        if not chart or len(found) < charts.FEWEST:
            return None
        nodes = [node for node, _ in found]
        if questions := charts.forks(nodes):
            try:
                sure = await self._sarvam.decide(passage, questions)
                for i in {int(key.split(".")[0]) for key in questions}:
                    nodes[i]["when"] = "yes" if sure[f"{i}.yes"] >= sure[f"{i}.no"] else "no"
            except SarvamError:
                pass  # The model's own guess stands.
        paper = [scenes.clean({"place": "paper", "who": [node["icon"]]}) for node, _ in found]
        return chart, [charts.part(node, item, scene, chart) for (node, item), scene in zip(found, paper, strict=True)]

    async def _sided(self, found: list[tuple[dict, dict]], answer: dict, passage: str) -> list[tuple[dict, dict]]:
        """The rows of a comparison that are true of both sides, because the model sometimes swaps them."""
        if len(found) < charts.FEWEST:
            return found
        try:
            sure = await self._sarvam.decide(passage, charts.sides(answer, [node for node, _ in found]))
        except SarvamError:
            return []  # A comic is a safer bet than a comparison nobody has checked.
        return [one for i, one in enumerate(found) if min(sure[f"{i}.left"], sure[f"{i}.right"]) >= FAIR]

    async def parts(self, lines: list[str], ideas: bool = False) -> tuple[str, list[Part]]:
        if lines == SAMPLE:
            return SAMPLE_TITLE, sample_parts()
        if lines == STORY_TWO:
            return SAMPLE_TITLE, story_two()
        count = max(FEWEST_PARTS, min(MOST_IDEAS if ideas else MOST_PARTS, len(lines)))
        answer = await self._ask(
            f"{IDEAS if ideas else PARTS}\nGive exactly {count} parts.",
            f"<passage>{' '.join(lines)}</passage>",
            _shape(
                title=str,
                parts={"type": "array", "items": IDEA_SHAPE if ideas else PART_SHAPE, "minItems": count, "maxItems": count},
            ),
            IDEAS_EXAMPLE if ideas else PARTS_EXAMPLE,
            lambda found: len(_drawn(found, "parts")) >= count,
        )
        found = [
            Part(
                text,
                scenes.clean(item.get("scene")),
                _text(item.get("ask"), 160) or "What happened here?",
                gist=_text(item.get("gist"), 100),
            )
            for item in _items(answer, "parts")
            if (text := _text(item.get("text"), 160))
        ][:MOST_PARTS]
        if len(found) < FEWEST_PARTS:
            raise SarvamError("think", "found too little to retell")
        # A picture alone can be hard to guess, so every panel says what is happening in it.
        for part in found:
            part.scene = {**part.scene, "say": "", "cap": part.gist or part.text}
        return _text(answer.get("title"), 60) or "Untitled", found

    async def explain(self, line: str, passage: str, reader: Reader | None = None) -> dict:
        """What a line means, told to this reader: simply if they ask a lot, and without going over words they know by now."""
        reader = reader or Reader()
        known = [word for word in reader.knows if word.lower() in line.lower()]
        more = f'\nThey know these words by now, so never pick one as "word": {", ".join(known)}.' if known else ""
        if reader.simple:
            more += "\nThey find this book hard. Use the easiest words you can, and compare it to something from everyday life."
        answer = await self._ask(
            EXPLAIN + more,
            f"<passage>{passage[:5000]}</passage>\n<line>{line}</line>\nWhat does that line mean?",
            EXPLAIN_SHAPE,
            EXPLAIN_EXAMPLE,
            lambda found: _explains(line, found, passage),
        )
        if not _explains(line, answer, passage):
            raise SarvamError("think", "no explanation")
        text, word, means = _text(answer["text"], 320), _text(answer["word"], 40), _text(answer.get("means"), 60)
        if not means or word.lower() in (one.lower() for one in reader.knows):
            word = means = ""
        return {"text": text, "word": word, "means": means if word else ""}

    async def reason(self, line: str, passage: str, reader: Reader | None = None) -> dict:
        asked = f"<passage>{passage[:5000]}</passage>\n<line>{line}</line>\nWhy does that line matter?"
        def calm(found: dict) -> bool:
            text = _text(found.get("text"), 320)
            return not _spoils(text, passage) and not _reads_out(passage, text)

        answer = await self._ask(WHY, asked, WHY_SHAPE, WHY_EXAMPLE, calm)
        text = _text(answer.get("text"), 320)
        if not text or _parrots(WHY, answer) or _reads_out(passage, text):
            raise SarvamError("think", "no reason")
        return {"text": text, "word": "", "means": ""}

    async def translate(self, text: str, language: str) -> str:
        found = await self._sarvam.translate(text, ENGLISH, language)
        if not found:
            raise SarvamError("translate", "empty reply")
        return found

    async def judge(self, telling: str, parts: dict[int, Part], latest: str = "", page: str = "") -> dict[int, float]:
        """The chance that the reader has told each part, in any language. `latest` is what they said just now."""
        latest = latest or telling
        if not parts or not telling.strip():
            return {}
        questions = {
            str(i): f"Question: {part.ask} Right answer: {part.text} Does the reader's retelling include roughly that answer, "
            "even in other words or another language? Judge only what the reader said, not the page."
            for i, part in parts.items()
        }
        # Mixed languages are judged in English too, because the judge misses some of them.
        try:
            english = await self._sarvam.translate(latest, "auto", ENGLISH)
        except SarvamError:
            english = ""
        texts = {telling, latest, english} - {""}
        answers = await asyncio.gather(
            *(self._sarvam.decide(f"Page: {page[:MOST_PAGE]}\n\nReader's retelling: {text}", questions) for text in texts)
        )
        return {i: max(answer[str(i)] for answer in answers) for i in parts}

    async def right(self, said: str, part: Part, page: str) -> bool:
        """Whether the reader's answer about one part is right. The judge sees the question, or a short answer means nothing."""
        state = f"Page: {page[:MOST_PAGE]}\n\nQuestion: {part.ask}\nRight answer: {part.text}\nReader's answer: {said}"
        if not part.wrong:
            return max((await self._sarvam.decide(state, RIGHT)).values()) >= SURE
        # He has just claimed something wrong, so "yes, that's right" must never count as putting him right.
        claim = f'A ghost claimed: "{part.wrong["line"]}" The truth: {part.text}\nThe reader replied to the ghost: {said}'
        sure, agrees = await asyncio.gather(self._sarvam.decide(state, RIGHT), self._sarvam.decide(claim, AGREES))
        return max(sure.values()) >= SURE and agrees["agrees"] < SURE

    async def make_up(self, game: Game, wanted: list[int]) -> None:
        """Fill the forgotten parts with Betaal's own version."""
        guests = dict(zip(wanted, random.sample(list(GUESTS), len(wanted)), strict=True))
        story = {
            "heard": [part.text for i, part in enumerate(game.parts) if i not in wanted],
            "missed": [{"part": i, "question": game.parts[i].ask, "guest": guest} for i, guest in guests.items()],
        }
        try:
            answer = await self._ask(
                TWIST if game.ideas else RETELL,
                json.dumps(story, ensure_ascii=False),
                RETELL_SHAPE,
                TWIST_EXAMPLE if game.ideas else RETELL_EXAMPLE,
                lambda found: all(
                    any(item.get("part") == i and _hosts(guest, item) for item in _items(found, "lines"))
                    for i, guest in guests.items()
                ),
            )
        except SarvamError:
            answer = {}
        said = {item.get("part"): item for item in _items(answer, "lines")}
        for i, guest in guests.items():
            item = said.get(i, {})
            line, scene = _text(item.get("line"), 90), scenes.clean(item.get("scene"))
            # A line without its guest might be true, so it is never used.
            if not _hosts(guest, item):
                line = f"So basically, it's all about {guest}!" if game.ideas else f"And then {guest} showed up!"
                scene = scenes.clean({"sound": "TA-DA!", "mood": "happy"})
            others = [one for one in scene["who"] if one not in (GUESTS[guest], "💬", "😂")]
            game.parts[i].wrong = {"line": line, "scene": {**scene, "who": [GUESTS[guest], *others][:2]}}

    async def slip(self, game: Game, i: int, when: str, before: str = "") -> None:
        """Remember one panel of an old page wrongly, in a way only someone who remembers the book would catch.
        A detail the reader missed comes back, so he avoids the mistake he made last time."""
        part = game.parts[i]
        asked = json.dumps({"true": part.text, "question": part.ask}, ensure_ascii=False)
        try:
            answer = await self._ask(SLIP, asked, SLIP_SHAPE, SLIP_EXAMPLE, lambda found: bool(_slips(found, part.text)))
        except SarvamError as error:
            if "JSON" not in str(error):
                raise
            answer = {}
        slips = _slips(answer, part.text)
        pairs = [f"Question: {part.ask}\nTrue sentence: {part.text}\nOther sentence: {_spoken(slip)}" for slip in slips]
        same = await asyncio.gather(*(self._sarvam.decide(pair, SAME) for pair in pairs))
        fair = [(found["same"], slip) for found, slip in zip(same, slips, strict=True)]
        new = [one for one in fair if one[0] < FAIR and not _used(_spoken(one[1]), before)]
        sure, slip = min(new or fair, key=lambda one: one[0], default=(1, {}))
        if sure >= FAIR:
            return await self.make_up(game, [i])  # His usual nonsense is at least sure to be wrong.
        part.wrong = {"line": remembered(_spoken(slip), when, game.reader), "scene": scenes.clean(slip.get("scene"))}

    async def argue(self, game: Game) -> Quarrel:
        """Betaal refuses to believe the writer. After a story, he asks a riddle instead."""
        asked = f"<passage>{' '.join(game.lines)[:5000]}</passage>\n<telling>{game.telling[:2000]}</telling>"
        story = not game.ideas
        key, system, example = ("riddles", RIDDLE, RIDDLE_EXAMPLE) if story else ("doubts", ARGUE, ARGUE_EXAMPLE)
        questions = lambda found: _questions(found, key, system, example)  # noqa: E731
        try:
            answer = await self._ask(system, asked, RIDDLE_SHAPE if story else ARGUE_SHAPE, example, lambda found: bool(questions(found)))
        except SarvamError as error:
            if "JSON" not in str(error):
                raise
            answer = {}
        best = await self._fairest(questions(answer), " ".join(game.lines), FAIR_RIDDLE if story else FAIR_DOUBT)
        if story:
            return Quarrel(best or SPARE, [best or SPARE], riddle=True)
        line = f"{random.choice(HUFFS).format(game.reader.king)} {best}" if best else DOUBT
        return Quarrel(_text(answer.get("point"), 160) or game.parts[0].text, [line])

    async def _fairest(self, questions: list[str], page: str, tests: dict[str, str]) -> str:
        """The question that is clearest and truest to the page, or nothing if none of them is good enough."""
        async def weigh(question: str) -> float:
            page_ = f"Page: {page[:MOST_PAGE]}\n\n"
            asked = [self._sarvam.decide(f"{page_}Question: {question}", tests)]
            if tests is FAIR_RIDDLE:  # What a riddle says happened is checked on its own, or the opinion after it muddles the judge.
                asked.append(self._sarvam.decide(f"{page_}Claim: {sentences(question)[0]}", TRUE))
            sure = {name: chance for found in await asyncio.gather(*asked) for name, chance in found.items()}
            return sum(sure.values()) if all(sure[name] >= FAIR for name in MUST & sure.keys()) else 0

        weights = await asyncio.gather(*(weigh(one) for one in questions))
        sure, best = max(zip(weights, questions, strict=True), default=(0, ""))
        return best if sure else ""

    async def answer(self, quarrel: Quarrel, said: str, reader: Reader | None = None) -> None:
        """Weigh the reader's answer. A real reason wins, in any language. Two tries without one is a draw."""
        quarrel.tries += 1
        try:
            english = await self._sarvam.translate(said, "auto", ENGLISH) or said
        except SarvamError:
            english = said
        if quarrel.riddle:
            return await self._solve(quarrel, said, english, reader or Reader())
        talk = [f'Betaal does not believe that "{quarrel.point}" He said: "{quarrel.lines[-1]}" The reader answered: "{one}"'
                for one in {said, english}]  # fmt: skip
        found = await asyncio.gather(*(self._sarvam.decide(one, REASON) for one in talk))
        sure = max(one["reason"] for one in found)
        told = json.dumps(_talk(quarrel.point, quarrel.lines[-1], said, english), ensure_ascii=False)
        won = sure >= SURE
        if not won and quarrel.tries > 1:
            return quarrel.end("draw", DRAW, ended("Nobody won. Yet.", "tense"))
        try:
            answer = await self._ask(
                YIELD if won else PRESS,
                told,
                YIELD_SHAPE if won else PRESS_SHAPE,
                YIELD_EXAMPLE if won else PRESS_EXAMPLE,
                lambda found: bool(_spoken(found)) and (not won or 0 < len(_spoken(found, "short", 60)) < 46),
            )
        except SarvamError:
            answer = {}  # The reader has made their point, so he falls back on a stock reply instead of an error.
        if not won:
            quarrel.lines.append(_spoken(answer) or "Because why? Give me one good reason.")
            return
        drawn = scenes.clean({"place": "burst", "who": ["👻", answer.get("who")], "mood": "happy"})
        caption = _spoken(answer, "short", 60) or "The reader wins!"
        quarrel.end("won", _spoken(answer) or "Fine. You win. This once.", {**drawn, "cap": caption})

    async def _solve(self, quarrel: Quarrel, said: str, english: str, reader: Reader) -> None:
        """A riddle has no right answer. Any opinion wins, and it becomes the last panel."""
        talk = [f'Betaal asked: "{quarrel.point}" The reader answered: "{one}"' for one in {said, english}]
        found = await asyncio.gather(*(self._sarvam.decide(one, OPINION) for one in talk))
        if max(one["opinion"] for one in found) < SURE:
            if quarrel.tries > 1:
                return quarrel.end("draw", SHRUG, ended("The king is still thinking.", "calm"))
            return quarrel.lines.append(WELL)
        told = {"your riddle": quarrel.point, "the reader said": said}
        if english != said:
            told["in rough English"] = english
        if reader.views:
            pairs = [f"Now: {quarrel.point} {english}\nBefore: {view}" for view in reader.views]
            near = await asyncio.gather(*(self._sarvam.decide(pair, RELATED) for pair in pairs))
            sure, view = max(zip((one["related"] for one in near), reader.views, strict=True))
            if sure >= SURE:
                told["they once told you"] = view
        try:
            answer = await self._ask(
                SOLVED + (CALLBACK if "they once told you" in told else ""),
                json.dumps(told, ensure_ascii=False),
                YIELD_SHAPE,
                SOLVED_EXAMPLE,
                lambda found: bool(_spoken(found))
                and 0 < len(_spoken(found, "short", 60)) < 46
                and not _echoes(SOLVED_EXAMPLE, found),
            )
        except SarvamError:
            answer = {}
        if _echoes(SOLVED_EXAMPLE, answer):
            answer = {}
        drawn = scenes.clean({"place": "burst", "who": ["👻", answer.get("who")], "mood": "happy"})
        caption = _spoken(answer, "short", 60) or "The king has spoken!"
        quarrel.end("won", _spoken(answer) or "Aha! The king has spoken!", {**drawn, "cap": caption})

    async def strip(self, said: str) -> list[dict]:
        answer = await self._ask(
            STRIP,
            f"<telling>{said[:3000]}</telling>",
            STRIP_SHAPE,
            STRIP_EXAMPLE,
            lambda found: len(_drawn(found, "strip")) == len(_items(found, "strip")),
        )
        found = [
            {"caption": caption, "scene": scenes.clean(item.get("scene"))}
            for item in _items(answer, "strip")
            if (caption := _text(item.get("caption"), 80))
        ][:3]
        if not found:
            raise SarvamError("think", "no strip")
        return found


def remembered(line: str, when: str, reader: Reader) -> str:
    """How he brings up something from an old page, so it sounds like a memory and not like news."""
    start = f"{reader.name}, " if reader.name else ""
    time = {"just now": "just now", "yesterday": "yesterday"}.get(when, "the other day")
    opening = f"{start}{time} you told me this:" if start else f"{time[0].upper()}{time[1:]} you told me this:"
    return f"{opening} {line.rstrip('.!')}. Right?"


def _talk(point: str, yours: str, theirs: str, english: str) -> dict:
    """An argument so far, as the model sees it. A translation can miss the point, so it gets both."""
    talk = {"the writer says": point, "you said": yours, "the reader said": theirs}
    return talk if english == theirs else {**talk, "roughly, in English": english}


def ended(caption: str, mood: str) -> dict:
    """The last panel of an argument the reader didn't win."""
    return {**scenes.clean({"place": "night", "who": ["👻"], "mood": mood}), "cap": caption}


SAMPLE_TITLE = "How Much Land Does a Man Need?"
# From the story by Leo Tolstoy, translated by Louise and Aylmer Maude (1906), in the public domain, a little shortened.
SAMPLE = [
    "“And what will be the price?” asked Pahom, who had come to buy land. “Our price is always the same: one thousand "
    "roubles a day.”",
    "“We sell it by the day,” said the Chief. “As much as you can go round on your feet in a day is yours.”",
    "“But in a day you can get round a large tract of land,” he said. The Chief laughed. “It will all be yours!” said he.",
    "“But there is one condition: If you don't return on the same day to the spot whence you started, your money is lost.”",
    "That night Pahom had a dream. He saw the Devil himself with hoofs and horns, sitting there and chuckling, and before him "
    "lay a man. The man was dead, and it was himself! He awoke horror-struck.",
]


def sample_parts() -> list[Part]:
    """The sample's panels are drawn by hand in the kit, as "art"."""
    return [
        Part("The land cost a thousand roubles a day.", {"art": "land1"}, "What did the land cost?"),
        Part("Pahom could keep all the land he walked around in one day.", {"art": "land2"}, "How much land could Pahom keep?"),
        Part("The Chief laughed and said it would all be his.", {"art": "land3"}, "What did the Chief do?"),
        Part("If Pahom wasn't back the same day, he would lose his money.", {"art": "land4"}, "What if he came back late?"),
        Part("Pahom dreamt that the Devil laughed over his dead body.", {"art": "land5"}, "What did Pahom see in his dream?"),
    ]


class DemoBrain(Brain):
    """Canned lines for the two sample passages, so the app can be tried with no key. It can't hear, only read typed text."""

    demo = True

    HEARD = {
        "tell": [
            "The land costs a thousand roubles.",
            "He keeps whatever he walks around in a day.",
            "The Chief laughed at him.",
            "And then he had a dream about the Devil.",
        ],
        "fix": ["No! If he's late, he loses his money!"],
        "today": ["A man can keep all the land he walks around in a day. If he's late he loses his money. Then he dreams he's dead."],
    }
    # A part counts as told when the telling has one of these.
    KEYS = ["price|costs?|thousand|roubles?", "walk(s|ed)?|a?round|keeps?", "laugh(s|ed)", "late|back|los(e|es|t)|money", "dream(s|t|ed)?|devil"]
    EXPLAINED = [
        ("He asks what the land costs. The answer is odd: a thousand roubles a day.", "roubles", "Russian money",
         "Land is sold by size, so a price for each day should worry him."),
        ("Walk around it in one day and it's yours. All of it.", "go round", "walk in a loop around",
         "There is no limit except his own legs, and that is the danger."),
        ("He says that's a huge piece of land for one day. The Chief laughs and says, take it all.", "tract", "a big area of land",
         "When the seller laughs at the deal, the buyer should think twice."),
        ("There's a catch. Be back where you started the same day, or you've paid for nothing.", "whence", "from where",
         "This rule is the trap. It turns a walk into a race."),
        ("He dreams that the Devil is laughing over a dead man. Then he sees who it is. It's him.", "horror-struck", "terrified",
         "The story is warning him, and he won't listen."),
    ]  # fmt: skip
    # The same, for the sample about web pages.
    TECH_HEARD = [
        "First the browser checks its cache.",
        "If you were there recently it goes straight to the site.",
        "Otherwise it asks the DNS resolver.",
        "And then it connects and gets the page.",
    ]
    TECH_KEYS = ["cache|saved", "recently|straight", "dns|resolver", "ip|number|servers?", "connects?|page"]
    TECH_EXPLAINED = [
        ("The browser checks its own notes before bothering anyone else.", "cache", "a store of saved things",
         "Looking at home is much faster than asking someone far away."),
        ("If you were just there, it remembers the way.", "recently", "a short time ago",
         "It saves asking the same question twice."),
        ("If it doesn't know the way, it asks something that does.", "resolver", "the thing that looks it up",
         "People remember names, but computers find each other by number."),
        ("That helper keeps asking around until it has the site's number.", "IP address", "the site's number on the internet",
         "No single server knows every address, so each one points to the next."),
        ("Now it knows where to go, so it goes and gets the page.", "connect", "open a line to",
         "It shows how much happens before you see anything."),
    ]
    TECH_MADE_UP = [
        ("So basically, the browser checks under a penguin!", ["🐧", "🔍"]),
        ("So basically, a giraffe remembers where you've been!", ["🦒", "💾"]),
        ("So basically, the browser asks an octopus for directions!", ["🐙", "🌐"]),
        ("So basically, a kangaroo hops from server to server!", ["🦘", "📍"]),
        ("So basically, a whale swims over with the page!", ["🐳", "📄"]),
    ]
    TAMIL = [
        "நிலத்தோட விலை என்னன்னு கேக்குறாரு. பதில் விசித்திரமா இருக்கு: ஒரு நாளுக்கு ஆயிரம் ரூபிள்.",
        "ஒரே நாள்ல சுத்தி நடந்தா போதும், அந்த நிலம் எல்லாம் உனக்குத்தான்.",
        "ஒரு நாளுக்கு அது ரொம்ப பெரிய நிலம்னு சொல்றாரு. Chief சிரிச்சுட்டு, எல்லாத்தையும் எடுத்துக்கோங்கறாரு.",
        "ஆனா ஒரு condition. அதே நாள்ல கிளம்பின இடத்துக்கே திரும்பி வரணும். இல்லன்னா காசு போச்சு.",
        "செத்துப்போன ஒருத்தர் முன்னாடி சாத்தான் சிரிக்குற மாதிரி கனவு. யாருன்னு பாத்தா, அது அவரேதான்.",
    ]
    MADE_UP = [
        ("And then the Chief asked for exact change!", {"place": "paper", "who": ["🧔", "🪙"], "sound": "CLINK!"}),
        ("And then Pahom rented a scooter!", {"place": "day", "who": ["🛵"], "sound": "VROOM!"}),
        ("And then the Chief sang a love song!", {"place": "burst", "who": ["🧔", "🎤"], "sound": "LA LA!"}),
        ("And then a ghost came!", {"art": "x"}),
        ("And then he dreamt about cheese!", {"place": "night", "who": ["🧀", "💤"], "sound": "ZZZ!"}),
    ]
    STRIP = [
        ("A man can keep all the land he walks around in a day.", "land2"),
        ("If he's late, he loses his money.", "land4"),
        ("Then he dreams that he's dead.", "land5"),
    ]

    def __init__(self, delay: float = 0.35):
        self._delay = delay
        self._tech = self._two = False

    async def close(self):
        pass

    async def _wait(self):
        await asyncio.sleep(self._delay)

    async def read_page(self, name, data, mime):
        raise SarvamError("key", "needs a Sarvam key")

    async def kind(self, lines):
        self._tech, self._two = lines == TECH, lines == STORY_TWO  # It can't hear, so it has to remember which sample is open.
        return await super().kind(lines)

    async def hear(self, wav, what, turn=0, names=None):
        await self._wait()
        lines = self.HEARD[what]
        if what == "tell" and (self._tech or self._two):
            lines = self.TECH_HEARD if self._tech else TWO_HEARD
        if self._tech and what == "fix":
            return "Because computers find each other by IP address, a number."
        return lines[turn] if turn < len(lines) else ""

    async def speak(self, text, language=ENGLISH, friend=False):
        raise SarvamError("key", "needs a Sarvam key")

    async def borrow(self, lines, sample, language=ENGLISH):
        raise SarvamError("key", "needs a Sarvam key")

    async def parts(self, lines, ideas=False):
        await self._wait()
        if lines not in (SAMPLE, STORY_TWO):
            raise SarvamError("key", "needs a Sarvam key")
        return SAMPLE_TITLE, sample_parts() if lines == SAMPLE else story_two()

    async def explain(self, line, passage, reader=None):
        await self._wait()
        text, word, means, _ = self._entry(line)
        return {"text": text, "word": word, "means": means}

    async def reason(self, line, passage, reader=None):
        await self._wait()
        return {"text": self._entry(line)[3], "word": "", "means": ""}

    def _entry(self, line):
        if line in STORY_TWO:
            return TWO_EXPLAINED[STORY_TWO.index(line)]
        return self.TECH_EXPLAINED[TECH.index(line)] if line in TECH else self.EXPLAINED[SAMPLE.index(line)]

    async def translate(self, text, language):
        await self._wait()
        if language != "ta-IN" or text not in [entry[0] for entry in self.EXPLAINED]:
            raise SarvamError("key", "needs a Sarvam key")
        return self.TAMIL[[entry[0] for entry in self.EXPLAINED].index(text)]

    async def right(self, said, part, page):
        return (await self.judge(said, {0: part}))[0] >= SURE

    async def judge(self, telling, parts, latest="", page=""):
        known = {part.text: key for part, key in zip(sample_parts(), self.KEYS, strict=True)}
        known |= {part.text: key for part, key in zip(tech_diagram()[1], self.TECH_KEYS, strict=True)}
        known |= {part.text: key for part, key in zip(story_two(), TWO_KEYS, strict=True)}
        return {
            i: 0.95 if re.search(rf"\b({known.get(part.text, '(?!)')})\b", telling.lower()) else 0.05
            for i, part in parts.items()
        }

    async def make_up(self, game, wanted):
        await self._wait()
        for i in wanted:
            line, scene = (TWO_MADE_UP if game.lines == STORY_TWO else self.MADE_UP)[i]
            if game.ideas:
                line, who = self.TECH_MADE_UP[i]
                scene = {"place": "burst", "who": who, "sound": "TA-DA!", "mood": "happy"}
            game.parts[i].wrong = {"line": line, "scene": scene if "art" in scene else scenes.clean(scene)}

    async def argue(self, game):
        await self._wait()
        if not game.ideas:
            riddle = (
                "The Chief made the offer, and he laughed. Pahom wanted all of it. "
                "So who is to blame here, the Chief or Pahom?"
            )
            return Quarrel(riddle, [riddle], riddle=True)
        line = "Why ask a phone book? In my day I shouted from my tree, and everyone heard me just fine!"
        return Quarrel(game.parts[2].text, [line])

    SLIPS = {
        "The land cost a thousand roubles a day.": ("The land cost two goats a day", ["🐐"]),
        "Pahom could keep all the land he walked around in one day.": ("Pahom could keep all the land he painted in one day", ["🎨"]),
        "The Chief laughed and said it would all be his.": ("The Chief cried and said it was all too much", ["🧔", "😭"]),
        "If Pahom wasn't back the same day, he would lose his money.": ("If Pahom was late, he would get a free horse", ["🐴"]),
        "Pahom dreamt that the Devil laughed over his dead body.": ("Pahom dreamt that the Devil baked him a cake", ["😈", "🎂"]),
    }

    async def slip(self, game, i, when, before=""):
        await self._wait()
        line, who = self.SLIPS.get(game.parts[i].text) or ("A penguin did the whole thing", ["🐧"])
        game.parts[i].wrong = {"line": remembered(line, when, game.reader), "scene": scenes.clean({"place": "burst", "who": who})}

    async def answer(self, quarrel, said, reader=None):
        await self._wait()
        quarrel.tries += 1
        if quarrel.riddle:
            chief = "chief" in said.lower()
            drawn = scenes.clean({"place": "burst", "who": ["👻", "🧔" if chief else "👨‍🌾"], "mood": "happy"})
            cap = "The Chief set a trap." if chief else "Pahom wanted too much."
            return quarrel.end("won", "Hmm! I'd have blamed the moon. But the king has spoken.", {**drawn, "cap": cap})
        if re.search(r"\b(ip|number|address|far|find|know|because|servers?)\b", said.lower()):
            drawn = scenes.clean({"place": "burst", "who": ["👻", "📖"], "mood": "happy"})
            line = "Fine. Nobody across the sea ever did shout back. Keep your phone book."
            quarrel.end("won", line, {**drawn, "cap": "Computers need an address."})
        elif quarrel.tries > 1:
            quarrel.end("draw", DRAW, ended("Nobody won. Yet.", "tense"))
        else:
            quarrel.lines.append("That's not a reason! How would the browser find the site without asking?")

    async def strip(self, said):
        await self._wait()
        return [{"caption": caption, "scene": {"art": art}} for caption, art in self.STRIP]
