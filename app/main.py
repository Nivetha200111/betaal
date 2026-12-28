"""Betaal: tell him about your book as you read it, and it becomes that book's comic."""

import asyncio
import io
import os
import wave
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from dotenv import load_dotenv
from fastapi import Cookie, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import links, passage, reader, scenes
from .accounts import STAYS, AccountError, Accounts, Google
from .brain import GLOAT, HUSH, SAMPLE, Brain, DemoBrain, ended
from .budget import Budget, SpentError, visitor, visitor_from
from .clubs import ClubError, Clubs
from .errand import PRICE as ERRAND_PRICE
from .errand import Errand
from .game import RECAP_POINTS, Game, Part, Recap, Shelf
from .live import MINUTES, PRICE, Live, cut
from .samples import STORY_TWO, TECH
from .sarvam import ENGLISH, LANGUAGES, WAV_BYTES_PER_SECOND, Sarvam, SarvamError

STATIC = Path(__file__).parent / "static"
MOST_GAPS = 2  # How many forgotten parts Betaal makes up before the page is finished.
MOST_CLIPS = 4
MAX_WAV_BYTES = 960_000
MAX_REQUEST_BYTES = passage.MAX_FILE_BYTES + 100_000

TROUBLE = {
    "key": "That needs a Sarvam key. The samples work without one.",
    "scan": "I couldn't read that page. Try a sharper photo, or paste the text.",
    "hear": "I didn't catch that. Say it again?",
    "speak": "I lost my voice for a second. Try again.",
    "borrow": "I couldn't copy your voice from that. Try somewhere quieter, with only you talking.",
    "judge": "I lost track of the story. Say that bit again?",
    "translate": "I couldn't put that in your language. Try again.",
    "think": "My brain froze. Try again.",
    "fetch": "I got lost on the way to the library. Send me again?",
    "live": "I can't come down for a chat right now. Try again in a bit.",
}
LIVE_HOST = "wss://apps.sarvam.ai"
LOCAL = ("localhost", "127.0.0.1")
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
    argue: int | None = Field(None, ge=0)
    how: Literal["read", "simple", "why"] = "read"
    language: str = ENGLISH


class Told(BaseModel):
    text: str = Field(min_length=3, max_length=200)
    ask: str = Field("What happened here?", max_length=200)


class RecallAsk(BaseModel):
    """A page this reader told before, from their own phone, and the panel Betaal should get wrong."""

    title: str = Field("", max_length=60)
    parts: list[Told] = Field(min_length=1, max_length=8)
    part: int = Field(ge=0)
    when: Literal["just now", "yesterday", "the other day"] = "yesterday"
    before: str = Field("", max_length=400)  # What he said last time, if the reader missed this one before.
    mind: str = Field("", max_length=6000)


class SignIn(BaseModel):
    credential: str = Field(min_length=20, max_length=5000)


class Save(BaseModel):
    who: str = Field(max_length=64)
    rev: int = Field(ge=0)
    shelf: dict


class Shelved(BaseModel):
    """One book on the reader's shelf, and how it went."""

    title: str = Field(max_length=60)
    pages: int = Field(0, ge=0, le=80)
    about: str = Field("", max_length=300)
    now: bool = False


class Brought(BaseModel):
    """A book Betaal brought before, and what the reader made of it."""

    title: str = Field(max_length=120)
    author: str = Field("", max_length=80)
    said: str = Field("", max_length=30)


class ErrandAsk(BaseModel):
    """What Betaal knows about a reader when they send him for their next book."""

    read: list[Annotated[str, Field(max_length=60)] | Shelved] = Field(default_factory=list, max_length=20)
    brought: list[Brought] = Field(default_factory=list, max_length=20)
    moods: list[Annotated[str, Field(max_length=30)]] = Field(default_factory=list, max_length=8)
    mood: str = Field("", max_length=120)
    mind: str = Field("", max_length=6000)


class ClubAsk(BaseModel):
    club: str = Field("", max_length=60)
    name: str = Field(max_length=60)


class ShareAsk(BaseModel):
    id: str


