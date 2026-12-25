"""Retold: read something, tell it back out loud, and it becomes your own comic."""

import asyncio
import io
import os
import wave
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import links, passage
from .brain import SAMPLE, Brain, DemoBrain
from .budget import Budget, SpentError, visitor, visitor_from
from .clubs import ClubError, Clubs
from .game import RECAP_POINTS, SURE, Game, Part, Recap, Shelf
from .sarvam import ENGLISH, LANGUAGES, Sarvam, SarvamError

STATIC = Path(__file__).parent / "static"
MOST_GAPS = 2  # How many forgotten parts the friend makes up before the page is finished.
MOST_CLIPS = 4
MAX_WAV_BYTES = 960_000
MAX_REQUEST_BYTES = passage.MAX_FILE_BYTES + 100_000

TROUBLE = {
    "key": "That needs a Sarvam key. The sample works without one.",
    "scan": "I couldn't read that page. Try a sharper photo, or paste the text.",
    "hear": "I didn't catch that. Say it again?",
    "speak": "I lost my voice for a second. Try again.",
    "judge": "I lost track of the story. Say that bit again?",
    "translate": "I couldn't put that in your language. Try again.",
    "think": "My brain froze. Try again.",
}
CSP = (
    "default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com data:; connect-src 'self' https://fonts.googleapis.com https://fonts.gstatic.com; "
    "img-src 'self' data: blob:; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
)


def check_wav(audio: bytes) -> None:
    """The browser always sends 16 kHz mono WAV, so anything else is refused."""
    if len(audio) > MAX_WAV_BYTES:
        raise HTTPException(413, "That was too long. Take a breath between sentences.")
    try:
        with wave.open(io.BytesIO(audio)) as wav:
            shape = (wav.getnchannels(), wav.getsampwidth(), wav.getframerate())
    except (wave.Error, EOFError) as error:
        raise HTTPException(415, "Send a WAV recording") from error
    if shape != (1, 2, 16000):
        raise HTTPException(415, "Send 16 kHz mono 16-bit WAV")


def kind_of(data: bytes) -> tuple[str, str] | None:
    """What a file really is, from its first bytes."""
    if data.startswith(b"%PDF-"):
        return "page.pdf", "application/pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "page.jpg", "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "page.png", "image/png"
    return None


class ExplainAsk(BaseModel):
    line: int = Field(ge=0)
    how: Literal["simple", "why"] = "simple"
    language: str = ENGLISH


class SayAsk(BaseModel):
    line: int | None = Field(None, ge=0)
    part: int | None = Field(None, ge=0)
    how: Literal["read", "simple", "why"] = "read"
    language: str = ENGLISH


class ClubAsk(BaseModel):
    club: str = Field("", max_length=60)
    name: str = Field(max_length=60)


class ShareAsk(BaseModel):
    id: str


Clip = Annotated[UploadFile | None, File()]
Typed = Annotated[str, Form(max_length=2000)]
Member = Annotated[str, Header(alias="X-Member")]


