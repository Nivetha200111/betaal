"""Turn a scan, a pasted text or a web page into one short passage.

Betaal takes passages, never whole books: a passage is capped at about two pages.
"""

import io
import re
from html.parser import HTMLParser

from pypdf import PdfReader
from pypdf.errors import PyPdfError

MAX_WORDS = 700
MAX_PDF_PAGES = 2
MAX_FILE_BYTES = 8_000_000
MOST_NAMES = 40
SCRAP_LINES = 4  # A run of fewer short lines is just the end of a paragraph or a bit of talk.
MOST_SCRAPS = 4

# A sentence ends at . ! ? or a danda, unless what follows starts in lower case.
_SPLIT = re.compile(r"""(?<=[.!?।])\s+(?=[^\sa-z])|(?<=[.!?।]["”’'])\s+(?=[^\sa-z])""")
_SHORT = re.compile(r"(?:^|\s)(?:Mr|Mrs|Ms|Dr|St|Prof|vs|No|Fig|[A-Z])\.$")


def heading(markdown: str) -> str:
    """The page's first heading, or nothing."""
    found = re.search(r"^#{1,6}\s+(.+)$", markdown, re.MULTILINE)
    return re.sub(r"[*_`#]", "", found[1]).strip()[:60] if found else ""


_LITTLE = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"}
_CHAPTER = re.compile(r"^(chapter|part|book|section|act|scene|canto)\b[\s.:]*([ivxlcdm]+|\d+|\w+)?[\s.:]*$", re.I)


def running(markdown: str) -> tuple[str, str]:
    """The book's name printed along the top of a page, and the page without it.

    It stands alone above the text, in capitals or with every big word capitalised, and never ends like a sentence.
    """
    lines = markdown.splitlines()
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first is None or (first + 1 < len(lines) and lines[first + 1].strip()):
        return "", markdown
    line = re.sub(r"^[#*_`\s]+|[*_`\s]+$", "", lines[first])
    name = re.sub(r"^\d+\s+|\s+\d+$", "", line)
    words = name.split()
    big = [word for word in words if word.lower() not in _LITTLE]
    if not 1 <= len(words) <= 8 or not big or name[-1] in ".!?,;:…\"”'’" or not all(word[0].isupper() for word in big):
        return "", markdown
    if not any(other.strip() and not other.lstrip().startswith("#") for other in lines[first + 1 :]):
        return "", markdown  # There is nothing else on the page, so this is the page.
    rest = "\n".join(lines[first + 1 :])
    if _CHAPTER.match(name):
        return "", rest
    if name.isupper():
        words = [word.lower() if i and word.lower() in _LITTLE else word.capitalize() for i, word in enumerate(words)]
    return " ".join(words)[:60], rest


def opened(markdown: str) -> str:
    """The same page, with the first line of its story put back if the scan took it for a heading.

    Big or fancy opening words often come back as a heading, once on their own or again in the text.
    """
    lines = markdown.splitlines()
    for at, line in enumerate(lines):
        if not re.match(r"\s*#{1,6}\s", line):
            continue
        after = next((other for other in range(at + 1, len(lines)) if lines[other].strip()), None)
        if after is None or lines[after].lstrip().startswith("#"):
            continue
        words, following = re.sub(r"^\s*#+\s+|[*_`]", "", line).strip(), re.sub(r"[*_`]", "", lines[after]).strip()
        if len(words.split()) >= 3 and following.lower().startswith(words.lower()):
            lines[at] = ""  # It's there in full on the next line.
        elif following[:1].islower() and words[-1:] not in ".!?:":
            lines[at], lines[after] = "", f"{words} {following}"
    return "\n".join(lines)


