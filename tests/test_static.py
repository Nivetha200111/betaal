import re
from pathlib import Path

STATIC = Path(__file__).parents[1] / "app" / "static"


def test_key_handlers_never_return_a_value():
    """`onkeydown = (e) => e.key === "Enter" && send()` returns false for every other key, which cancels all typing."""
    for script in STATIC.glob("*.js"):
        assert not re.findall(r"\bonkey\w+\s*=\s*(?:async\s*)?\(?\w*\)?\s*=>\s*(?!\s*\{)", script.read_text()), script.name
