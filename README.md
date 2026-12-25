# Retold

Read a book in a language you're still learning. Then tell it back out loud, in the mix of languages you think in.

Built for the [Sarvam Year-End Hackathon](https://www.sarvam.ai/year-end-hackathon), track **Read More Books**.

## How it will work

1. **Scan a page** of your book with your phone. Sarvam's Document AI reads it.
2. **Learn the page.** Tap a line to hear it, or to get it explained in Tamil. Hard words get their meaning written above them.
3. **Tell it back** the way you'd tell a friend, in Tanglish. Saaras hears the mix as you speak it, and your voice highlights the page: yellow for the parts you told in English, pink for the parts you told in Tamil.
4. **See what you skipped,** which words you said in Tamil, and how much of your telling was in the book's language. That share should grow page by page.

The planned screens are in [`sketch/`](sketch).

## Where it stands (day 1)

Working and tested:

- `app/sarvam.py`: hears a recording with Saaras v4 in code-mixed mode, and speaks a line with Bulbul v4 Flash.
- `app/mix.py`: splits what was heard into English and Tamil words and works out the English share.

Not built yet: page scanning, the learn and tell screens, and matching a telling to the page. Nothing here has been run against the live Sarvam API yet.

## Setup

You need [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer.

```bash
uv sync
uv run pytest
```

To call Sarvam, copy `.env.example` to `.env` and add a key from [Indus](https://indus.sarvam.ai/key-management). `.env` is ignored by git.

## Sample text

The sketches use the opening of *The Jungle Book* by Rudyard Kipling, which is in the public domain.
