# Retold

**You forget most of what you read. Tell it to a friend and it sticks.**

Read a passage, then tell it back out loud. Every part you remember is drawn as a panel in your own comic. Every part you forget stays blank, so your friend fills it with nonsense until you put them right.

![Four screens: a friend whose head is an empty speech balloon, a comic drawing itself as you talk, a made-up ghost panel, and the finished comic](docs/screens.png)

Built for the Sarvam Year-End Hackathon, in the **Read More Books** track.

## How it works

1. **Read.** Scan a page, paste a link, or drop in a PDF or text file. Tap any line to hear it, get it in plain words, ask "But why?", or get it in one of ten Indian languages.
2. **Tell.** Talk in your own words, in any mix of languages. Your voice scribbles in the blank panel, and each part you remember gets drawn when you pause.
3. **Fix.** Skipped something? Your friend makes it up. Say what really happened to redraw the panel.
4. **Remember.** What you forgot comes back as a question the next day. You can also take one minute to say what you learnt today and get a comic strip.
5. **Read together.** A club's pages add up to one comic, which opens for everyone when it's full. A friend's page stays locked until you've told that passage too.

At the start it asks what you're reading for: exams, work, a new language or yourself. That changes what it asks you to remember and how it explains things.

## Where Sarvam does the work

| Product | What it does here |
|---|---|
| **Document AI** | Reads the scanned page |
| **Sarvam 105B** | Picks what's worth remembering, explains lines, invents the friend's nonsense, and describes each panel |
| **Saaras v4** | Hears the telling, in mixed languages |
| **Sarvam Prism** | Decides which parts you really told |
| **Mayura** | Helps Prism follow mixed languages, and puts explanations into Tamil, Hindi, Telugu, Kannada, Malayalam, Bengali, Marathi, Gujarati, Punjabi or Odia |
| **Bulbul v4 Flash** | Reads lines and explanations aloud, and voices the friend |

No image generator is involved. The model describes a scene (place, characters, sound effect, speech), and [`kit.js`](app/static/kit.js) draws it in the browser in the same few inks.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer.

```bash
git clone https://github.com/Nivetha200111/retold.git
cd retold
cp .env.example .env
uv run uvicorn --factory app.main:create_app --port 8000
```

Open http://localhost:8000. Put your key after `SARVAM_API_KEY=` in `.env` to use your own pages. Without a key it runs as a demo: only the sample passage works, and sample lines play instead of your voice. You can type to try your own words.

Phones only allow the microphone on `https` pages, so use a tunnel or a deployed link to try it on one.

| Setting | Default | |
|---|---|---|
| `SARVAM_API_KEY` | none | Your Sarvam key |
| `DAILY_CREDITS` | 80 | Most Sarvam credits spent in a day, by everyone together. A page costs about 2 |
| `VISITOR_CREDITS` | 30 | Most credits one connection can spend in a day |
| `VISITOR_HEADER` | none | The header your host puts the visitor's address in, such as `X-Real-IP` |
| `DATA_DIR` | `data` | Where club pages and the day's spending are saved |

Run the tests with `uv run pytest`.

## Put it online

The [`Dockerfile`](Dockerfile) runs anywhere that keeps one server running with a small disk. For [Railway](https://railway.com), which reads [`railway.json`](railway.json):

1. Create a project from this GitHub repo.
2. Add a volume mounted at `/data`.
3. Set `SARVAM_API_KEY`, and `VISITOR_HEADER` to `X-Real-IP`.
4. Pick the Singapore region, the closest to India, then generate a domain.

Run one copy only, because the page someone is on lives in that server's memory. The day's limit resets at midnight in India.

## Copyright and privacy

- **Passages only.** Two pages of a PDF, or about 700 words, is the most it takes.
- **Passages aren't saved.** They stay in memory and are dropped when you finish the page, or after an hour. Recordings aren't saved either, and nor are visitors' addresses. Both are sent to Sarvam to be processed.
- **Clubs never see the book's text.** They see your telling, your points and a panel.
- **Your progress stays in your browser,** including tomorrow's questions.

The sample is from *The Jungle Book* by Rudyard Kipling (1894), which is in the public domain.
