"""Diagrams, for pieces that explain how something works. Drawn by static/charts.js, one box for each part of the telling."""

import re

from .asking import _DATA, _example, _items, _shape, _text
from .game import Part

FEWEST, MOST = 3, 5

# Asked of the judge about the whole passage. The surest one wins, if any is sure enough.
KINDS = {
    "steps": "Does this mainly explain how something works or is done, as steps that happen one after another?",
    "loop": "Does this mainly describe a cycle that goes round and round, where the last step leads back to the first?",
    "versus": "Is this mainly a comparison of exactly two things, saying how they differ?",
    "parts": "Does this mainly describe what one thing is made of, going through its parts, layers or types?",
    "bars": "Does this mainly compare amounts, giving a number for each of three or more things?",
}
SURE_KIND = 0.8  # An essay about sleep looks a bit like steps, but it makes a better comic.

_ABOUT = f"""Someone just read a piece that explains something. They will explain it to a friend, who draws it as a
diagram while they talk. Give 3 to 5 boxes, true to the passage. Add nothing that isn't in it.
"title": what the diagram shows, at most 5 words. For each box in "boxes" give:
"text": what the box says, as a full plain English sentence of 6 to 14 words that makes sense on its own.
"gist": the same point the way a friend would say it, as a sentence of 4 to 8 words, with no numbers or extra details.
"ask": a short question whose answer is that sentence, without giving the answer away.
"icon": one single emoji for it.
Labels are printed small, so use the fewest words that make sense, and keep technical names as the passage has them. {_DATA}"""

_ROUND = '''"label": the box's words, at most 5 words.'''
PROMPTS = {
    "steps": f"""{_ABOUT}
The diagram is a flowchart, so give the steps in the order they happen.
{_ROUND}
"exit": usually empty. Only if the passage says this step is a check with two outcomes, make the label a yes-or-no question
of at most 4 words, and put here, in at most 4 words, what happens on the outcome that does NOT lead to the next box.
"when": the answer that leads to "exit": "yes" or "no". Empty if there is no exit.""",
    "loop": f"""{_ABOUT}
The diagram is a loop, so give the steps in order. An arrow already leads from the last one back to the first, so never
add a box for starting again or taking the next one.
{_ROUND}""",
    "parts": f"""{_ABOUT}
The diagram shows one thing and its parts. "whole": the name of the thing, at most 2 words.
{_ROUND} Say what the part does, not only its name.""",
    "versus": f"""{_ABOUT}
The diagram compares two things side by side. "a" and "b": their names, at most 2 words each.
Each box is one difference, and its "text" names both things.
"label": what is being compared, 1 or 2 words. "left": how a does it, at most 4 words.
"right": how b does it, at most 4 words. Both sides answer the same question, such as minutes against hours, and each is true
of its own side only. Skip anything the two have in common, and anything the passage says about only one of them.""",
    "bars": f"""{_ABOUT}
The diagram is a bar chart, so give the amounts the passage compares, all measured in the same unit.
"label": what is being measured, at most 4 words. "value": its number exactly as the passage writes it, digits only.
"unit": what goes after the number, such as "%" or "ms". Empty if there is none.""",
}

_BOX = {
    "text": {"type": "string", "minLength": 12},
    "gist": str,
    "ask": str,
    "icon": str,
    "label": {"type": "string", "minLength": 2},
}
_MORE = {
    "steps": {"exit": str, "when": {"type": "string", "enum": ["", "yes", "no"]}},
    "versus": {"left": {"type": "string", "minLength": 1}, "right": {"type": "string", "minLength": 1}},
    "bars": {"value": {"type": "string", "minLength": 1}, "unit": str},
}
_TOP = {"parts": {"whole": str}, "versus": {"a": str, "b": str}}
SHAPES = {
    kind: _shape(
        title=str,
        **_TOP.get(kind, {}),
        boxes={"type": "array", "minItems": FEWEST, "maxItems": MOST, "items": _shape(**_BOX, **_MORE.get(kind, {}))},
    )
    for kind in KINDS
}


def _box(text: str, gist: str, ask: str, icon: str, label: str, **more) -> dict:
    return {"text": text, "gist": gist, "ask": ask, "icon": icon, "label": label, **more}


