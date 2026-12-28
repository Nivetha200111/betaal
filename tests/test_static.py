import re
from pathlib import Path

STATIC = Path(__file__).parents[1] / "app" / "static"


def test_key_handlers_never_return_a_value():
    """`onkeydown = (e) => e.key === "Enter" && send()` returns false for every other key, which cancels all typing."""
    for script in STATIC.glob("*.js"):
        assert not re.findall(r"\bonkey\w+\s*=\s*(?:async\s*)?\(?\w*\)?\s*=>\s*(?!\s*\{)", script.read_text()), script.name


def test_scripts_never_overwrite_a_colour():
    """The finished comic once set --note, the paper colour, to a height, and every pop-up there turned see-through."""
    named = set(re.findall(r"(--[\w-]+):\s*#", (STATIC / "style.css").read_text()))
    assert "--note" in named
    for script in STATIC.glob("*.js"):
        assert not named & set(re.findall(r"setProperty\(\s*[\"'](--[\w-]+)", script.read_text())), script.name
