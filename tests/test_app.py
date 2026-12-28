import io
import json
import wave

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app import links
from app.brain import SAMPLE, SPARE, Brain, DemoBrain, sample_parts
from app.budget import Budget, SpentError, visitor_from
from app.clubs import Clubs
from app.game import Game, Part, Quarrel
from app.main import create_app
from app.sarvam import SarvamError


def wav(seconds=1.0, rate=16000) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(b"\0\0" * int(rate * seconds))
    return out.getvalue()


def pdf(pages: int) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(200, 200)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


STORY = "The cook dropped the salt. Everyone in the kitchen went very quiet. " * 4


class LiveBrain(DemoBrain):
    """Acts like the real one for any passage."""

    demo = False

    def __init__(self):
        super().__init__(delay=0)
        self.read = []

    async def kind(self, lines):
        return "The big idea" in lines[0], " war " in lines[0], ""

    async def parts(self, lines, ideas=False):
        if lines == SAMPLE:
            return await super().parts(lines)
        return "Salt", sample_parts()[:3]

    async def argue(self, game):
        return Quarrel("Salt matters.", ["Salt? I haven't eaten in 900 years!"])

    async def read_page(self, name, data, mime, pages=1):
        self.read.append((name, mime))
        return "# Page\n\n" + STORY

    async def speak(self, text, language="en-IN", friend=False):
        return f"{language}|{friend}|{text}".encode()


@pytest.fixture
def live():
    brain = LiveBrain()
    with TestClient(create_app(brain, Clubs(), Budget())) as client:
        client.brain = brain
        yield client


@pytest.fixture
def demo():
    with TestClient(create_app(DemoBrain(delay=0), Clubs(), Budget())) as client:
        yield client


def start(client):
    return client.post("/api/passages", data={"sample": "story"}).json()


def tell(client, game, text, where="tell"):
    return client.post(f"/api/passages/{game['id']}/{where}", data={"text": text}).json()


def test_a_whole_game_out_loud(demo):
    game = start(demo)
    assert game["count"] == 5 and len(game["lines"]) == 5
    drawn = []
    for _ in range(4):
        said = demo.post(f"/api/passages/{game['id']}/tell", files={"clip": ("a.wav", wav(), "audio/wav")}).json()
        drawn += [panel["part"] for panel in said["panels"]]
    assert drawn == [0, 1, 2, 4]
    gaps = demo.post(f"/api/passages/{game['id']}/finish").json()["gaps"]
    assert [gap["part"] for gap in gaps] == [3] and "ghost" in gaps[0]["line"]
    fixed = demo.post(f"/api/passages/{game['id']}/fix/3", files={"clip": ("a.wav", wav(), "audio/wav")}).json()
    assert fixed["right"] and fixed["scene"] == {"art": "land4"}
    page = demo.post(f"/api/passages/{game['id']}/done").json()
    assert page["points"] == 45 and len(page["panels"]) == 5
    assert None not in page["panels"]


def test_a_wrong_fix_earns_nothing_but_the_page_is_whole(demo):
    game = start(demo)
    tell(demo, game, "It costs a thousand roubles")
    assert len(demo.post(f"/api/passages/{game['id']}/finish").json()["gaps"]) == 2
    assert tell(demo, game, "It was a dragon", "fix/1") == {"said": "It was a dragon", "right": False, "scene": None}
    assert "walked around" in demo.post(f"/api/passages/{game['id']}/reveal/1").json()["text"]
    page = demo.post(f"/api/passages/{game['id']}/done").json()
    assert page["points"] == 10 and None not in page["panels"]


def test_the_answers_are_not_sent_early(demo):
    game = start(demo)
    assert "parts" not in game
    assert demo.post(f"/api/passages/{game['id']}/reveal/3").status_code == 404
    assert demo.post(f"/api/passages/{game['id']}/finish").status_code == 409


def test_the_passage_is_dropped_when_the_page_is_done(demo):
    game = start(demo)
    tell(demo, game, "It costs a thousand roubles")
    demo.post(f"/api/passages/{game['id']}/done")
    assert demo.post(f"/api/passages/{game['id']}/explain", json={"line": 0}).status_code == 404


def test_explain_why_and_another_language(demo):
    game = start(demo)
    ask = lambda **what: demo.post(f"/api/passages/{game['id']}/explain", json={"line": 3, **what})
    assert ask().json()["word"] == "whence"
    assert "race" in ask(how="why").json()["text"]
    assert "காசு" in ask(language="ta-IN").json()["text"]
    assert ask(language="hi-IN").json()["stage"] == "key"
    assert ask(language="fr-FR").status_code == 422


