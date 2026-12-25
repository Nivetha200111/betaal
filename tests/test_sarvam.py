import asyncio
import base64

import httpx
import pytest

from app import sarvam
from app.sarvam import ENGLISH, TAMIL, Sarvam, SarvamError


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

    assert call(handler, lambda c: c.hear(b"RIFF", TAMIL)) == "Father Wolf சொன்னாரு"
    assert seen["path"] == "/speech-to-text"
    assert seen["key"] == "test-key"
    assert b"codemix" in seen["body"] and b"saaras:v4" in seen["body"] and b"ta-IN" in seen["body"]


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

    assert call(handler, lambda c: c.speak("It is time to hunt again.", ENGLISH, pace=0.8)) == b"mp3-bytes"
    assert b"bulbul:v4-flash" in seen["body"] and b"0.8" in seen["body"]


def test_speak_without_audio_is_an_error():
    with pytest.raises(SarvamError):
        call(lambda request: httpx.Response(200, json={"audios": []}), lambda c: c.speak("hi", ENGLISH))
