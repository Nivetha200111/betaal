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

# A sentence ends at . ! ? or a danda, unless what follows starts in lower case.
_SPLIT = re.compile(r"""(?<=[.!?।])\s+(?=[^\sa-z])|(?<=[.!?।]["”’'])\s+(?=[^\sa-z])""")
_SHORT = re.compile(r"(?:^|\s)(?:Mr|Mrs|Ms|Dr|St|Prof|vs|No|Fig|[A-Z])\.$")


def heading(markdown: str) -> str:
    """The page's first heading, or nothing."""
    found = re.search(r"^#{1,6}\s+(.+)$", markdown, re.MULTILINE)
    return re.sub(r"[*_`#]", "", found[1]).strip()[:60] if found else ""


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
    SKIP = {"script", "style", "nav", "footer", "header", "aside", "form", "noscript", "svg", "button"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.paragraphs: list[str] = []
        self._skip = 0
        self._tag = ""
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        elif tag in ("p", "title", "h1") and not self._skip:
            self._tag, self._text = tag, []

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
        elif tag == self._tag:
            text = re.sub(r"\s+", " ", "".join(self._text)).strip()
            if tag == "p" and len(text.split()) >= 6:
                self.paragraphs.append(text)
            elif tag in ("title", "h1") and text and not self.title:
                self.title = text
            self._tag = ""

    def handle_data(self, data):
        if self._tag and not self._skip:
            self._text.append(data)


def from_html(html: str) -> tuple[str, str]:
    """The title and the running text of an article page."""
    article = _Article()
    article.feed(html)
    return article.title[:120], " ".join(article.paragraphs)