def test_say_only_reads_what_is_in_the_game(live):
    game = start(live)
    say = lambda **what: live.post(f"/api/passages/{game['id']}/say", json=what)
    assert say(line=2).content.decode().endswith("said he.")
    assert say(line=3, how="simple", language="ta-IN").content.decode().startswith("ta-IN|True|ஆனா")
    assert say(line=99).status_code == 404
    assert say(part=3).status_code == 404
    tell(live, game, "price, walked, laughed, dream")
    live.post(f"/api/passages/{game['id']}/finish")
    assert say(part=3).content == b"en-IN|True|And then a ghost came!"


def test_a_photo_a_text_file_and_pasted_text(live):
    jpg = live.post("/api/passages", files={"file": ("x.exe", b"\xff\xd8\xff" + b"0" * 50, "text/plain")})
    assert jpg.json()["count"] == 3
    assert live.brain.read == [("page.jpg", "image/jpeg")]
    assert live.post("/api/passages", files={"file": ("a.txt", STORY.encode())}).json()["title"] == "Salt"
    assert live.post("/api/passages", data={"text": STORY}).json()["count"] == 3


def test_passages_only_never_whole_books(live):
    send = lambda data: live.post("/api/passages", files={"file": ("a.pdf", data)})
    assert send(pdf(2)).status_code == 200
    assert send(pdf(3)).status_code == 413
    assert send(b"%PDF-1.4 not really").status_code == 415
    assert send(b"\x00\xff\xfe\x81").status_code == 415
    long = live.post("/api/passages", data={"text": STORY * 60}).json()
    assert long["trimmed"] and sum(len(line.split()) for line in long["lines"]) <= 700
    assert live.post("/api/passages", data={"text": "Too short."}).status_code == 422


def test_bad_recordings_are_refused(live):
    game = start(live)
    send = lambda data: live.post(f"/api/passages/{game['id']}/tell", files={"clip": ("a.wav", data)}).status_code
    assert send(b"nope") == 415
    assert send(wav(rate=8000)) == 415
    assert send(wav(31)) == 413


def test_demo_says_it_needs_a_key(demo):
    reply = demo.post("/api/passages", data={"text": STORY})
    assert reply.status_code == 502 and "Sarvam key" in reply.json()["detail"]


def test_the_day_stops_when_its_credits_are_spent(tmp_path):
    budget = Budget(tmp_path / "budget.db", daily=1, each=5)
    with TestClient(create_app(DemoBrain(delay=0), Clubs(), budget)) as client:
        game = start(client)
        explain = lambda line: client.post(f"/api/passages/{game['id']}/explain", json={"line": line})
        assert explain(0).status_code == 200
        budget.spend(1)
        assert explain(0).status_code == 200  # Remembered, so it costs nothing.
        assert explain(1).status_code == 429
        assert "tomorrow" in explain(1).json()["detail"]
        assert client.get("/").status_code == 200
    assert Budget(tmp_path / "budget.db", daily=1).used == 1  # A restart doesn't hand out a fresh day.


def test_one_visitor_cannot_spend_everyone_elses_credits(monkeypatch):
    monkeypatch.setenv("VISITOR_HEADER", "X-Real-IP")
    budget = Budget(daily=100, each=1)

    class Pricey(DemoBrain):
        async def explain(self, line, context, reader=None):
            budget.spend(1)
            return await super().explain(line, context, reader)

    with TestClient(create_app(Pricey(delay=0), Clubs(), budget)) as client:
        game = start(client)

        def explain(line, address):
            ask, headers = {"line": line}, {"X-Real-IP": address}
            return client.post(f"/api/passages/{game['id']}/explain", json=ask, headers=headers).status_code

        assert explain(0, "203.0.113.7") == 200
        assert explain(1, "203.0.113.7") == 429
        assert explain(1, "203.0.113.8") == 200
        assert budget.used == 2


def test_a_new_day_starts_at_midnight_in_india(monkeypatch):
    budget = Budget(daily=1)
    monkeypatch.setattr("app.budget.time.time", lambda: 1798223340)  # 23:59 in India on 25 December.
    budget.spend(1)
    with pytest.raises(SpentError):
        budget.check()
    monkeypatch.setattr("app.budget.time.time", lambda: 1798223460)
    budget.check()


def test_visitors_are_told_apart_by_their_connection():
    assert visitor_from("2401:4900:1:2:aaaa::1") == visitor_from("2401:4900:1:2:bbbb::9") != visitor_from("2401:4900:1:3::1")
    assert visitor_from("::ffff:203.0.113.7") == visitor_from("203.0.113.7") == "203.0.113.7"
    assert visitor_from("nonsense") == "unknown"