def create_app(brain: Brain | None = None, clubs: Clubs | None = None, budget: Budget | None = None) -> FastAPI:
    load_dotenv()
    folder = Path(os.getenv("DATA_DIR", "data"))
    if clubs is None or budget is None:
        folder.mkdir(parents=True, exist_ok=True)
    clubs = clubs or Clubs(folder / "clubs.db")
    budget = budget or Budget(
        folder / "budget.db", float(os.getenv("DAILY_CREDITS", "80")), float(os.getenv("VISITOR_CREDITS", "30"))
    )
    if brain is None:
        key = os.getenv("SARVAM_API_KEY", "").strip()
        if key:
            sarvam = Sarvam(key)
            sarvam.spend = budget.spend
            brain = Brain(sarvam)
        else:
            brain = DemoBrain()
    # The header a host puts the visitor's address in. Only name one that the host always sets itself.
    address_header = os.getenv("VISITOR_HEADER", "")
    games, recaps = Shelf(), Shelf()

    @asynccontextmanager
    async def life(_: FastAPI):
        yield
        await brain.close()
        clubs.close()
        budget.close()

    app = FastAPI(title="Retold", lifespan=life, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        address = request.headers.get(address_header, "") if address_header else ""
        visitor.set(visitor_from(address or (request.client.host if request.client else "")))
        size = request.headers.get("content-length", "")
        if request.method == "POST" and not size.isdigit():
            response = JSONResponse({"detail": "Say how big that is"}, 411)
        elif size.isdigit() and int(size) > MAX_REQUEST_BYTES:
            response = JSONResponse({"detail": "That file is too big. One page is plenty."}, 413)
        else:
            response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "microphone=(self), camera=(self)"
        response.headers.setdefault("Cache-Control", "no-cache")
        return response

    @app.exception_handler(SarvamError)
    async def sarvam_trouble(_: Request, error: SarvamError):
        print(f"Sarvam: {error}", flush=True)  # The stage and status only, never what was said.
        return JSONResponse({"detail": TROUBLE.get(error.stage, TROUBLE["think"]), "stage": error.stage}, 502)

    @app.exception_handler(SpentError)
    async def spent(_: Request, error: SpentError):
        return JSONResponse({"detail": str(error)}, 429)

    @app.exception_handler(ClubError)
    async def club_trouble(_: Request, error: ClubError):
        return JSONResponse({"detail": str(error)}, 409)

    def game_of(game_id: str) -> Game:
        game = games.get(game_id)
        if not game:
            raise HTTPException(404, "That page has gone. Start it again.")
        return game

    def line_of(game: Game, line: int) -> str:
        if line >= len(game.lines):
            raise HTTPException(404, "That line isn't here any more")
        return game.lines[line]

    def language_of(code: str) -> str:
        if code != ENGLISH and code not in LANGUAGES:
            raise HTTPException(422, "I don't speak that one yet")
        return code

    async def heard(clip: UploadFile | None, text: str, what: str, turn: int = 0) -> str:
        """What the reader said out loud, or typed."""
        if clip is None:
            return " ".join(text.split())
        audio = await clip.read(MAX_WAV_BYTES + 1)
        check_wav(audio)
        budget.check()
        return await brain.hear(audio, what, turn)

    @app.get("/api/hello")
    async def hello():
        return {"demo": brain.demo, "languages": {code: name for code, (name, _) in LANGUAGES.items()}}

    @app.post("/api/passages")
    async def new_passage(
        file: Annotated[UploadFile | None, File()] = None,
        url: Annotated[str, Form(max_length=2000)] = "",
        text: Annotated[str, Form(max_length=200_000)] = "",
        sample: Annotated[bool, Form()] = False,
        why: Annotated[Literal["exams", "work", "language", "self"], Form()] = "self",
    ):
        title = ""
        if sample:
            lines, trimmed = list(SAMPLE), False
        else:
            if brain.demo:
                raise SarvamError("key", "needs a Sarvam key")
            if file is not None:
                data = await file.read(passage.MAX_FILE_BYTES + 1)
                if len(data) > passage.MAX_FILE_BYTES:
                    raise HTTPException(413, "That file is too big. One page is plenty.")
                kind, pages = kind_of(data), 1
                if kind:
                    if kind[1] == "application/pdf":
                        pages = await asyncio.to_thread(passage.pdf_pages, data)
                        if not pages:
                            raise HTTPException(415, "I can't open that PDF")
                        if pages > passage.MAX_PDF_PAGES:
                            raise HTTPException(413, "Passages only, up to two pages. Pick the part you just read.")
                    budget.check()
                    page = await brain.read_page(kind[0], data, kind[1], pages)
                    title, text = passage.heading(page), passage.tidy(page)
                else:
                    try:
                        text = passage.tidy(data.decode("utf-8"))
                    except UnicodeDecodeError as error:
                        raise HTTPException(415, "Give me a photo, a PDF or a text file") from error
            elif url:
                try:
                    title, text = passage.from_html(await links.fetch(url if "://" in url else f"https://{url}"))
                except links.LinkError as error:
                    raise HTTPException(422, str(error)) from error
            else:
                text = passage.tidy(text)
            lines, trimmed = passage.trim(passage.sentences(text))
            if sum(len(line.split()) for line in lines) < 25:
                raise HTTPException(422, "There isn't enough to read there. Try a longer passage.")
        budget.check()
        named, parts = await brain.parts(lines, why)
        game = games.add(Game(title or named, lines, parts, trimmed, why))
        return {"id": game.id, "title": game.title, "lines": lines, "trimmed": trimmed, "count": len(parts)}

    async def explained(game: Game, line: int, how: str, language: str) -> dict:
        said = line_of(game, line)
        key = (line, how, language)
        if key not in game.explained:
            if language == ENGLISH:
                budget.check()
                ask = brain.reason if how == "why" else brain.explain
                game.explained[key] = await ask(said, " ".join(game.lines), game.why)
            else:
                plain = await explained(game, line, how, ENGLISH)
                budget.check()
                text = await brain.translate(plain["text"], language)
                game.explained[key] = {"text": text, "word": "", "means": ""}
        return game.explained[key]

    @app.post("/api/passages/{game_id}/explain")
    async def explain(game_id: str, ask: ExplainAsk):
        return await explained(game_of(game_id), ask.line, ask.how, language_of(ask.language))

    @app.post("/api/passages/{game_id}/say")
    async def say(game_id: str, ask: SayAsk):
        """Read out a line, its explanation, or what the friend made up. Never any other text."""
        game, language, friend = game_of(game_id), language_of(ask.language), False
        if ask.part is not None:
            wrong = game.parts[ask.part].wrong if ask.part < len(game.parts) else None
            if not wrong:
                raise HTTPException(404, "Nothing to say there")
            text, language, friend = wrong["line"], ENGLISH, True
        elif ask.line is None:
            raise HTTPException(422, "Say which line")
        elif ask.how == "read":
            text, language = line_of(game, ask.line), ENGLISH
        else:
            text = (await explained(game, ask.line, ask.how, language))["text"]
        budget.check()
        return Response(await brain.speak(text, language, friend), media_type="audio/mpeg")

    @app.post("/api/passages/{game_id}/tell")
    async def tell(game_id: str, clip: Clip = None, text: Typed = ""):
        game = game_of(game_id)
        said = await heard(clip, text, "tell", len(game.heard))
        new = []
        if said:
            game.heard.append(said)
            if game.missing:
                budget.check()
                new = game.tell(await brain.judge(game.telling, game.missing, said))
        return {"said": said, "panels": [{"part": i, "scene": game.parts[i].scene} for i in new]}

    @app.post("/api/passages/{game_id}/finish")
    async def finish(game_id: str):
        """The friend draws what the reader skipped, wrongly."""
        game = game_of(game_id)
        if not any(part.told for part in game.parts):
            raise HTTPException(409, "Tell me at least one thing that happened first.")
        gaps = list(game.missing)[:MOST_GAPS]
        fresh = [i for i in gaps if game.parts[i].wrong is None]
        if fresh:
            budget.check()
            await brain.make_up(game, fresh)
        return {"gaps": [{"part": i, "ask": game.parts[i].ask, **game.parts[i].wrong} for i in gaps]}

    @app.post("/api/passages/{game_id}/fix/{part}")
    async def fix(game_id: str, part: int, clip: Clip = None, text: Typed = ""):
        game = game_of(game_id)
        if part not in game.missing:
            raise HTTPException(404, "That panel is already done")
        said = await heard(clip, text, "fix")
        right = False
        if said:
            budget.check()
            right = (await brain.judge(said, {0: game.parts[part]})).get(0, 0) >= SURE
        if right:
            game.parts[part].fixed = True
            game.heard.append(said)
        return {"said": said, "right": right, "scene": game.parts[part].scene if right else None}

    @app.post("/api/passages/{game_id}/reveal/{part}")
    async def reveal(game_id: str, part: int):
        """For a reader who gives up on a panel. It earns nothing."""
        game = game_of(game_id)
        if part >= len(game.parts) or not game.parts[part].wrong:
            raise HTTPException(404, "Nothing to show there")
        return {"text": game.parts[part].text, "scene": game.parts[part].scene}

    @app.post("/api/passages/{game_id}/done")
    async def done(game_id: str):
        game = game_of(game_id)
        # The passage itself is no longer needed, so it goes now.
        game.lines, game.explained = [], {}
        return game.result()

    @app.post("/api/recall")
    async def recall(part: Annotated[str, Form(max_length=200)], clip: Clip = None, text: Typed = ""):
        """Tomorrow's question about something the reader forgot."""
        said = await heard(clip, text, "fix")
        if not said:
            return {"said": "", "right": False}
        budget.check()
        return {"said": said, "right": (await brain.judge(said, {0: Part(part, {}, "")})).get(0, 0) >= SURE}

    @app.post("/api/today")
    async def today(clips: Annotated[list[UploadFile] | None, File()] = None, text: Typed = ""):
        """One minute about the day, turned into a strip."""
        clips = clips or []
        if len(clips) > MOST_CLIPS:
            raise HTTPException(413, "One minute is enough")
        said = " ".join([*await asyncio.gather(*(heard(clip, "", "today", i) for i, clip in enumerate(clips))), text]).strip()
        if len(said.split()) < 4:
            raise HTTPException(422, "Tell me a little more about what you learnt.")
        budget.check()
        recap = recaps.add(Recap(said, await brain.strip(said)))
        return {"id": recap.id, "said": said, "strip": recap.strip}

    @app.post("/api/clubs")
    async def new_club(ask: ClubAsk):
        code, token = clubs.create(ask.club, ask.name)
        return {"member": token, "code": code}

    @app.post("/api/clubs/{code}/join")
    async def join_club(code: str, ask: ClubAsk):
        return {"member": clubs.join(code.strip().upper(), ask.name)}

    @app.get("/api/club")
    async def club(member: Member):
        return clubs.view(member)

    @app.post("/api/club/pages")
    async def share(ask: ShareAsk, member: Member):
        """Send a finished page or strip to the club, once."""
        if not clubs.member(member):
            raise ClubError("Join the club first")
        item = games.get(ask.id) or recaps.get(ask.id)
        if not item:
            raise HTTPException(404, "That page has gone")
        if not item.shared:
            if isinstance(item, Recap):
                clubs.post(member, "recap", "Today's strip", RECAP_POINTS, item.said, item.strip[0]["scene"])
            else:
                drawn = [part.scene for part in item.parts if part.drawn]
                if not drawn:
                    raise ClubError("Tell the page first")
                clubs.post(member, "telling", item.title, item.points, item.telling, drawn[0])
            item.shared = True
        return clubs.view(member)

    @app.get("/")
    async def home():
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
