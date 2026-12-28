import asyncio
import base64
import io
import json
import zipfile

import httpx
import pytest

from app import sarvam
from app.sarvam import ENGLISH, FRIEND_PACE, FRIEND_VOICE, LANGUAGES, READER_PACE, READER_VOICE, Sarvam, SarvamError


def call(handler, use):
    async def go():
        client = Sarvam("test-key", transport=httpx.MockTransport(handler))
        try:
            return await use(client)
        finally:
            await client.close()

    return asyncio.run(go())


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    async def instant(_seconds):
        pass

    monkeypatch.setattr(sarvam.asyncio, "sleep", instant)


def test_hear_asks_saaras_for_the_mix_as_spoken():
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["key"] = request.headers["api-subscription-key"]
        seen["body"] = request.content
        return httpx.Response(200, json={"transcript": " Father Wolf சொன்னாரு "})

    assert call(handler, lambda c: c.hear(b"RIFF")) == "Father Wolf சொன்னாரு"
    assert seen["path"] == "/speech-to-text"
    assert seen["key"] == "test-key"
    assert b"codemix" in seen["body"] and b"saaras:v4" in seen["body"] and b"unknown" in seen["body"]


def test_dictate_is_told_the_names_and_nothing_else_about_the_book():
    seen, spent = {}, []

    def handler(request):
        seen["path"], seen["body"] = request.url.path, request.content
        return httpx.Response(
            200, json={"text": " Mowgli ran. ", "transcript": "um Mogli ran", "degraded": seen.get("degraded")}
        )

    async def use(client):
        client.spend = spent.append
        return await client.dictate(b"\0" * 32_000 * 60, ["Mowgli"])

    assert call(handler, use) == "Mowgli ran."
    assert seen["path"] == "/v2/dictate" and b'[{"word": "Mowgli"}]' in seen["body"] and b"codemix" in seen["body"]
    assert [round(credits, 3) for credits in spent] == [0.5]
    seen["degraded"] = "llm_timeout"
    call(handler, use)
    assert len(spent) == 1  # One it couldn't tidy is free.
    call(handler, lambda c: c.dictate(b"RIFF", []))
    assert b"vocabulary" not in seen["body"]


def test_gemma_steps_in_when_sarvam_105b_fails():
    asked, spent = [], []

    def handler(request):
        model = json.loads(request.content)["model"]
        asked.append(model)
        if model == "sarvam-105b":
            return handler.trouble
        usage = {"prompt_tokens": 1_000_000, "completion_tokens": 0}
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}], "usage": usage})

    async def use(client):
        client.spend = spent.append
        return await client.chat("s", "u", {}, ("q", "a"))

    handler.trouble = httpx.Response(503)
    assert call(handler, use) == "{}" and asked == ["sarvam-105b", "sarvam-105b", "gemma4"] and spent == [35]
    asked.clear()
    handler.trouble = httpx.Response(200, json={"choices": [{"message": {"content": ""}}]})
    assert call(handler, use) == "{}" and asked == ["sarvam-105b", "gemma4"]
    asked.clear()
    assert call(handler, lambda c: c.chat("s", "u", {}, ("q", "a"), backup=True)) == "{}" and asked == ["gemma4"]


def test_a_busy_server_gets_one_more_try():
    replies = [httpx.Response(503), httpx.Response(200, json={"transcript": "ok"})]
    assert call(lambda request: replies.pop(0), lambda c: c.hear(b"RIFF")) == "ok"
    assert replies == []


def test_a_refused_key_is_not_retried():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(403)

    with pytest.raises(SarvamError) as failure:
        call(handler, lambda c: c.hear(b"RIFF"))
    assert failure.value.stage == "hear"
    assert len(calls) == 1


def test_speak_returns_the_audio_bytes():
    audio = base64.b64encode(b"mp3-bytes").decode()
    seen = {}

    def handler(request):
        seen["body"] = request.content
        return httpx.Response(200, json={"audios": [audio]})

    assert call(handler, lambda c: c.speak("வேட்டை", "ta-IN")) == b"mp3-bytes"
    assert b"bulbul:v4-flash" in seen["body"] and LANGUAGES["ta-IN"][1].encode() in seen["body"]