def test_a_huge_upload_is_refused_before_it_is_read(demo):
    assert demo.post("/api/today", content=b"x", headers={"Content-Length": "90000000"}).status_code == 413


def test_a_club_makes_an_issue(demo):
    mine = demo.post("/api/clubs", json={"club": "Night owls", "name": "Meena"}).json()
    code, me = mine["code"], {"X-Member": mine["member"]}
    friend = {"X-Member": demo.post(f"/api/clubs/{code.lower()}/join", json={"name": "Arjun"}).json()["member"]}
    assert demo.post(f"/api/clubs/{code}/join", json={"name": "arjun"}).status_code == 409

    def page(who, text):
        game = start(demo)
        tell(demo, game, text)
        demo.post(f"/api/passages/{game['id']}/done")
        return demo.post("/api/club/pages", json={"id": game["id"]}, headers=who).json(), game

    view, game = page(me, "It costs a thousand roubles")
    assert (view["pages"], view["goal"], view["points"], view["issue"]) == (1, 8, 10, None)
    again = demo.post("/api/club/pages", json={"id": game["id"]}, headers=me).json()
    assert again["pages"] == 1

    seen = demo.get("/api/club", headers=friend).json()["members"][0]["latest"]
    assert seen["locked"] and seen["said"] == "" and seen["scene"] is None
    page(friend, "The Chief laughed")
    assert demo.get("/api/club", headers=friend).json()["members"][0]["latest"]["said"] == "It costs a thousand roubles"

    for _ in range(6):
        view, _ = page(me, "He walked around it")
    assert len(view["issue"]) == 8
    assert demo.get("/api/club", headers={"X-Member": "made-up"}).status_code == 409


def test_today_makes_a_strip_once_a_day(demo):
    member = {"X-Member": demo.post("/api/clubs", json={"club": "", "name": "Me"}).json()["member"]}
    clip = ("clips", ("a.wav", wav(), "audio/wav"))
    strip = demo.post("/api/today", files=[clip, clip]).json()
    assert len(strip["strip"]) == 3
    assert demo.post("/api/club/pages", json={"id": strip["id"]}, headers=member).json()["points"] == 10
    second = demo.post("/api/today", data={"text": "I read about a greedy farmer"}).json()
    assert demo.post("/api/club/pages", json={"id": second["id"]}, headers=member).status_code == 409
    assert demo.post("/api/today", files=[clip] * 5).status_code == 413
    assert demo.post("/api/today", data={"text": "land"}).status_code == 422


IDEA = "The big idea here is that salt makes everything taste like more of itself. " * 4


def idea(client, text=IDEA):
    game = client.post("/api/passages", data={"text": text}).json()
    tell(client, game, "It costs a thousand roubles")
    return game


def test_ideas_end_in_an_argument(live, monkeypatch):
    async def answer(quarrel, said, reader):
        quarrel.tries += 1
        if "because" in said:
            quarrel.end("won", "Fine. You win.", {"cap": "Salt wakes food up."})
        else:
            quarrel.lines.append("Give me a reason.")

    monkeypatch.setattr(live.brain, "answer", answer)
    game = idea(live)
    assert game["ideas"] and game["argues"]
    at = f"/api/passages/{game['id']}"
    assert live.post(f"{at}/answer", data={"text": "hi"}).status_code == 404  # He hasn't said anything yet.
    first = live.post(f"{at}/argue").json()
    assert first["turn"] == 0 and not first["ended"] and live.post(f"{at}/argue").json() == first
    assert live.post(f"{at}/say", json={"argue": 0}).text == f"en-IN|True|{first['line']}"
    assert live.post(f"{at}/say", json={"argue": 1}).status_code == 404
    assert tell(live, game, "", "answer")["turn"] == 0  # Silence isn't a try.
    assert tell(live, game, "no", "answer")["line"] == "Give me a reason."
    assert tell(live, game, "because it does", "answer")["ended"] == "won"
    assert live.post(f"{at}/answer", data={"text": "again"}).status_code == 404
    page = live.post(f"{at}/done").json()
    assert len(page["panels"]) == game["count"] + 1 and page["ended"] == "won"
    assert page["points"] == 20 and "because it does" in page["said"]


