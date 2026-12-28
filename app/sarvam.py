"""The Sarvam calls Betaal makes."""

import asyncio
import base64
import io
import json
import zipfile
from collections.abc import Callable

import httpx

BASE_URL = "https://api.sarvam.ai"

ENGLISH = "en-IN"

# The languages a line can be explained in, each with a deep Bulbul v4 Flash voice for Betaal.
LANGUAGES = {
    "ta-IN": ("Tamil", "senthil_ta_documentary"),
    "hi-IN": ("Hindi", "anand_hi_documentary"),
    "te-IN": ("Telugu", "venkat_te_narration"),
    "kn-IN": ("Kannada", "chetan_kn_conversation"),
    "ml-IN": ("Malayalam", "midhun_ml_companion"),
    "bn-IN": ("Bengali", "bimal_bn_suspense"),
    "mr-IN": ("Marathi", "soham_mr_narration"),
    "gu-IN": ("Gujarati", "bhavik_gu_conversation"),
    "pa-IN": ("Punjabi", "anand_pa_conversation"),
    "od-IN": ("Odia", "soumya_or_stories"),
}
READER_VOICE = "shalini_en_companion"
# Betaal is an ancient ghost. The app plays him deeper still, which also slows him down, see possess() in static/audio.js.
FRIEND_VOICE = "sarang_en_narration"
# How fast they talk: 1 is each voice's own speed, which drags in a phone app. Sarvam allows 0.5 to 2.
READER_PACE = 1.25
FRIEND_PACE = 1.5

RETRY_STATUSES = {429, 500, 502, 503}
RETRY_WAITS = (0, 0.4, 1.5)
SCAN_WAIT_SECONDS = 75
SCAN_DONE = {"completed", "partially_completed"}
SCAN_FAILED = {"failed", "rejected"}
MAX_PAGE_TEXT = 2_000_000

# Pay-as-you-go prices in credits, from https://docs.sarvam.ai/api/getting-started/pricing
PER_SECOND_HEARD = 0.49 / 60
PER_SECOND_DICTATED = 0.5 / 60
PER_CHARACTER_SPOKEN = 2 / 1000
PER_CHARACTER_TRANSLATED = 2 / 1000
PER_CHARACTER_BORROWED = 2 / 1000
MOST_BORROWED = 1000  # Letters that voice cloning reads in one go.
PER_PAGE_READ = 0.5
PER_TOKEN_JUDGED = 4 / 1e6
WAV_BYTES_PER_SECOND = 32_000

# Sarvam 105B does the thinking. Gemma, on Token Factory, steps in when it is down, slow or stuck.
# Each comes with its price per token in and out, and its own settings.
THINKER = ("sarvam-105b", 10 / 1e6, 25 / 1e6, {"reasoning_effort": "medium"})
BACKUP = ("gemma4", 35 / 1e6, 90 / 1e6, {})


def said(text: str, language: str) -> str:
    """The text as Bulbul should get it. English voices read "Betaal" as "Beetaal", but get it right in Hindi letters."""
    return text.replace("Betaal", "बेताल") if language == ENGLISH else text


class SarvamError(Exception):
    """A Sarvam call failed. `stage` says which one, and is safe to show."""

    def __init__(self, stage: str, detail: str):
        super().__init__(f"{stage}: {detail}")
        self.stage = stage


