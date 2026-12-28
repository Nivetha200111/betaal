# Betaal

**Read a bit. Tell Betaal. Your book turns into a comic.**

**Try it: https://betaal-production.up.railway.app** Works on a phone or a computer. Best with the sound on.
There is also [an early Android app](https://github.com/Nivetha200111/betaal/releases/tag/android-1.1.1).

In the old Indian tale, a ghost called Betaal tells King Vikram stories, and the king must never speak. Here, Betaal gets *your* book wrong, and you have to speak up.

You put a book down for two weeks, and when you pick it up again you can't remember who anyone is. Betaal keeps your place. After you read a few pages, you tell him what happened, out loud, and your voice draws the next page of that book's comic. Next time you open the book, the story so far is waiting: "Previously, in *How Much Land Does a Man Need?*..."

![Four screens: Betaal, a smoky ghost, hanging upside down beside King Vikram; a comic drawing itself as you talk; a panel Betaal made up; and the finished page](docs/screens.png)

Built for the Sarvam Year-End Hackathon, in the **Read More Books** track.

## How it works

1. **Read.** Scan a page of your book, paste a link to a blog or article, or drop in a PDF or text file. Lost? Tap any line to hear it, get it in plain words, ask "But why?", or get it in one of ten Indian languages.
2. **Tell.** Say what happened in your own words, in any mix of languages. Your voice scribbles in the blank panel, and each moment gets drawn when you pause.
3. **Argue.** Skipped a bit? Betaal draws his own ridiculous version. Shout "No, Betaal!" and tell him what really happened, or just ask.
4. **Win.** Essays, articles and other non-fiction are drawn as ideas instead of scenes. Then Betaal finds something that doesn't seem to add up: "If rivers carry water back to the sea, why doesn't the sea just overflow?" Give him one good reason, out loud, in any language, and he has to give in. How it ended becomes the last panel.
5. **Answer the riddle.** In the old tales, Betaal ends every story with a riddle about right and wrong, and so does he here: "Pahom dreamed the Devil was laughing at his dead body. If a bad dream warned you of danger, would you still take the same risk?" There's no right answer. Your opinion becomes the last panel, or keep quiet and hear what happened to kings who did.
6. **Walk the night road.** You're King Vikram, carrying Betaal from his tree to the yogi's fire. Every page you tell is one of 25 steps. Leave him for three days and he flies back to his tree. One page fetches him again, right where you left off, and your comics are always safe.
7. **See how it works.** Learning something technical? Pieces that explain things become diagrams instead: flowcharts with yes/no turns, loops, side-by-side comparisons, parts of a thing, and bar charts. Every box starts blank and fills in as you explain it out loud. A bar only gets drawn if its number is really in the text.
8. **Pick it back up.** Every book on your shelf has its own comic, with the story so far, in order.
9. **One minute a day.** Say what you read today and get a three-panel strip.
10. **Still remember yesterday?** Pages come back after a day, then three, then a week, with one panel wrong: "Yesterday you told me that Pahom gets a free horse if he's late. Right?" Put him straight and the real panel returns. Miss one and he brings back that same detail the next day, wrong in a new way, until you get it right.
11. **He gets to know you.** Everyone who reads on your phone has their own profile, books and night road. Betaal notices what you skip and asks about that first, doesn't explain the same word twice, starts in the language you prefer, and brings up what you argued before. You can see everything he remembers and make him forget any of it. It stays on your phone.
12. **Hear it in your own voice.** Lend Betaal 14 seconds of your voice and he'll read your finished comic with it, in English or any of the ten languages. The recording is never saved.
13. **Argue with him live.** Finish a comic and call Betaal. He picks up, tells you that you've got it all wrong, and you have 3 minutes to change his mind. Calls go through Sarvam, which keeps a recording, and he says so before you ring.
14. **Read together.** A club's pages add up to one comic, which opens for everyone when it's full. No spoilers: a friend's page stays shut until you've told that one too.

There are no tests, scores to beat or streaks to lose.

## Where Sarvam does the work

| Product | What it does here |
|---|---|
| **Document AI** | Reads the scanned page |
| **Sarvam 105B** | Picks the moments or ideas worth drawing, fills in the diagrams, explains lines, argues with you, invents Betaal's nonsense, and describes each panel |
| **Dictate** | Hears you retell the page: drops the ums, keeps the corrected version when you slip, and spells the book's names right |
| **Saaras v4** | Hears your corrections, arguments, riddle answers and daily minute, in mixed languages, and stands in if Dictate can't be reached |
| **Token Factory** (Gemma 4) | Betaal's backup brain: takes over when Sarvam 105B is down or slow, or when its answers keep failing his checks |
| **Sarvam Prism** | Tells a story from an idea, picks the kind of diagram, checks which way each yes/no arrow goes, works out which parts you told, and decides if your reason beats Betaal |
| **Mayura** | Helps Prism follow mixed languages, and puts explanations into Tamil, Hindi, Telugu, Kannada, Malayalam, Bengali, Marathi, Gujarati, Punjabi or Odia |
| **Content Studio** (instant voice cloning) | Reads your finished comic in your own voice, in English or any of the 10 languages. The recording is used once and never saved |
| **Managed Agents** | Goes and fetches your next book: works out your taste from your shelf, what you said and which books you turned down, searches the web for one that fits it and what you ask for, and brings back a free legal copy when there is one ([`errand.py`](app/errand.py)) |
| **Voice Agents** | Runs the live call: you argue with Betaal about the page out loud, and either of you can cut in. The key stays on the server ([`live.py`](app/live.py)) |
| **Bulbul v4 Flash** | Reads lines and explanations aloud, and voices Betaal |

No image generator draws your comics. The model describes a scene (place, characters, sound effect, speech), and [`kit.js`](app/static/kit.js) draws it in the browser in the same few inks. Diagrams are drawn the same way, by [`charts.js`](app/static/charts.js). Betaal himself is 3D smoke, rendered ahead of time into short see-through loops, because it is too heavy to draw live on a phone. Betaal and King Vikram themselves come from one painting. The code cuts them out of it and [`ink.js`](app/static/ink.js) moves them: his hair, smoke, eyes and jaw.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer.

```bash
git clone https://github.com/Nivetha200111/betaal.git
cd betaal
cp .env.example .env
uv run uvicorn --factory app.main:create_app --port 8000
```

Open http://localhost:8000. Put your key after `SARVAM_API_KEY=` in `.env` to use your own pages. Without a key it runs as a demo: only the two samples work, and sample lines play instead of your voice. You can type to try your own words.

Phones only allow the microphone on `https` pages, so use a tunnel or a deployed link to try it on one.

| Setting | Default | |
|---|---|---|
| `SARVAM_API_KEY` | none | Your Sarvam key |
| `DAILY_CREDITS` | 80 | Most Sarvam credits spent in a day, by everyone together. A page costs about 2 |
| `VISITOR_CREDITS` | 30 | Most credits one connection can spend in a day |
| `VISITOR_HEADER` | none | The header your host puts the visitor's address in, such as `X-Real-IP` |
| `SARVAM_AGENT_KEY`, `_ORG`, `_WORKSPACE`, `_ID` | none | A Sarvam Voice Agents key and agent, for the live call with Betaal. Without them the button is hidden |
| `GOOGLE_CLIENT_ID` | none | A Google sign-in ID, so readers can keep their shelf on every device. Without it sign-in is hidden. The Dockerfile sets Betaal's own, so put yours in its place |
| `LIVE_CREDITS` | 105 | Most credits live calls can spend in a day, counted apart from everything else. A call counts as 10.5 |
| `DATA_DIR` | `data` | Where club pages, signed-in readers' shelves and the day's spending are saved |

Run the tests with `uv run pytest`.

## Put it online

The [`Dockerfile`](Dockerfile) runs anywhere that keeps one server running with a small disk. For [Railway](https://railway.com):

1. Create a project from this GitHub repo.
2. Add a volume mounted at `/data`.
3. Set `SARVAM_API_KEY`, and `VISITOR_HEADER` to `X-Real-IP`.
4. Pick the Singapore region, the closest to India, then generate a domain.
5. Set the health check path to `/api/hello`, so a new version only goes live once it answers.

Run one copy only, because the page someone is on lives in that server's memory. The day's limit resets at midnight in India.

## Copyright and privacy

- **Passages only.** Two pages of a PDF, or about 700 words, is the most it takes.
- **Passages aren't saved.** They stay in memory and are dropped when you finish the page, or after an hour. Recordings aren't saved either, and nor are visitors' addresses. Both are sent to Sarvam to be processed.
- **Full comic pages stay with you.** Sharing sends one panel with the book's name on it. It points people to the book and doesn't replace it.
- **Clubs never see the book's text.** They see your telling, your points and a panel.
- **Your books and their comics stay in your browser**, unless you choose to sign in with Google. Then your shelf is saved on the server too, so your other devices can open it. No name, email or picture from Google is kept, and "Forget me and my books" deletes the saved copy.

The story sample is from Leo Tolstoy's *How Much Land Does a Man Need?*, translated by Louise and Aylmer Maude (1906) and shortened a little. It is in the public domain. The tech sample is our own.