def test_giving_in_to_betaal_earns_nothing(live):
    game = idea(live)
    live.post(f"/api/passages/{game['id']}/argue")
    assert live.post(f"/api/passages/{game['id']}/concede").json()["ended"] == "lost"
    assert live.post(f"/api/passages/{game['id']}/done").json()["points"] == 10


def test_serious_things_get_no_jokes(live):
    game = idea(live, IDEA.replace("salt", "war"))
    assert not game["argues"]
    assert live.post(f"/api/passages/{game['id']}/finish").json() == {"gaps": []}
    assert live.post(f"/api/passages/{game['id']}/argue").status_code == 404


def test_a_story_ends_with_a_riddle(demo):
    game = demo.post("/api/passages", data={"sample": "story"}).json()
    at = f"/api/passages/{game['id']}"
    riddle = demo.post(f"{at}/argue").json()
    assert not game["ideas"] and game["argues"] and riddle["riddle"] and riddle["line"].endswith("?")
    solved = demo.post(f"{at}/answer", data={"text": "the Chief, he laughed at him"}).json()
    page = demo.post(f"{at}/done").json()
    assert solved["ended"] == page["ended"] == "won" and page["riddle"] and page["panels"][-1]["cap"] == "The Chief set a trap."


def test_keeping_quiet_about_a_riddle(demo):
    game = demo.post("/api/passages", data={"sample": "story"}).json()
    demo.post(f"/api/passages/{game['id']}/argue")
    quiet = demo.post(f"/api/passages/{game['id']}/concede").json()
    assert quiet["ended"] == "lost" and "head" in quiet["line"]


async def test_any_opinion_answers_a_riddle_but_a_shrug_does_not():
    class Judge(Arguer):
        async def decide(self, state, questions):
            return {"opinion": 0.1 if "dunno" in state else 0.9}

        async def chat(self, system, user, schema, example, backup=False):
            return '{"line": "The thief\'s mother? I would have said the moon.", "short": "His mother stole it.", "who": "👵"}'

    riddle = Quarrel("Who is the thief?", ["Who is the thief?"], riddle=True)
    brain = Brain(Judge(0.9))
    await brain.answer(riddle, "dunno")
    assert not riddle.ended and riddle.lines[-1].startswith("Well?")
    await brain.answer(riddle, "his mother")
    assert riddle.ended == "won" and riddle.scene["cap"] == "His mother stole it."
    shrug = Quarrel("Who is the thief?", ["Who is the thief?"], riddle=True, tries=1)
    await brain.answer(shrug, "dunno")
    assert shrug.ended == "draw"


@pytest.mark.parametrize("line, short", [
    ("Blame whoever started it, eh? I'd have blamed the cushion. It just sat there!", "The baby started it."),
    ("We need to parse the user's request carefully. The user gave a JSON-like structure.", ","),
])
async def test_he_never_repeats_the_example_or_reads_out_notes(line, short):
    class Stuck(Arguer):
        async def decide(self, state, questions):
            return {"opinion": 0.9}

        async def chat(self, system, user, schema, example, backup=False):
            return json.dumps({"line": line, "short": short, "who": "👶"})

    riddle = Quarrel("Who is braver, Alice or the Rabbit?", ["Who is braver, Alice or the Rabbit?"], riddle=True)
    await Brain(Stuck(0.9)).answer(riddle, "Alice")
    assert riddle.ended == "won" and riddle.lines[-1] == "Aha! The king has spoken!"
    assert riddle.scene["cap"] == "The king has spoken!"


@pytest.mark.parametrize("riddle", ["", "Who won? And why did he?", "So who played God here, Alice or the Rabbit?"])
async def test_a_bad_riddle_is_swapped_for_a_spare_one(riddle):
    class Stuck(Arguer):
        async def chat(self, system, user, schema, example, backup=False):
            return json.dumps({"riddle": riddle})

    game = Game("Alice", ["Alice was bored.", "She followed the Rabbit down a hole."], [])
    assert (await Brain(Stuck(0.9)).argue(game)).lines == [SPARE]


CACHE = "First the browser looks in its cache. If the page is there, it opens at once. If not, it asks the server."


def boxes(*more):
    named = [{"text": f"This is a full step {i}.", "ask": "?", "icon": "📦", "label": f"Step {i}"} for i in range(len(more))]
    return [{**box, **extra} for box, extra in zip(named, more, strict=True)]


class Drawer:
    """Answers with one diagram. Says every fork's answer is yes, and that only `swapped` is on the wrong side."""

    def __init__(self, swapped=(), **answer):
        self.swapped = swapped
        self.answer = json.dumps({"title": "T", **answer})

    async def chat(self, system, user, schema, example, backup=False):
        return self.answer

    async def decide(self, state, questions):
        right = ("yes", "left", "right")
        return {key: 0.9 if key.endswith(right) and key not in self.swapped else 0.1 for key in questions}


