"""The two parts Sarvam's agents run: the live chat, and the errand for the next book."""

import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app import errand as errands
from app.brain import DemoBrain
from app.budget import Budget
from app.clubs import Clubs
from app.errand import Errand, free
from app.live import Live
from app.main import create_app
from app.sarvam import SarvamError

BOOK = {"title": 'Indian "Ghost" Stories', "author": "S. Mukerji", "why": "It is spooky.", "dare": "Boo?", "link": "https://www.gutenberg.org/ebooks/17113"}


def app(live=None, errand=None):
    return TestClient(create_app(DemoBrain(), Clubs(":memory:"), Budget(), live, errand))


def caller(reply):
    seen = []

    def answer(request):
        seen.append(request)
        return reply

    http = httpx.AsyncClient(transport=httpx.MockTransport(answer))
    return Live("secret-key", "org", "space", "agent", http), seen


def finished(client, sample="story"):
    game = client.post("/api/passages", data={"sample": sample}).json()
    client.post(f"/api/passages/{game['id']}/tell", data={"text": "it costs a thousand roubles and the Chief laughed"})
    return game["id"]


def test_a_live_chat_gets_an_address_and_never_the_key():
    live, seen = caller(httpx.Response(200, json={"url": "wss://apps.sarvam.ai/one-time", "reference_id": "r1"}))
    client = app(live)
    assert client.get("/api/hello").json()["live"] is True
    game = finished(client)
    ready = client.post(f"/api/passages/{game}/live")
    assert ready.status_code == 200 and set(ready.json()["know"]) == {"user_name", "title", "page", "told"}
    door = client.get(f"/api/live/{game}/orgs/x/workspaces/y/apps/z/url")
    assert door.json() == {"url": "wss://apps.sarvam.ai/one-time", "reference_id": "r1"}
    assert seen[0].headers["x-api-key"] == "secret-key" and "/orgs/org/workspaces/space/apps/agent/url" in str(seen[0].url)
    assert "secret-key" not in ready.text + door.text


def test_live_chats_stop_at_their_own_cap(monkeypatch):
    monkeypatch.setenv("LIVE_CREDITS", "15")
    live, _ = caller(httpx.Response(200, json={"url": "wss://apps.sarvam.ai/x"}))
    client = app(live)
    path = f"/api/live/{finished(client)}/orgs/o/workspaces/w/apps/a/url"
    assert [client.get(path).status_code for _ in range(3)] == [200, 200, 429]


def test_a_live_chat_needs_a_finished_page_and_a_real_address():
    live, _ = caller(httpx.Response(200, json={"url": "https://elsewhere.example"}))
    client = app(live)
    fresh = client.post("/api/passages", data={"sample": "story"}).json()["id"]
    assert client.post(f"/api/passages/{fresh}/live").status_code == 409
    assert client.get(f"/api/live/{finished(client)}/orgs/o/workspaces/w/apps/a/url").status_code == 502


def test_without_its_key_the_live_chat_is_not_offered(monkeypatch):
    monkeypatch.setenv("SARVAM_AGENT_KEY", "")  # This laptop may have a real one.
    client = app()
    assert client.get("/api/hello").json()["live"] is False
    assert client.post(f"/api/passages/{finished(client)}/live").status_code == 404
    assert "wss://" not in client.get("/").headers["content-security-policy"]


def fetcher(book, status="completed", page=200, known=()):
    calls = []

    def answer(request):
        path = request.url.path
        calls.append((request.method, path, request.content))
        if request.url.host != "chat.sarvamclaw.sarvam.ai":
            return httpx.Response(page, headers={"location": "https://evil.example/"} if page == 302 else {})
        if path == "/v2/agents" and request.method == "GET":
            return httpx.Response(200, json={"data": list(known)})
        if path.endswith("/status"):
            return httpx.Response(200, json={"status": status})
        if "/responses/" in path:
            return httpx.Response(200, json={"structuredOutput": book})
        return httpx.Response(200, json={"id": "one", "responseId": "turn"})

    return Errand("k", httpx.AsyncClient(transport=httpx.MockTransport(answer))), calls