EXAMPLES = {
    "steps": _example(
        "<passage>At the counter the clerk first weighs your parcel. If it is over two kilos you are sent away to split it. "
        "Otherwise you pay, and the clerk stamps it. A van then takes it to the depot.</passage>",
        title="Posting a parcel",
        boxes=[
            _box("The clerk weighs the parcel first.", "The clerk weighs it first.",
                 "What does the clerk do first?", "⚖️", "Weigh it", exit="", when=""),
            _box("A parcel over two kilos has to be split up.", "If it's too heavy you split it.",
                 "What if the parcel is too big?", "📦", "Over two kilos?",
                 exit="Split it up", when="yes"),
            _box("You pay and the clerk stamps the parcel.", "You pay and get a stamp.",
                 "What happens at the counter next?", "💰", "Pay, get a stamp",
                 exit="", when=""),
            _box("A van takes the parcel to the depot.", "A van takes it away.",
                 "Where does the parcel go?", "🚚", "Van to the depot", exit="", when=""),
        ],
    ),
    "loop": _example(
        "<passage>The sun warms the sea and water rises as vapour. High up it cools into clouds. The clouds rain on the hills, "
        "and rivers carry the water back to the sea.</passage>",
        title="Where rain comes from",
        boxes=[
            _box("The sun turns sea water into vapour.", "The sun lifts water from the sea.",
                 "What does the sun do?", "☀️", "Sun lifts water"),
            _box("The vapour cools into clouds high up.", "It turns into clouds.",
                 "What does the vapour become?", "☁️", "Clouds form"),
            _box("The clouds rain on the hills.", "It rains on the hills.",
                 "Where does the water fall?", "🌧️", "Rain on hills"),
            _box("Rivers carry the water back to the sea.", "Rivers take it back to the sea.",
                 "How does the water get back?", "🏞️", "Rivers run back"),
        ],
    ),
    "parts": _example(
        "<passage>A bicycle is simple. The frame holds everything together. The chain carries your push to the back wheel. "
        "The brakes grip the rims.</passage>",
        title="What's in a bicycle",
        whole="Bicycle",
        boxes=[
            _box("The frame holds the bicycle together.", "The frame holds it all together.",
                 "What holds it together?", "🚲", "Frame holds it"),
            _box("The chain carries your push to the back wheel.", "The chain turns the back wheel.",
                 "How does your push get to the wheel?", "⛓️",
                 "Chain moves the wheel"),
            _box("The brakes grip the rims to stop the wheels.", "The brakes stop the wheels.",
                 "How does it stop?", "🛑", "Brakes grip the rims"),
        ],
    ),
    "versus": _example(
        "<passage>Frogs have damp, smooth skin and leap about. Toads have dry, bumpy skin and mostly walk. "
        "Frogs lay their eggs in clumps, while toads lay theirs in long strings.</passage>",
        title="Frog or toad?",
        a="Frogs",
        b="Toads",
        boxes=[
            _box("Frogs have damp skin, while toads have dry, bumpy skin.", "Toads have drier skin than frogs.",
                 "How is their skin different?", "🐸", "Skin",
                 left="Damp and smooth", right="Dry and bumpy"),
            _box("Frogs leap about, while toads mostly walk.", "Frogs jump but toads walk.",
                 "How do they get around?", "🦵", "Moving",
                 left="Leap", right="Walk"),
            _box("Frogs lay eggs in clumps, toads lay them in strings.", "Their eggs look different.",
                 "How do their eggs differ?", "🥚",
                 "Eggs",
                 left="In clumps", right="In long strings"),
        ],
    ),
    "bars": _example(
        "<passage>We asked the village about fruit. Mango won with 40 votes, banana got 25 and guava only 10.</passage>",
        title="The village fruit vote",
        boxes=[
            _box("Mango won with 40 votes.", "Most people picked mango.",
                 "Which fruit won?", "🥭", "Mango", value="40", unit="votes"),
            _box("Banana came second with 25 votes.", "Banana was the second favourite.",
                 "Which fruit came second?", "🍌", "Banana", value="25", unit="votes"),
            _box("Guava came last with 10 votes.", "Hardly anyone picked guava.",
                 "Which fruit came last?", "🍐", "Guava", value="10", unit="votes"),
        ],
    ),
}  # fmt: skip