async def test_a_flowchart_has_its_arrows_checked():
    steps = boxes({}, {"label": "In the cache", "exit": "Open it", "when": "no"}, {"exit": "", "when": ""})
    chart, parts = await Brain(Drawer(boxes=steps)).diagram([CACHE], "steps")
    assert chart["kinds"] == ["step", "choice", "step"] and "Open it" not in str(chart)
    assert parts[1].scene["node"] == {"label": "In the cache?", "icon": "📦", "exit": "Open it", "when": "yes"}


async def test_a_bar_must_have_a_number_from_the_passage():
    passage = ["Go had 1,200 fans, Rust had 450 and C had 12.5 on a bad day."]
    good = boxes({"value": "1,200", "unit": "fans"}, {"value": "450", "unit": "fans"}, {"value": "12.5", "unit": "%"})
    _, parts = await Brain(Drawer(boxes=good)).diagram(passage, "bars")
    assert [part.scene["node"]["shown"] for part in parts] == ["1200 fans", "450 fans", "12.5%"]
    assert await Brain(Drawer(boxes=[*good[:2], {**good[2], "value": "99"}])).diagram(passage, "bars") is None


async def test_a_comparison_needs_two_names_and_both_sides():
    rows = boxes(*[{"left": "Slow", "right": "Fast"}] * 3)
    chart, parts = await Brain(Drawer(a="TCP", b="UDP", boxes=rows)).diagram([CACHE], "versus")
    assert (chart["a"], chart["b"]) == ("TCP", "UDP") and parts[0].text == "TCP: Slow. UDP: Fast"
    for nameless in ("", "b"):
        assert await Brain(Drawer(a="TCP", b=nameless, boxes=rows)).diagram([CACHE], "versus") is None


async def test_a_fact_on_the_wrong_side_of_a_comparison_is_dropped():
    rows = boxes(*[{"left": f"Slow {i}", "right": "Fast"} for i in range(4)])
    _, parts = await Brain(Drawer(a="TCP", b="UDP", boxes=rows, swapped=("1.right",))).diagram([CACHE], "versus")
    assert [part.scene["node"]["left"] for part in parts] == ["Slow 0", "Slow 2", "Slow 3"]
    assert await Brain(Drawer(a="TCP", b="UDP", boxes=rows, swapped=("1.right", "2.left"))).diagram([CACHE], "versus") is None


async def test_a_loop_does_not_repeat_its_first_step():
    steps = boxes({}, {}, {}, {"text": "Then it goes back and takes the next one."})
    chart, _ = await Brain(Drawer(boxes=steps)).diagram([CACHE], "loop")
    assert len(chart["kinds"]) == 3


def test_the_tech_sample_works_out_loud_with_no_key(demo):
    game = demo.post("/api/passages", data={"sample": "tech"}).json()
    at, clip = f"/api/passages/{game['id']}", {"clip": ("a.wav", wav(), "audio/wav")}
    assert game["argues"] and game["chart"]["kinds"][1] == "choice" and game["count"] == 5
    drawn = [panel["part"] for _ in range(4) for panel in demo.post(f"{at}/tell", files=clip).json()["panels"]]
    assert sorted(drawn) == [0, 1, 2, 4]
    assert [gap["part"] for gap in demo.post(f"{at}/finish").json()["gaps"]] == [3]
    assert not demo.post(f"{at}/argue").json()["ended"]
    assert demo.post(f"{at}/answer", files=clip).json()["ended"] == "won"
    assert all(demo.post(f"{at}/explain", json={"line": i}).json()["text"] for i in range(5))
    assert len(demo.post(f"{at}/done").json()["panels"]) == 6


def test_the_argument_shows_what_it_is_about(demo):
    game = demo.post("/api/passages", data={"sample": "tech"}).json()
    scene = demo.post(f"/api/passages/{game['id']}/argue").json()["scene"]
    assert scene["node"]["label"] == "Ask the DNS resolver"


def test_a_diagram_falls_back_to_a_comic(live, monkeypatch):
    async def kind(lines):
        return True, False, "steps"

    async def diagram(lines, kind):
        return None if "salt" in lines[0] else ({"type": kind, "title": "Tea", "kinds": ["step"] * 3}, sample_parts()[:3])

    monkeypatch.setattr(live.brain, "kind", kind)
    monkeypatch.setattr(live.brain, "diagram", diagram)
    assert idea(live)["chart"] is None
    game = idea(live, IDEA.replace("salt", "tea"))
    assert game["title"] == "Tea" and game["chart"]["type"] == "steps"
    assert live.post(f"/api/passages/{game['id']}/done").json()["chart"] == game["chart"]