@pytest.mark.parametrize("friend, voice, pace", [(True, FRIEND_VOICE, FRIEND_PACE), (False, READER_VOICE, READER_PACE)])
def test_nobody_talks_at_the_slow_default_speed(friend, voice, pace):
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"audios": [""]})

    call(handler, lambda c: c.speak("And then?", ENGLISH, friend=friend))
    assert (seen["speaker"], seen["pace"]) == (voice, pace) and pace > 1


def test_english_voices_say_his_name_right():
    heard = []

    def handler(request):
        heard.append(json.loads(request.content)["text"])
        return httpx.Response(200, json={"audios": [""]})

    call(handler, lambda c: c.speak("No, Betaal!", ENGLISH))
    call(handler, lambda c: c.speak("Betaal வந்தான்", "ta-IN"))
    assert heard == ["No, बेताल!", "Betaal வந்தான்"]


def test_speak_without_audio_is_an_error():
    with pytest.raises(SarvamError):
        call(lambda request: httpx.Response(200, json={"audios": []}), lambda c: c.speak("hi", ENGLISH))


def zipped(name: str, text: str) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr(name, text)
    return out.getvalue()


def test_a_scan_waits_for_the_page_and_keeps_the_key_to_itself():
    states = ["pending", "running", "completed"]

    def handler(request):
        path = request.url.path
        if request.url.host == "storage.example":
            assert "api-subscription-key" not in request.headers
            return httpx.Response(200, content=zipped("page.md", "# Hello"))
        if path.endswith("/parse"):
            return httpx.Response(201, json={"job_id": "j1"})  # As the real one replies.
        if path.endswith("/status"):
            return httpx.Response(200, json={"status": states.pop(0)})
        return httpx.Response(200, json={"url": "https://storage.example/out.zip"})

    assert call(handler, lambda c: c.read_page("page.jpg", b"x", "image/jpeg")) == "# Hello"


@pytest.mark.parametrize("status", ["failed", "rejected"])
def test_a_failed_scan_says_so(status):
    def handler(request):
        return httpx.Response(200, json={"job_id": "j1", "status": status})

    with pytest.raises(SarvamError) as failure:
        call(handler, lambda c: c.read_page("page.jpg", b"x", "image/jpeg"))
    assert failure.value.stage == "scan"


def test_decide_asks_prism_and_reads_every_answer():
    def handler(request):
        body = json.loads(request.content)
        assert body["model"] == "sarvam-prism" and body["questions"]["p0"]["type"] == "noul"
        return httpx.Response(200, json={"answers": {"p0": {"noul": 0.9}}})

    assert call(handler, lambda c: c.decide("said", {"p0": "Did they?"})) == {"p0": 0.9}
    with pytest.raises(SarvamError):
        call(handler, lambda c: c.decide("said", {"p0": "Did they?", "p1": "And?"}))


def test_every_call_reports_its_price():
    spent = []
    replies = {
        "/speech-to-text": {"transcript": "ok"},
        "/text-to-speech": {"audios": [base64.b64encode(b"mp3").decode()]},
        "/translate": {"translated_text": "ok"},
        "/voices/clone": {"audio_b64": base64.b64encode(b"mp3").decode()},
        "/v2/chat/completions": {
            "choices": [{"message": {"content": "{}"}}],
            "usage": {"prompt_tokens": 100_000, "completion_tokens": 40_000},
        },
        "/v2/systemone": {"answers": {"a": {"noul": 1}}, "usage": {"input_tokens": 250_000}},
    }

    async def use(client):
        client.spend = lambda credits: spent.append(round(credits, 3))
        await client.hear(b"\0" * 32_000 * 60)
        await client.speak("a" * 1000)
        await client.translate("a" * 500, "auto", ENGLISH)
        await client.chat("s", "u", {}, ("q", "a"))
        await client.decide("text", {"a": "?"})
        assert await client.borrow("a" * 500, b"RIFF") == b"mp3"

    call(lambda request: httpx.Response(200, json=replies[request.url.path]), use)
    assert spent == [0.49, 2, 1, 2, 1, 1]


def test_a_failed_call_costs_nothing():
    spent = []

    async def use(client):
        client.spend = spent.append
        with pytest.raises(SarvamError):
            await client.hear(b"RIFF")

    call(lambda request: httpx.Response(500), use)
    assert spent == []
