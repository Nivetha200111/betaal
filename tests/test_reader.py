import json

import pytest

from app import reader
from app.brain import SAMPLE, Brain, remembered
from app.game import Game, Part
from app.reader import Reader
from app.samples import STORY_TWO, story_two


def test_a_phones_memory_is_read_and_anything_odd_is_dropped():
    sent = {"name": " Maya <b>7 ", "misses": ["why", "nonsense", 3], "knows": ["threshold", None], "views": ["{x} yes"], "simple": True}
    found = reader.read(json.dumps(sent))
    assert (found.name, found.misses, found.knows, found.views, found.simple) == ("Maya b", ["why"], ["threshold"], ["x yes"], True)
    assert reader.read('{"name": "நிவி"}').name == "நிவி"


@pytest.mark.parametrize("sent", ["", "nope", "[]", "3", '{"misses": {"a": 1}, "knows": 4, "name": []}', "[" * 5000])
def test_a_broken_memory_is_an_empty_one(sent):
    assert reader.read(sent) == Reader()


def test_the_kind_comes_from_the_question_word():
    asks = {"Who came?": "who", "So why did he hide?": "why", "Which door?": "what", "Tell me more": "what"}
    assert {ask: reader.kind_of(ask) for ask in asks} == asks


def test_he_asks_first_about_what_this_reader_skips():
    parts = [Part("a", {}, "Who came?"), Part("b", {}, "What broke?"), Part("c", {}, "Why did he cry?"), Part("d", {}, "Why?", told=True)]
    assert Game("t", [], parts).gaps(2) == [0, 1]
    assert Game("t", [], parts, reader=Reader(misses=["why"])).gaps(2) == [0, 2]


def test_the_recap_is_in_story_order_whatever_was_told_first():
    game = Game("t", [], story_two())
    game.heard = ["Shere Khan is coming.", "He found a bone."]
    game.tell({4: 0.9, 1: 0.9})
    recap = game.result()["recap"]
    assert recap.index("Tabaqui found a bone") < recap.index("Shere Khan") and recap.count(".") == 5


def test_an_old_line_comes_back_with_a_name_and_a_time():
    assert remembered("He went fishing.", "yesterday", Reader("Maya")) == "Maya, yesterday you told me this: He went fishing. Right?"
    assert remembered("He went fishing", "just now", Reader()) == "Just now you told me this: He went fishing. Right?"


class Judge:
    """Weighs questions by the words in them, and says whatever it is told to."""

    def __init__(self, answer=None, **sure):
        self.answer, self.sure = answer, sure

    async def chat(self, *_, **__):
        return json.dumps(self.answer)

    async def decide(self, state, questions):
        good = "GOOD" in state
        return {name: self.sure.get(name, 0.9 if good else 0.2) for name in questions}


async def test_the_clearest_riddle_is_asked():
    riddles = ["The fox left early that day. Was the fox right to go home?", "The fox was GOOD to them. Would you do the same for a friend?"]
    game = Game("t", ["A fox."], [Part("A fox.", {}, "Who?")])
    assert (await Brain(Judge({"riddles": riddles})).argue(game)).point == riddles[1]


async def test_an_unanswerable_doubt_is_never_asked():
    doubts = [{"answer": "It is not on the page.", "question": "If foxes are so clever, why do they not all own shops?"}]
    game = Game("t", ["A fox."], [Part("A fox.", {}, "Who?")], ideas=True)
    line = (await Brain(Judge({"point": "Foxes are clever animals.", "doubts": doubts})).argue(game)).lines[0]
    assert "shops" not in line and "prove me wrong" in line


async def test_agreeing_with_a_wrong_memory_is_never_right():
    part = Part("He went hunting.", {}, "What did he do?", wrong={"line": "He went fishing. Right?", "scene": {}})
    assert not await Brain(Judge(right=0.95, point=0.95, agrees=0.9)).right("yes that is right", part, "He went hunting.")
    assert await Brain(Judge(right=0.95, point=0.95, agrees=0.1)).right("no, hunting", part, "He went hunting.")


async def test_a_slip_that_turns_out_true_becomes_nonsense():
    slip = {"line": "He went out hunting today.", "scene": {"place": "day", "who": ["🐺"], "sound": "", "say": "", "mood": "calm"}}
    game = Game("t", ["He went hunting."], [Part("He went hunting.", {}, "What did he do?")])
    await Brain(Judge(slip, true=0.9)).slip(game, 0, "yesterday")
    assert "hunting" not in game.parts[0].wrong["line"]
    slip["line"] = "He went fishing."
    await Brain(Judge(slip, true=0.1)).slip(game, 0, "yesterday")
    assert game.parts[0].wrong["line"].endswith("He went fishing. Right?")


def test_the_two_sample_pages_follow_each_other():
    assert not set(SAMPLE) & set(STORY_TWO) and len(story_two()) == len(STORY_TWO)