class Arguer:
    def __init__(self, sure):
        self.sure = sure

    async def translate(self, text, source, target):
        return text

    async def decide(self, state, questions):
        return dict.fromkeys(questions, self.sure)

    async def chat(self, system, user, schema, example, backup=False):
        return '{"line": "Oh, all right then, have it your way.", "short": "Salt wakes food up.", "who": "🧂"}'


async def test_a_reason_wins_and_two_tries_without_one_is_a_draw():
    won, drawn = Quarrel("p", ["l"]), Quarrel("p", ["l"])
    await Brain(Arguer(0.9)).answer(won, "it wakes the food up")
    assert won.ended == "won" and won.scene["who"] == ["👻", "🧂"] and won.scene["cap"] == "Salt wakes food up."
    await Brain(Arguer(0.1)).answer(drawn, "no")
    assert not drawn.ended
    await Brain(Arguer(0.1)).answer(drawn, "still no")
    assert drawn.ended == "draw"


async def test_betaal_never_says_the_models_field_names():
    class Leaky(Arguer):
        async def chat(self, system, user, schema, example, backup=False):
            return '{"line": "short: Computers use numbers.: who: }{", "short": "Computers use numbers.", "who": "🔢"}'

    quarrel = Quarrel("p", ["l"])
    await Brain(Leaky(0.9)).answer(quarrel, "they use numbers")
    assert quarrel.lines[-1] == "Fine. You win. This once." and quarrel.scene["cap"] == "Computers use numbers."


async def test_winning_never_ends_in_an_error():
    class Mute(Arguer):
        async def chat(self, system, user, schema, example, backup=False):
            return "not json"

    quarrel = Quarrel("p", ["l"])
    await Brain(Mute(0.9)).answer(quarrel, "they use numbers")
    assert quarrel.ended == "won" and quarrel.lines[-1] == "Fine. You win. This once."


async def test_a_murder_mystery_is_still_a_story():
    class Unsure(Arguer):
        async def decide(self, state, questions):
            return {**dict.fromkeys(questions, 0.1), "suffering": 0.55}

    assert await Brain(Unsure(0)).kind(["A body."]) == (False, False, "")


class Chatty:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.asked = []

    async def chat(self, system, user, schema, example, backup=False):
        self.asked.append(system)
        return self.answers.pop(0)


async def test_the_model_can_be_messy():
    part = '{"text": "A %s fell.", "ask": "", "scene": {"place": "moon", "who": ["<b>", "🐟", 3], "sound": "splash!!"}}'
    good = '```json\n{"title": "Fish", "parts": [%s]}\n```' % ", ".join(part % what for what in ("fish", "cat", "dog"))
    title, parts = await Brain(Chatty("sorry, no", good)).parts(["Something else."])
    assert title == "Fish" and len(parts) == 3
    drawn = {"place": "burst", "who": ["🐟"], "sound": "SPLASH!!", "say": "", "mood": "calm"}
    assert parts[0].scene == {**drawn, "cap": "A fish fell."}  # Every panel says what is happening in it.
    with pytest.raises(SarvamError):
        await Brain(Chatty(*['{"parts": "none"}'] * 3)).parts(["Something else."])


async def test_the_friend_never_tells_the_true_version():
    from app.game import Game

    game = Game("T", ["x"], [Part("A cat fell.", {}, "What fell?"), Part("b", {}, "?")])
    # The model gave the truth for one part and skipped the other.
    await Brain(Chatty(*['{"lines": [{"part": 0, "line": "And then a cat fell", "scene": {}}]}'] * 3)).make_up(game, [0, 1])
    for part in game.parts:
        assert part.wrong["line"].endswith("showed up!") and part.wrong["scene"]["who"] != ["💬"]


async def test_an_answer_that_copies_its_instructions_is_asked_again():
    copied = '{"text": "Tell them the reason behind it, or what it hints at."}'
    said = await Brain(Chatty(copied, '{"text": "He wants their leftovers."}')).reason("A line.", "A line.")
    assert said["text"] == "He wants their leftovers."


async def test_why_never_gives_away_the_rest_of_the_book():
    spoiler = '{"text": "It hints at the murder he commits later."}'
    said = await Brain(Chatty(spoiler, '{"text": "He owes her money, so he hides."}')).reason("He hid.", "He hid from her.")
    assert said["text"] == "He owes her money, so he hides."