def markdown_from_zip(data: bytes) -> str:
    """The Markdown file inside a Document AI result."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                if info.filename.endswith(".md") and info.file_size <= MAX_PAGE_TEXT:
                    return archive.read(info).decode("utf-8", "replace")
    except zipfile.BadZipFile as error:
        raise SarvamError("scan", "result was not a ZIP") from error
    raise SarvamError("scan", "result had no text")


class Sarvam:
    def __init__(self, api_key: str, transport: httpx.AsyncBaseTransport | None = None):
        self.spend: Callable[[float], None] = lambda credits: None  # Told the price of every call that worked.
        self._http = httpx.AsyncClient(
            base_url=BASE_URL,
            headers={"api-subscription-key": api_key},
            timeout=httpx.Timeout(20, connect=5),
            transport=transport,
        )
        # Scan results sit on a storage link, which must never be sent the key.
        self._plain = httpx.AsyncClient(timeout=httpx.Timeout(30, connect=5), transport=transport)

    async def close(self) -> None:
        await self._http.aclose()
        await self._plain.aclose()

    async def _send(self, stage: str, method: str, path: str, tries: int = len(RETRY_WAITS), **kwargs) -> dict:
        """One call, tried again if the server is busy or failing."""
        problem = ""
        for wait in RETRY_WAITS[:tries]:
            await asyncio.sleep(wait)
            try:
                response = await self._http.request(method, path, **kwargs)
            except httpx.HTTPError as error:
                problem = type(error).__name__
                continue
            if response.is_success:
                try:
                    return response.json()
                except ValueError as error:
                    raise SarvamError(stage, "reply was not JSON") from error
            problem = f"HTTP {response.status_code}"
            if response.status_code not in RETRY_STATUSES:
                break
        raise SarvamError(stage, problem)

    async def hear(self, wav: bytes) -> str:
        """What the reader said, in whatever mix of languages they said it."""
        body = await self._send(
            "hear",
            "POST",
            "/speech-to-text",
            files={"file": ("telling.wav", wav, "audio/wav")},
            data={"model": "saaras:v4", "mode": "codemix", "language_code": "unknown"},
        )
        self.spend(len(wav) / WAV_BYTES_PER_SECOND * PER_SECOND_HEARD)
        return (body.get("transcript") or "").strip()

    async def dictate(self, wav: bytes, names: list[str]) -> str:
        """What the reader meant to say: no ums, slips put right, and the book's names spelled the book's way."""
        data = {"mode": "codemix"}
        if names:
            data["vocabulary"] = json.dumps([{"word": name} for name in names])
        body = await self._send(
            "hear", "POST", "/v2/dictate", tries=1, files={"file": ("telling.wav", wav, "audio/wav")}, data=data
        )
        if not body.get("degraded"):  # Sarvam doesn't charge for one it couldn't tidy, and sends the plain words.
            self.spend(len(wav) / WAV_BYTES_PER_SECOND * PER_SECOND_DICTATED)
        return (body.get("text") or "").strip()

    async def speak(self, text: str, language: str = ENGLISH, friend: bool = False) -> bytes:
        """A line from the page, or Betaal's line, as MP3."""
        voice = LANGUAGES[language][1] if language != ENGLISH else FRIEND_VOICE if friend else READER_VOICE
        body = await self._send(
            "speak",
            "POST",
            "/text-to-speech",
            json={
                "text": said(text[:2500], language),
                "language_code": language,
                "model": "bulbul:v4-flash",
                "speaker": voice,
                "pace": FRIEND_PACE if friend else READER_PACE,
                "output_audio_codec": "mp3",
            },
        )
        self.spend(len(text[:2500]) * PER_CHARACTER_SPOKEN)
        try:
            return base64.b64decode(body["audios"][0])
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise SarvamError("speak", "reply had no audio") from error

    async def borrow(self, text: str, sample: bytes, language: str = ENGLISH) -> bytes:
        """The text read in the voice of a short recording, as MP3. The sample goes with the call, so no voice is ever saved."""
        body = await self._send(
            "borrow",
            "POST",
            "/voices/clone",
            files={"ref_audio": ("me.wav", sample, "audio/wav")},
            data={
                "text": text[:MOST_BORROWED],
                "language_code": language,
                "output_audio_codec": "mp3",
                "remove_background_noise": "true",
            },
            timeout=60,
        )
        self.spend(len(text[:MOST_BORROWED]) * PER_CHARACTER_BORROWED)
        try:
            return base64.b64decode(body["audio_b64"])
        except (KeyError, TypeError, ValueError) as error:
            raise SarvamError("borrow", "reply had no audio") from error

    async def translate(self, text: str, source: str, target: str) -> str:
        body = await self._send(
            "translate",
            "POST",
            "/translate",
            json={
                "input": text[:1000],
                "source_language_code": source,
                "target_language_code": target,
                "model": "mayura:v1",
                "mode": "classic-colloquial",
            },
        )
        self.spend(len(text[:1000]) * PER_CHARACTER_TRANSLATED)
        return (body.get("translated_text") or "").strip()

    async def chat(self, system: str, user: str, schema: dict, example: tuple[str, str], backup: bool = False) -> str:
        """One JSON answer, shaped by a schema and shown a question already answered well.

        Sarvam 105B answers, unless it fails or `backup` asks for the other model."""
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": example[0]},
            {"role": "assistant", "content": example[1]},
            {"role": "user", "content": user},
        ]
        if not backup:
            try:
                return await self._think(THINKER, messages, schema)
            except SarvamError:
                pass
        return await self._think(BACKUP, messages, schema)

    async def _think(self, thinker: tuple[str, float, float, dict], messages: list[dict], schema: dict) -> str:
        model, per_token_in, per_token_out, settings = thinker
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.5,
            "max_tokens": 4000,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "answer", "strict": True, "schema": schema},
            },
            **settings,
        }
        body = await self._send("think", "POST", "/v2/chat/completions", tries=2, json=payload, timeout=40)
        usage = body.get("usage") or {}
        self.spend(usage.get("prompt_tokens", 0) * per_token_in + usage.get("completion_tokens", 0) * per_token_out)
        try:
            found = (body["choices"][0]["message"]["content"] or "").strip()
        except (KeyError, IndexError, TypeError) as error:
            raise SarvamError("think", "reply had no message") from error
        if not found:
            raise SarvamError("think", "reply was empty")
        return found

    async def decide(self, state: str, questions: dict[str, str]) -> dict[str, float]:
        """Yes-or-no questions about one text, answered by Prism. Returns the chance of yes for each."""
        body = await self._send(
            "judge",
            "POST",
            "/v2/systemone",
            json={
                "model": "sarvam-prism",
                "state": state,
                "questions": {key: {"type": "noul", "instructions": ask} for key, ask in questions.items()},
            },
            timeout=60,
        )
        self.spend((body.get("usage") or {}).get("input_tokens", 0) * PER_TOKEN_JUDGED)
        try:
            return {key: float(body["answers"][key]["noul"]) for key in questions}
        except (KeyError, TypeError, ValueError) as error:
            raise SarvamError("judge", "reply missed an answer") from error

    async def read_page(self, name: str, data: bytes, mime: str, pages: int = 1) -> str:
        """The text of a scanned passage, as Markdown, from Document AI."""
        job = await self._send(
            "scan",
            "POST",
            "/doc-ai/v1/job/parse",
            files={"file": (name, data, mime)},
            data={"language": ENGLISH, "output_format": "md"},
            timeout=60,
        )
        self.spend(pages * PER_PAGE_READ)
        job_id = job.get("job_id")
        if not isinstance(job_id, str) or not job_id:
            raise SarvamError("scan", "no job was started")
        waited = 0
        while True:
            status = (await self._send("scan", "GET", f"/doc-ai/v1/job/{job_id}/status")).get("status")
            if status in SCAN_DONE:
                break
            if status in SCAN_FAILED:
                raise SarvamError("scan", f"job {status}")
            if waited >= SCAN_WAIT_SECONDS:
                raise SarvamError("scan", "took too long")
            await asyncio.sleep(2)
            waited += 2
        link = (await self._send("scan", "GET", f"/doc-ai/v1/job/{job_id}/download-url")).get("url")
        if not isinstance(link, str) or not link.startswith("https://"):
            raise SarvamError("scan", "no result link")
        try:
            response = await self._plain.get(link)
        except httpx.HTTPError as error:
            raise SarvamError("scan", type(error).__name__) from error
        if response.status_code != 200:
            raise SarvamError("scan", f"result HTTP {response.status_code}")
        return markdown_from_zip(response.content)