Clip = Annotated[UploadFile | None, File()]
Typed = Annotated[str, Form(max_length=2000)]
Mind = Annotated[str, Form(max_length=6000)]  # What the phone remembers about this reader. See reader.py.
# What Google's sign-in button needs, and nothing more.
GSI = "https://accounts.google.com/gsi/"
CSP_GOOGLE = (
    CSP.replace("style-src 'self'", f"style-src 'self' {GSI}style").replace("connect-src 'self'", f"connect-src 'self' {GSI}")
    + f"; script-src 'self' {GSI}client; frame-src {GSI}"
)
Member = Annotated[str, Header(alias="X-Member")]
Device = Annotated[str, Cookie(alias="betaal_device")]


def create_app(
    brain: Brain | None = None, clubs: Clubs | None = None, budget: Budget | None = None, live: Live | None = None,
    errand: Errand | None = None, google: Google | None = None, accounts: Accounts | None = None,
) -> FastAPI:
    load_dotenv()
    folder = Path(os.getenv("DATA_DIR", "data"))
    if clubs is None or budget is None:
        folder.mkdir(parents=True, exist_ok=True)
    purse = folder / "chats.db" if budget is None else ":memory:"
    clubs = clubs or Clubs(folder / "clubs.db")
    budget = budget or Budget(
        folder / "budget.db", float(os.getenv("DAILY_CREDITS", "80")), float(os.getenv("VISITOR_CREDITS", "30"))
    )
    live = live or Live.from_env()
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    google = google or (Google(client_id) if client_id else None)  # Without it, sign-in simply isn't offered.
    accounts = accounts or Accounts(folder / "accounts.db" if google and folder.is_dir() else ":memory:")
    # Live chats have their own cap, so they can never use up the credits everything else needs.
    chats = Budget(purse if live else ":memory:", float(os.getenv("LIVE_CREDITS", "105")), PRICE * 2)
    if brain is None:
        key = os.getenv("SARVAM_API_KEY", "").strip()
        if key:
            sarvam = Sarvam(key)
            sarvam.spend = budget.spend
            brain = Brain(sarvam)
            errand = errand or Errand(key)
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
        accounts.close()
        budget.close()
        chats.close()
        if errand:
            await errand.close()
        if live:
            await live.close()

    app = FastAPI(title="Betaal", lifespan=life, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        address = request.headers.get(address_header, "") if address_header else ""
        visitor.set(visitor_from(address or (request.client.host if request.client else "")))
        size = request.headers.get("content-length", "")
        if request.method in ("POST", "PUT") and not size.isdigit():
            response = JSONResponse({"detail": "Say how big that is"}, 411)
        elif size.isdigit() and int(size) > MAX_REQUEST_BYTES:
            response = JSONResponse({"detail": "That file is too big. One page is plenty."}, 413)
        else:
            response = await call_next(request)
        rules = CSP_GOOGLE if google else CSP
        response.headers["Content-Security-Policy"] = rules.replace("connect-src", f"connect-src {LIVE_HOST}") if live else rules
        response.headers["X-Content-Type-Options"] = "nosniff"
        # Google's button checks which site it is on, so it has to be told the site's address, though never the page's.
        here = request.url.hostname in LOCAL
        response.headers["Referrer-Policy"] = (
            "no-referrer" if not google else "no-referrer-when-downgrade" if here else "strict-origin-when-cross-origin"
        )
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

    @app.exception_handler(AccountError)
    async def account_trouble(_: Request, error: AccountError):
        return JSONResponse({"detail": str(error)}, error.status)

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

    async def heard(clip: UploadFile | None, text: str, what: str, turn: int = 0, names: list[str] | None = None) -> str:
        """What the reader said out loud, or typed."""
        if clip is None:
            return " ".join(text.split())
        audio = await clip.read(MAX_WAV_BYTES + 1)
        check_wav(audio)
        budget.check()
        return await brain.hear(audio, what, turn, names)

    @app.get("/api/hello")
    async def hello():
        return {
            "demo": brain.demo, "live": bool(live), "errand": bool(errand), "google": google.client_id if google else "",
            "languages": {code: name for code, (name, _) in LANGUAGES.items()},
        }

    @app.post("/api/account")
    async def sign_in(ask: SignIn, request: Request, response: Response):
        """Turns Google's word for who this is into their shelf, on this device."""
        if not google:
            raise HTTPException(404, "Signing in isn't set up here")
        who = await google.who(ask.credential)
        response.set_cookie(
            "betaal_device", accounts.sign_in(who), max_age=STAYS, path="/api/account", httponly=True, samesite="lax",
            secure=request.url.hostname not in LOCAL,
        )
        return accounts.shelf(who)

    @app.get("/api/account")
    async def my_shelf(device: Device = ""):
        return accounts.shelf(accounts.reader(device))

    @app.put("/api/account")
    async def save_shelf(ask: Save, device: Device = ""):
        """Saves the shelf. If another device got there first, it hands back what that one saved, to be put together."""
        who = accounts.reader(device)
        if ask.who != who:  # Someone else has signed in on this browser since.
            raise AccountError("Someone else is signed in here. Sign in again.")
        rev = await asyncio.to_thread(accounts.save, who, ask.shelf, ask.rev)
        return {"rev": rev} if rev else JSONResponse(accounts.shelf(who), 409)

    @app.post("/api/account/out")
    async def sign_out(response: Response, device: Device = ""):
        accounts.sign_out(device)
        response.delete_cookie("betaal_device", path="/api/account")
        return {}

    @app.delete("/api/account")
    async def forget_me(response: Response, device: Device = ""):
        accounts.forget(accounts.reader(device))
        response.delete_cookie("betaal_device", path="/api/account")
        return {}

    @app.post("/api/passages")
    async def new_passage(
        file: Annotated[UploadFile | None, File()] = None,
        url: Annotated[str, Form(max_length=2000)] = "",
        text: Annotated[str, Form(max_length=200_000)] = "",
        sample: Annotated[Literal["", "story", "story2", "tech"], Form()] = "",
        mind: Mind = "",
    ):
        title = ""
        if sample:
            lines, trimmed = list({"tech": TECH, "story2": STORY_TWO}.get(sample, SAMPLE)), False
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
                    name, page = passage.running(await brain.read_page(kind[0], data, kind[1], pages))
                    page = passage.opened(page)
                    title, text = name or passage.heading(page), passage.tidy(page)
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
        ideas, gentle, kind = await brain.kind(lines)
        if kind and (drawn := await brain.diagram(lines, kind)):
            chart, parts = drawn
            named = chart["title"]
        else:
            chart = None
            named, parts = await brain.parts(lines, ideas)
        game = games.add(Game(title or named, lines, parts, trimmed, ideas, gentle, chart=chart, reader=reader.read(mind)))
        shown = {"id": game.id, "title": game.title, "lines": lines, "trimmed": trimmed, "count": len(parts)}
        return {**shown, "ideas": ideas, "argues": game.argues, "chart": chart}

    @app.post("/api/recalls")
    async def recall(ask: RecallAsk):
        """Betaal misremembers one panel of an old page. Setting him straight works like any other panel he got wrong."""
        if ask.part >= len(ask.parts):
            raise HTTPException(404, "That panel isn't there")
        budget.check()
        parts = [Part(one.text, scenes.clean({"sound": "AHA!"}), one.ask, told=i != ask.part) for i, one in enumerate(ask.parts)]
        game = games.add(Game(ask.title, [one.text for one in ask.parts], parts, reader=reader.read(ask.mind)))
        await brain.slip(game, ask.part, ask.when, ask.before)
        return {"id": game.id, "part": ask.part, "ask": parts[ask.part].ask, **parts[ask.part].wrong}

    async def explained(game: Game, line: int, how: str, language: str) -> dict:
        said = line_of(game, line)
        key = (line, how, language)
        if key not in game.explained:
            if language == ENGLISH:
                budget.check()
                ask = brain.reason if how == "why" else brain.explain
                game.explained[key] = await ask(said, " ".join(game.lines), game.reader)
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
        """Read out a line, its explanation, or what Betaal made up. Never any other text."""
        game, language, friend = game_of(game_id), language_of(ask.language), False
        if ask.part is not None:
            wrong = game.parts[ask.part].wrong if ask.part < len(game.parts) else None
            if not wrong:
                raise HTTPException(404, "Nothing to say there")
            text, language, friend = wrong["line"], ENGLISH, True
        elif ask.argue is not None:
            if not game.quarrel or ask.argue >= len(game.quarrel.lines):
                raise HTTPException(404, "Nothing to say there")
            text, language, friend = game.quarrel.lines[ask.argue], ENGLISH, True
        elif ask.line is None:
            raise HTTPException(422, "Say which line")
        elif ask.how == "read":
            text, language = line_of(game, ask.line), ENGLISH
        else:
            text, friend = (await explained(game, ask.line, ask.how, language))["text"], True
        budget.check()
        return Response(await brain.speak(text, language, friend), media_type="audio/mpeg")

    @app.post("/api/passages/{game_id}/tell")
    async def tell(game_id: str, clip: Clip = None, text: Typed = ""):
        game = game_of(game_id)
        said = await heard(clip, text, "tell", len(game.heard), passage.names(game.lines))
        new = []
        if said:
            game.heard.append(said)
            if game.missing:
                budget.check()
                new = game.tell(await brain.judge(game.telling, game.missing, said, " ".join(game.lines)))
        return {"said": said, "panels": [{"part": i, "scene": game.parts[i].scene} for i in new]}

    @app.post("/api/passages/{game_id}/finish")
    async def finish(game_id: str):
        """Betaal draws what the reader skipped, wrongly."""
        game = game_of(game_id)
        if not any(part.told for part in game.parts):
            raise HTTPException(409, "Tell me at least one thing first.")
        gaps = [] if game.gentle else game.gaps(MOST_GAPS)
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
            right = await brain.right(said, game.parts[part], " ".join(game.lines))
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

    def quarrel_of(game: Game) -> dict:
        """Where the argument stands. `turn` is the line Betaal said last."""
        quarrel = game.quarrel
        shown = {"line": quarrel.lines[-1], "turn": len(quarrel.lines) - 1, "ended": quarrel.ended, "riddle": quarrel.riddle}
        return {**shown, "scene": quarrel.scene or game.disputed().scene}

    def arguing(game_id: str) -> Game:
        game = game_of(game_id)
        if not game.quarrel or game.quarrel.ended:
            raise HTTPException(404, "That argument is over")
        return game

    @app.post("/api/passages/{game_id}/argue")
    async def argue(game_id: str):
        """Betaal doesn't believe a word of it, or has a riddle about it."""
        game = game_of(game_id)
        if not game.argues or not game.lines:
            raise HTTPException(404, "Nothing to argue about")
        if not game.quarrel:
            budget.check()
            game.quarrel = await brain.argue(game)
        return quarrel_of(game)

    @app.post("/api/passages/{game_id}/answer")
    async def answer(game_id: str, clip: Clip = None, text: Typed = ""):
        game = arguing(game_id)
        said = await heard(clip, text, "fix")
        if said:
            budget.check()
            await brain.answer(game.quarrel, said, game.reader)
            if game.quarrel.ended == "won":
                game.heard.append(said)
        return {"said": said, **quarrel_of(game)}

    @app.post("/api/passages/{game_id}/concede")
    async def concede(game_id: str):
        """The reader agrees with Betaal. He'll never let them forget it."""
        game = arguing(game_id)
        if game.quarrel.riddle:
            game.quarrel.end("lost", HUSH, ended("The king kept quiet.", "tense"))
        else:
            game.quarrel.end("lost", GLOAT, ended("Betaal wins this one.", "happy"))
        return quarrel_of(game)

    @app.post("/api/passages/{game_id}/done")
    async def done(game_id: str):
        game = game_of(game_id)
        # The passage itself is no longer needed, so it goes now.
        game.lines, game.explained = [], {}
        return game.result()

    @app.post("/api/passages/{game_id}/my-voice")
    async def my_voice(game_id: str, clip: Annotated[UploadFile, File()], language: Annotated[str, Form()] = ENGLISH):
        """The finished comic, read in the reader's own voice. The recording is used once and never written down."""
        game = game_of(game_id)
        language = language_of(language)
        if not any(part.drawn for part in game.parts):
            raise HTTPException(409, "Finish your comic first.")
        sample = await clip.read(MAX_WAV_BYTES + 1)
        check_wav(sample)
        if len(sample) < 5 * WAV_BYTES_PER_SECOND:
            raise HTTPException(422, "I need a bit more than that. Read it all out loud.")
        if len(sample) > 15 * WAV_BYTES_PER_SECOND:
            raise HTTPException(413, "That was too long. 15 seconds is plenty.")
        budget.check()
        return Response(await brain.borrow([part.text for part in game.parts], sample, language), media_type="audio/mpeg")

    def talkable(game_id: str) -> Game:
        """The page a live chat is about, if there is one to be had."""
        game = game_of(game_id)
        if not live or not game.argues:
            raise HTTPException(404, "I'd rather not argue about this one.")
        if not any(part.drawn for part in game.parts):
            raise HTTPException(409, "Finish your comic first.")
        try:
            chats.check()
        except SpentError:
            raise HTTPException(429, "I've talked myself hoarse for today. Come back tomorrow.") from None
        return game

    @app.post("/api/passages/{game_id}/live")
    async def before_a_chat(game_id: str):
        """What Betaal knows when he picks up: his own short version of the page, never the book's words."""
        game = talkable(game_id)
        know = {
            "user_name": game.reader.name or "O King",
            "title": game.title or "this page",
            "page": cut(" ".join(part.text for part in game.parts)),
            "told": cut(game.telling, 200) or "Nothing yet.",
        }
        return {"org": live.org, "workspace": live.workspace, "agent": live.agent, "minutes": MINUTES, "know": know}

    @app.get("/api/live/{game_id}/orgs/{_org}/workspaces/{_workspace}/apps/{_agent}/url")
    async def door(game_id: str, _org: str, _workspace: str, _agent: str):
        """Sarvam's web kit asks here instead of asking Sarvam, so the key stays on the server."""
        talkable(game_id)
        found = await live.door()
        chats.spend(PRICE)
        return found

    @app.post("/api/errand")
    async def fetch_a_book(ask: ErrandAsk):
        """Betaal goes looking for the reader's next book. He can be gone for half a minute."""
        if not errand:
            raise SarvamError("key", "needs a Sarvam key")
        budget.check()
        views = reader.read(ask.mind).views
        shelf = [Shelved(title=one) if isinstance(one, str) else one for one in ask.read]
        shelf = [(title, one) for one in shelf if (title := reader.plain(one.title, 60))]
        brought = [(title, one) for one in ask.brought if (title := reader.plain(one.title, 120))]
        wishes = [wish for wish in (reader.plain(one, 120) for one in [*ask.moods, ask.mood]) if wish]
        about = ["Their shelf, oldest first:" if shelf else "Their shelf is empty."]
        for title, one in shelf:
            told = f", told you {one.pages} page{'s' * (one.pages != 1)} of it" if one.pages else ""
            what = reader.plain(one.about, 300)
            about.append(f"- {title}{told}{', reading it now' if one.now else ''}{f'. What they told you: {what}' if what else ''}")
        if views:
            about.append(f"Their own opinions: {' / '.join(views)}")
        if brought:
            about.append("Books you brought them before:")
        for title, one in brought:
            by, said = reader.plain(one.author, 80), reader.plain(one.said, 30)
            about.append(f"- {title}{f' by {by}' if by else ''}: {said or 'no answer'}")
        about.append(f"What they want this time: {'; '.join(wishes) or 'anything they would love'}")
        budget.spend(ERRAND_PRICE)  # The trip costs credits, whether or not he finds anything.
        return await errand.run("\n".join(about), [title for title, _ in shelf], [title for title, _ in brought])

    @app.post("/api/today")
    async def today(clips: Annotated[list[UploadFile] | None, File()] = None, text: Typed = ""):
        """One minute about the day's reading, turned into a strip."""
        clips = clips or []
        if len(clips) > MOST_CLIPS:
            raise HTTPException(413, "One minute is enough")
        said = " ".join([*await asyncio.gather(*(heard(clip, "", "today", i) for i, clip in enumerate(clips))), text]).strip()
        if len(said.split()) < 4:
            raise HTTPException(422, "Tell me a little more about what you read.")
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

    @app.get("/try")
    async def first_time_reader():
        return FileResponse(STATIC / "try.html")

    @app.get("/privacy")
    async def privacy():
        return FileResponse(STATIC / "privacy.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