class Judge:
    """Says yes to a part only when a text holds the word "tea"."""

    async def translate(self, text, source, target):
        return "She made the tea early."

    async def decide(self, state, questions):
        self.seen = state, questions
        return {key: 0.9 if "tea" in state else 0.1 for key in questions}


async def test_a_telling_is_judged_in_english_too():
    assert await Brain(Judge()).judge("அவ சீக்கிரமா போட்டா", {0: Part("She made tea.", {}, "?")}) == {0: 0.9}


async def test_an_answer_is_judged_with_its_question_and_the_page():
    judge = Judge()
    part = Part("Pahom started running for the hill.", {}, "What did Pahom do at sunset?")
    assert not await Brain(judge).right("He ran for the hill.", part, "He began running.")
    for needed in ("What did Pahom do at sunset?", "He ran for the hill.", "He began running."):
        assert needed in judge.seen[0]
    assert await Brain(judge).right("tea", part, "")


@pytest.mark.parametrize(
    "url",
    ["http://127.0.0.1/", "http://localhost/", "http://169.254.169.254/latest", "http://[::1]/", "http://10.0.0.1/",
     "http://[::ffff:127.0.0.1]/", "file:///etc/passwd", "http://example.com:22/", "ftp://example.com/", "http://0.0.0.0/"],
)  # fmt: skip
async def test_private_links_are_refused(url):
    with pytest.raises(links.LinkError):
        await links.fetch(url)


async def test_a_story_says_who_is_there_before_its_panels_are_drawn():
    """Without this, someone the hero only hides from turns up beside them."""
    part = '{"text": "The boy dodged his teacher.", "ask": "", "there": "a boy; no teacher", "scene": {"place": "city", "who": ["👦"]}}'
    chatty = Chatty(*[f'{{"title": "T", "parts": [{part}, {part}, {part}]}}'] * 2)
    asked = []
    chat = chatty.chat

    async def listen(system, user, schema, example, backup=False):
        asked.append(list(schema["properties"]["parts"]["items"]["properties"]))
        return await chat(system, user, schema, example)

    chatty.chat = listen
    _, parts = await Brain(chatty).parts(["One.", "Two.", "Three."])
    await Brain(chatty).parts(["One.", "Two.", "Three."], ideas=True)
    assert asked[0].index("there") < asked[0].index("scene") and "there" not in asked[1]
    assert parts[0].scene["who"] == ["👦"]


class Ears:
    """Hears one thing through Dictate and another through Saaras."""

    def __init__(self, broken=False):
        self.broken, self.names = broken, None

    async def dictate(self, wav, names):
        self.names = names
        if self.broken:
            raise SarvamError("hear", "HTTP 503")
        return "tidy"

    async def hear(self, wav):
        return "as spoken"


async def test_a_retelling_is_tidied_and_a_short_answer_is_not():
    ears = Ears()
    assert await Brain(ears).hear(b"", "tell", names=["Pahom"]) == "tidy" and ears.names == ["Pahom"]
    assert await Brain(ears).hear(b"", "fix") == "as spoken"
    assert await Brain(ears).hear(b"", "today") == "as spoken"
    assert await Brain(Ears(broken=True)).hear(b"", "tell") == "as spoken"


async def test_the_other_model_gets_the_last_try():
    asked = []

    class Muddled(Arguer):
        async def chat(self, system, user, schema, example, backup=False):
            asked.append(backup)
            return '{"ok": true}' if backup else "not JSON"

    assert await Brain(Muddled(0.9))._ask("s", "u", {}, ("q", "a")) == {"ok": True}
    assert asked == [False, False, True]


def test_the_first_time_readers_form_opens_and_has_no_inline_script():
    with TestClient(create_app(DemoBrain(delay=0), Clubs())) as client:
        page = client.get("/try")
        assert page.status_code == 200
        assert "<script>" not in page.text  # The site's security policy would block it.
        assert client.get("/static/try.js").status_code == 200
        assert client.get("/static/betaal/try.webp").status_code == 200


@pytest.mark.parametrize(("sure", "kept"), [(0.9, False), (0.1, True), (None, True)])
async def test_a_photo_loses_the_torn_edge_of_the_next_page_but_never_a_poem(sure, kept):
    page = "\n".join(["The heat in the street was terrible that day"] * 6)
    edge = "\n".join(["He was hopeless", "was afraid of me", "because he was", "contrary; but"])

    class Scanner:
        async def read_page(self, *_):
            return f"{page}\n\n{edge}"

        async def decide(self, state, questions):
            if sure is None:
                raise SarvamError("judge", "down")
            assert state == edge
            return dict.fromkeys(questions, sure)

    assert ("afraid of me" in await Brain(Scanner()).read_page("p.jpg", b"", "image/jpeg")) is kept