def scraps(markdown: str) -> list[range]:
    """Runs of lines that may be the cut-off edge of the facing page: far shorter than the page's own lines.

    A poem or some quick talk can look the same, so these are only worth a closer look.
    """
    lines = [line.strip() for line in markdown.splitlines()]
    full = [len(line) for line in lines if line]
    if not full:
        return []
    # Half of the page's letters sit in lines at least this long.
    usual, seen = 0, 0
    for size in sorted(full, reverse=True):
        usual, seen = size, seen + size
        if seen * 2 >= sum(full):
            break
    short = lambda at: len(lines[at]) < usual * 0.7  # noqa: E731
    blocks: list[list[int]] = [[]]
    for at, line in enumerate(lines):
        if line:
            blocks[-1].append(at)
        elif blocks[-1]:
            blocks.append([])
    found: list[range] = []
    for block in filter(None, blocks):
        run: list[int] = []
        for at in [*block, None]:
            if at is not None and short(at):
                run.append(at)
                continue
            # A torn edge can have gaps in it, so a few short lines right after a run belong to it too.
            whole = len(run) == len(block)
            if len(run) >= SCRAP_LINES:
                found.append(range(run[0], run[-1] + 1))
            elif whole and run and found and not any(lines[found[-1].stop : run[0]]):
                found[-1] = range(found[-1].start, run[-1] + 1)
            run = []
    if usual > 120:
        # Each paragraph came as one long line, so only the first and the last can be from another page.
        whole = [at for at, line in enumerate(lines) if line]
        ends = [whole[0], whole[-1]] if len(whole) > 2 else []
        found += [range(at, at + 1) for at in ends if len(lines[at].split()) >= 8 and not any(at in run for run in found)]
    return found[:MOST_SCRAPS]


def without(markdown: str, runs: list[range]) -> str:
    gone = {at for run in runs for at in run}
    return "\n".join(line for at, line in enumerate(markdown.splitlines()) if at not in gone)


def fit(lines: list[str], most: int) -> str:
    """As many whole lines as fit, so nothing stops in the middle of a sentence."""
    kept = ""
    for line in lines:
        line = line.strip() if line.strip()[-1:] in tuple(".!?।…\"'”’") else f"{line.strip()}."
        if len(kept) + len(line) + 1 > most:
            break
        kept = f"{kept} {line}".strip()
    return kept or " ".join(lines)[:most]


def tidy(markdown: str) -> str:
    """Plain running text from Markdown: no tables, pictures, headings, page numbers or marks."""
    kept = []
    lines = [line.strip() for line in markdown.splitlines()]
    body = [line for line in lines if not re.match(r"#{1,6}\s", line)]
    # A page read as nothing but headings still has something to say.
    for line in body if any(body) else lines:
        if not line or line.startswith("|") or line.startswith("![") or set(line) <= set("-=*_ ") or line.isdigit():
            continue
        line = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", line)
        line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
        line = re.sub(r"<[^>]+>", "", line)
        line = re.sub(r"^(#{1,6}|>|[-*+]|\d+[.)])\s+", "", line)
        line = re.sub(r"(\*\*|__|\*|_|`)", "", line)
        kept.append(line)
    return re.sub(r"\s+", " ", " ".join(kept)).strip()


def sentences(text: str) -> list[str]:
    found: list[str] = []
    for piece in _SPLIT.split(re.sub(r"\s+", " ", text).strip()):
        piece = piece.strip()
        if not piece:
            continue
        # A stray fragment such as "p. 12" belongs with the sentence before it.
        if found and (len(piece.split()) < 3 or _SHORT.search(found[-1])):
            found[-1] += " " + piece
        else:
            found.append(piece)
    return found


def trim(lines: list[str], limit: int = MAX_WORDS) -> tuple[list[str], bool]:
    """The sentences that fit in one passage, and whether any were left out."""
    kept, words = [], 0
    for line in lines:
        words += len(line.split())
        if kept and words > limit:
            return kept, True
        kept.append(line)
    return kept, False


def pdf_pages(data: bytes) -> int:
    """How many pages a PDF has. 0 means it can't be opened."""
    try:
        return len(PdfReader(io.BytesIO(data)).pages)
    except (PyPdfError, ValueError, KeyError, TypeError, AttributeError, RecursionError, OSError):
        return 0