def test_he_comes_back_with_a_book_and_the_errand_is_forgotten():
    errand, calls = fetcher(BOOK)
    client = app(errand=errand)
    found = client.post("/api/errand", json={"read": ["Crime and Punishment", "<b>"], "mood": "a ghost story", "mind": "{}"})
    assert found.json() == BOOK | {"title": "Indian Ghost Stories", "because": "", "taste": ""}
    sent = next(body for method, path, body in calls if path == "/v1/responses")
    said = json.loads(sent)["message"]["parts"][0]["text"]
    assert "Crime and Punishment" in said and "a ghost story" in said and "<" not in said
    assert ("DELETE", "/v1/conversations/one") in [call[:2] for call in calls]


def test_the_agent_is_made_once():
    errand, calls = fetcher(BOOK, known=[{"id": "old", "name": errands.NAME}])
    assert asyncio.run(errand.agent()) == "old"
    assert [call[:2] for call in calls] == [("GET", "/v2/agents")]


def test_he_goes_with_the_whole_shelf_and_every_wish():
    errand, calls = fetcher(BOOK | {"because": "crime and punishment", "taste": "You like guilt."})
    ask = {
        "read": [{"title": "Crime and Punishment", "pages": 6, "about": "He pawns a <b>watch.", "now": True}, {"title": "Dracula", "pages": 1}],
        "brought": [{"title": "War and Peace", "author": "Leo Tolstoy", "said": "turned it down: too long"}],
        "moods": ["Something short", "A ghost story"], "mood": "set in Bengal", "mind": json.dumps({"views": ["Guilt is worse than prison."]}),
    }
    found = app(errand=errand).post("/api/errand", json=ask).json()
    assert found["because"] == "Crime and Punishment" and found["taste"] == "You like guilt."
    said = json.loads(next(body for _, path, body in calls if path == "/v1/responses"))["message"]["parts"][0]["text"]
    for part in ("told you 6 pages", "reading it now", "watch", "told you 1 page of it", "too long", "Something short; A ghost story; set in Bengal", "Guilt is worse"):
        assert part in said
    assert "<" not in said


def test_he_never_names_a_book_that_is_not_on_the_shelf():
    errand, _ = fetcher(BOOK | {"because": "Hamlet", "taste": "You like kings."})
    found = asyncio.run(errand.run("x", ["Dracula"]))
    assert found["because"] == "" and found["taste"] == ""  # One book is too few to know a taste.


def test_a_book_they_know_sends_him_out_again():
    errand, calls = fetcher(BOOK)
    with pytest.raises(SarvamError):
        asyncio.run(errand.run("x", [], ["The Indian Ghost Stories (1917)"]))
    assert [path for _, path, _ in calls].count("/v1/responses") == 2
    assert calls[-1][:2] == ("DELETE", "/v1/conversations/one")


@pytest.mark.parametrize("page", [404, 302])
def test_a_free_copy_that_is_not_there_is_left_out(page):
    errand, _ = fetcher(BOOK, page=page)
    assert asyncio.run(errand.run("x"))["link"] == ""


def test_an_errand_that_fails_is_forgotten_too():
    errand, calls = fetcher(BOOK, status="failed")
    with pytest.raises(SarvamError):
        asyncio.run(errand.run("x"))
    assert calls[-1][:2] == ("DELETE", "/v1/conversations/one")


def test_only_free_libraries_are_linked():
    assert free("https://www.gutenberg.org/ebooks/1") and free("https://ta.wikisource.org/wiki/x")
    for bad in ("http://gutenberg.org/1", "https://gutenberg.org.evil.example/", "https://evilgutenberg.org/", "javascript:alert(1)", ""):
        assert not free(bad)
