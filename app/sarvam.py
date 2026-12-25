"""The Sarvam calls Retold makes."""

import asyncio
import base64

import httpx

BASE_URL = "https://api.sarvam.ai"

TAMIL = "ta-IN"
ENGLISH = "en-IN"

# Bulbul v4 Flash voices, chosen by the language being spoken.
VOICES = {TAMIL: "meenakshi_ta_narration", ENGLISH: "shalini_en_companion"}

RETRY_STATUSES = {429, 500, 503}


class SarvamError(Exception):
    """A Sarvam call failed. `stage` says which one, and is safe to show."""

    def __init__(self, stage: str, detail: str):
        super().__init__(f"{stage}: {detail}")
        self.stage = stage


class Sarvam:
    def __init__(self, api_key: str, transport: httpx.AsyncBaseTransport | None = None):
        self._http = httpx.AsyncClient(
            base_url=BASE_URL,
            headers={"api-subscription-key": api_key},
            timeout=httpx.Timeout(15, connect=5),
            transport=transport,
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def _post(self, stage: str, path: str, **kwargs) -> dict:
        """POST with one retry on a busy or failing server."""
        problem = ""
        for attempt in range(2):
            if attempt:
                await asyncio.sleep(0.4)
            try:
                response = await self._http.post(path, **kwargs)
            except httpx.HTTPError as error:
                problem = type(error).__name__
                continue
            if response.status_code == 200:
                try:
                    return response.json()
                except ValueError as error:
                    raise SarvamError(stage, "reply was not JSON") from error
            problem = f"HTTP {response.status_code}"
            if response.status_code not in RETRY_STATUSES:
                break
        raise SarvamError(stage, problem)

    async def hear(self, wav: bytes, language: str = TAMIL) -> str:
        """What the reader said, as spoken: English words in English, Tamil in Tamil script."""
        body = await self._post(
            "hear",
            "/speech-to-text",
            files={"file": ("telling.wav", wav, "audio/wav")},
            data={"model": "saaras:v4", "mode": "codemix", "language_code": language},
        )
        return (body.get("transcript") or "").strip()

    async def speak(self, text: str, language: str, pace: float = 1.0) -> bytes:
        """A line from the page, or the listener's question, as MP3."""
        body = await self._post(
            "speak",
            "/text-to-speech",
            json={
                "text": text[:2500],
                "language_code": language,
                "model": "bulbul:v4-flash",
                "speaker": VOICES[language],
                "pace": pace,
                "output_audio_codec": "mp3",
            },
        )
        try:
            return base64.b64decode(body["audios"][0])
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise SarvamError("speak", "reply had no audio") from error