def finished_comic(client):
    game = start(client)
    client.post(f"/api/passages/{game['id']}/tell", data={"text": "it costs a thousand roubles"})
    client.post(f"/api/passages/{game['id']}/done")
    return game["id"]


def lend(client, game_id, seconds=10.0, language="en-IN"):
    return client.post(
        f"/api/passages/{game_id}/my-voice", files={"clip": ("me.wav", wav(seconds), "audio/wav")}, data={"language": language}
    )


def test_a_finished_comic_is_read_in_the_readers_voice(live, monkeypatch):
    asked = []

    async def borrow(lines, sample, language):
        asked.append((lines, len(sample), language))
        return b"mp3"

    live.brain.borrow = borrow
    game_id = finished_comic(live)
    reply = lend(live, game_id, language="ta-IN")
    assert (reply.status_code, reply.content, reply.headers["content-type"]) == (200, b"mp3", "audio/mpeg")
    assert asked[0][1:] == (320_044, "ta-IN") and all(asked[0][0])


def test_a_borrowed_voice_needs_a_finished_comic_and_the_right_length(live):
    assert lend(live, start(live)["id"]).status_code == 409
    game_id = finished_comic(live)
    assert lend(live, game_id, 3).status_code == 422 and lend(live, game_id, 16).status_code == 413
    assert lend(live, game_id, language="fr-FR").status_code == 422
    assert live.post(f"/api/passages/{game_id}/my-voice", files={"clip": b"x" * 200_000}).status_code == 415


async def test_a_borrowed_voice_reads_whole_lines_and_translates_first():
    class Voices:
        async def translate(self, text, source, target):
            assert (text, source, target) == ("He walked far. He came back late.", "en-IN", "ta-IN")
            return "ஓநாய் எழுந்தது. வேட்டைக்குப் போனது."

        async def borrow(self, text, sample, language):
            return text, sample, language

    said = await Brain(Voices()).borrow(["He walked far", "He came back late."], b"me", "ta-IN")
    assert said == ("ஓநாய் எழுந்தது. வேட்டைக்குப் போனது.", b"me", "ta-IN")
    long = await Brain(Voices()).borrow(["He walked on and on"] * 90, b"me")
    assert len(long[0]) <= 1000 and long[0].endswith("on.")


def test_an_old_page_comes_back_with_one_panel_wrong(demo):
    parts = [{"text": "The land cost a thousand roubles a day.", "ask": "What did the land cost?"},
             {"text": "If Pahom wasn't back the same day, he would lose his money.", "ask": "What if he came back late?"}]  # fmt: skip
    asked = demo.post("/api/recalls", json={"title": "How Much Land Does a Man Need?", "parts": parts, "part": 1, "mind": '{"name": "Maya"}'}).json()
    assert asked["line"].startswith("Maya, yesterday") and "horse" in asked["line"] and asked["scene"]["who"]
    at = f"/api/passages/{asked['id']}"
    assert not demo.post(f"{at}/fix/1", data={"text": "yes"}).json()["right"]
    assert demo.post(f"{at}/fix/1", data={"text": "no, he loses his money"}).json()["right"]
    again = {"parts": parts, "part": 1, "before": asked["line"]}
    assert demo.post("/api/recalls", json=again).status_code == 200
    assert demo.post("/api/recalls", json={**again, "before": "x" * 401}).status_code == 422
    assert demo.post("/api/recalls", json={"parts": parts, "part": 5}).status_code == 404
    assert demo.post("/api/recalls", json={"parts": [], "part": 0}).status_code == 422


def test_the_second_sample_page_plays_through(demo):
    game = demo.post("/api/passages", data={"sample": "story2", "mind": "not json"}).json()
    at = f"/api/passages/{game['id']}"
    demo.post(f"{at}/tell", data={"text": "he ran as it got dark"})
    gaps = demo.post(f"{at}/finish").json()["gaps"]
    assert game["title"] == "How Much Land Does a Man Need?" and [gap["part"] for gap in gaps] == [0, 2]
    assert demo.post(f"{at}/explain", json={"line": 4}).json()["word"] == "heels"
    page = demo.post(f"{at}/done").json()
    assert [part["kept"] for part in page["parts"]] == [False, True, False, False, False]