class _Article(HTMLParser):
    """Collects an article's blocks of text, with or without paragraph tags."""

    NEVER = {"script", "style", "noscript", "svg", "button", "template", "select", "textarea"}
    AROUND = {"nav", "footer", "header", "aside", "form"}
    HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
    BLOCKS = {"p", "div", "section", "article", "main", "table", "tr", "td", "ul", "ol", "li", "dl", "dt", "dd"}
    BLOCKS |= {"blockquote", "pre", "figure", "figcaption", "center", "hr", "body"} | HEADINGS

    def __init__(self, skip: set[str]):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.blocks: list[tuple[str, bool, str]] = []  # Its tag, whether it's inside the article, and its text.
        self._skip, self._skipped, self._inside, self._linked, self._breaks = skip, 0, 0, 0, 0
        self._tag, self._text, self._link_letters = "", [], 0

    def _flush(self, tag: str = "") -> None:
        text = re.sub(r"\s+", " ", "".join(self._text)).strip()
        if self._tag in ("title", "h1"):
            self.title = self.title or text
        elif self._tag not in self.HEADINGS and len(text.split()) >= (6 if self._tag == "p" else 12):
            # A block that is mostly links is a menu, not something to read.
            if self._link_letters * 2 < len(text):
                self.blocks.append((self._tag, self._inside > 0, text))
        self._tag, self._text, self._link_letters, self._breaks = tag, [], 0, 0

    def handle_starttag(self, tag, attrs):
        if tag in self._skip:
            self._skipped += 1
        elif self._skipped:
            return
        elif tag in self.BLOCKS or tag == "title":
            self._flush(tag)
            self._inside += tag in ("article", "main")
        elif tag == "br":
            # Older pages end a paragraph with two line breaks.
            self._breaks += 1
            self._text.append(" ")
            if self._breaks > 1:
                self._flush(self._tag)
        elif tag == "a":
            self._linked += 1

    def handle_endtag(self, tag):
        if tag in self._skip:
            self._skipped = max(0, self._skipped - 1)
        elif self._skipped:
            return
        elif tag in self.BLOCKS or tag == "title":
            self._flush()
            self._inside = max(0, self._inside - (tag in ("article", "main")))
        elif tag == "a":
            self._linked = max(0, self._linked - 1)

    def handle_data(self, data):
        if self._skipped:
            return
        self._text.append(data)
        if data.strip():
            self._breaks = 0
            self._link_letters += len(data) if self._linked else 0


def _words(texts: list[str]) -> int:
    return sum(len(text.split()) for text in texts)


def _read(html: str, skip: set[str]) -> tuple[str, list[str]]:
    article = _Article(skip)
    article.feed(html)
    article.close()
    article._flush()
    inside = [text for tag, within, text in article.blocks if tag == "p" and within]
    paragraphs = [text for tag, _, text in article.blocks if tag == "p"]
    everything = [text for _, _, text in article.blocks]
    best = inside if _words(inside) >= 60 else paragraphs
    # Most of the text sits outside paragraph tags, so what's in them is a notice or a caption.
    if _words(best) < 60 or _words(everything) > 4 * _words(paragraphs):
        best = everything
    return article.title, best


def from_html(html: str) -> tuple[str, str]:
    """The title and the running text of an article page."""
    title, texts = _read(html, _Article.NEVER | _Article.AROUND)
    if _words(texts) < 25:
        # Some sites wrap the whole page in a form, or never close their menu.
        wider = _read(html, _Article.NEVER)
        title, texts = wider if _words(wider[1]) >= 25 else (title, texts)
    return title[:120], re.sub(r"\[\d+\]", "", " ".join(texts))  # Without footnote marks such as [12].


def names(lines: list[str]) -> list[str]:
    """The people and places in a passage: words with a capital that don't start a sentence."""
    found = re.findall(r"(?<=[a-z,;] )[A-Z][a-z]{2,}(?:[ -][A-Z][a-z]+)*", " ".join(lines))
    return list(dict.fromkeys(name for name in found if len(name) <= 40))[:MOST_NAMES]