def pick(sure: dict[str, float]) -> str:
    """The kind of diagram that suits a passage, or nothing if a comic would be better."""
    if sure.get("loop", 0) >= SURE_KIND:
        return "loop"  # Every loop is steps too, so the closer fit goes first.
    best = max(KINDS, key=lambda kind: sure.get(kind, 0))
    return best if sure.get(best, 0) >= SURE_KIND else ""


_AGAIN = re.compile(
    r"\b(again|repeats?|forever|for ever|endlessly|next task|next one|starts? over|goes back|go back"
    r"|back to the (start|beginning|first|top))\b"
)


def _numbers(passage: str) -> set[float]:
    return {float(found.replace(",", "")) for found in re.findall(r"\d[\d,]*(?:\.\d+)?", passage)}


def read(kind: str, answer: dict, passage: str) -> list[tuple[dict, dict]]:
    """The boxes worth drawing, each with what the model said about it. Bars whose number isn't in the passage are dropped."""
    found = []
    for item in _items(answer, "boxes")[:MOST]:
        node = {"label": _text(item.get("label"), 48), "icon": _text(item.get("icon"), 12)}
        if not node["label"] or not _text(item.get("text"), 160):
            continue
        if kind == "steps" and (way := _text(item.get("exit"), 40)) and item.get("when") in ("yes", "no"):
            node |= {"label": node["label"].rstrip(".?! ") + "?", "exit": way, "when": item["when"]}
        elif kind == "versus":
            node |= {"left": _text(item.get("left"), 40), "right": _text(item.get("right"), 40)}
            if not node["left"] or not node["right"]:
                continue
        elif kind == "bars":
            digits = re.sub(r"[^\d.]", "", _text(item.get("value"), 20)).strip(".")
            if not re.fullmatch(r"\d+(\.\d+)?", digits) or float(digits) not in _numbers(passage):
                continue
            unit = _text(item.get("unit"), 8)
            node |= {"value": float(digits), "shown": f"{digits}{'' if unit[:1] == '%' else ' '}{unit}".strip()}
        found.append((node, item))
    # The arrow already goes back to the start, so a last box that says so would be the first step twice.
    if kind == "loop" and len(found) > FEWEST and _AGAIN.search(found[-1][1]["text"].lower()):
        found.pop()
    return found


def frame(kind: str, title: str, answer: dict, nodes: list[dict]) -> dict | None:
    """What the reader sees before they say anything: the shape of the diagram, with every box blank."""
    chart = {"type": kind, "title": title, "kinds": ["choice" if "exit" in node else "step" for node in nodes]}
    for name in _TOP.get(kind, {}):
        chart[name] = _text(answer.get(name), 24)
        if not chart[name] or chart[name].lower() == name:  # Sometimes it names b "b".
            return None
    return chart


def forks(nodes: list[dict]) -> dict[str, str]:
    """Questions for the judge, because the model often mixes up which answer leads where."""
    return {
        f"{i}.{way}": f'If the answer to "{node["label"]}" is {way}, does this happen: "{node["exit"]}"?'
        for i, node in enumerate(nodes)
        if "exit" in node
        for way in ("yes", "no")
    }


def sides(answer: dict, nodes: list[dict]) -> dict[str, str]:
    """Questions for the judge, because the model sometimes puts what is true of one thing under the other."""
    return {
        f"{i}.{side}": f'Does "{node[side]}" ({node["label"]}) describe {_text(answer.get(one), 24)}, '
        f"rather than {_text(answer.get(other), 24)}?"
        for i, node in enumerate(nodes)
        for side, one, other in (("left", "a", "b"), ("right", "b", "a"))
    }


def part(node: dict, item: dict, scene: dict, chart: dict) -> Part:
    text = _text(item["text"], 160)
    if chart["type"] == "versus":
        both = f"{chart['a']}: {node['left']}. {chart['b']}: {node['right']}"
        asked = f"{node['label']}: how do {chart['a']} and {chart['b']} differ?"
        shown = {**scene, "cap": both if len(both) < 46 else node["label"], "node": node}
        return Part(both, shown, asked, gist=_text(item.get("gist"), 100) or text)
    words = text if len(text) < 46 else node["label"]
    return Part(text, {**scene, "cap": words, "node": node}, _text(item.get("ask"), 160) or "What goes here?",
                gist=_text(item.get("gist"), 100))  # fmt: skip
