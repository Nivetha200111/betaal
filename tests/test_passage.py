import pytest

from app import passage
from app.passage import from_html, sentences, tidy, trim


def test_tidy_keeps_only_running_text():
    page = "# Title\n\n| a | b |\n![x](y.png)\nThe **cat** [sat](http://x.y).\n\n---\n- One thing"
    assert tidy(page) == "The cat sat. One thing"


def test_sentences():
    assert sentences("Mr. Fox ran off. “Stop!” said the hen. Then he hid.") == [
        "Mr. Fox ran off.", "“Stop!” said the hen.", "Then he hid.",
    ]  # fmt: skip
    assert len(sentences("राम घर गया। सीता बाज़ार चली गई।")) == 2


def test_trim_never_returns_nothing():
    assert trim(["one two three"], 2) == (["one two three"], False)
    assert trim(["one two", "three four"], 3) == (["one two"], True)


def test_from_html_reads_the_article():
    html = "<title>Rain</title><nav><p>Home about contact us now please</p></nav><p>It rained all day in the hills.</p><script>x</script><p>Ad</p>"
    assert from_html(html) == ("Rain", "It rained all day in the hills.")


STORY = "The king walked into the dark forest and he did not say a single word to the ghost on his back. "


def test_from_html_reads_old_pages_with_no_paragraph_tags():
    menu = '<td><a href="/">Home</a> <a href="/a">All of my other essays are in this list, so have a look at them</a></td>'
    html = f"<title>Old</title><table><tr>{menu}<td><font>{STORY}<br><br>{STORY}</font></td></tr></table>"
    assert from_html(html) == ("Old", (STORY + STORY).strip())


def test_from_html_keeps_paragraphs_that_are_never_closed():
    assert from_html(f"<h1>Open</h1><p>{STORY}<p>{STORY}<div>Short</div>") == ("Open", (STORY + STORY).strip())


def test_from_html_prefers_the_article_to_the_notices_around_it():
    notice = "<p>We use cookies to make this site work better for you and for everyone.</p>"
    html = f"<title>T</title>{notice}<article><h2>One</h2><p>{STORY * 4}</p></article>{notice}"
    assert from_html(html) == ("T", (STORY * 4).strip())


def test_footnote_marks_go():
    assert from_html("<p>The king[1][22] carried the ghost all night long.</p>")[1] == "The king carried the ghost all night long."


def test_from_html_reads_a_page_wrapped_in_a_form():
    assert from_html(f"<title>T</title><form><p>{STORY * 2}</p></form>") == ("T", (STORY * 2).strip())


def test_a_heading_becomes_the_title_and_page_numbers_go():
    page = "## The *Ten*-Minute Tea\n\nMeena sold tea.\n\n47"
    assert passage.heading(page) == "The Ten-Minute Tea"
    assert passage.tidy(page) == "Meena sold tea."
    assert passage.heading("No heading here") == "" and passage.tidy("# Only a heading") == "Only a heading"


def test_names_are_found_but_first_words_are_not():
    lines = ["Father Wolf woke up. The tiger Shere Khan had left the Waingunga River.", "Then Mowgli saw Shere Khan again."]
    assert passage.names(lines) == ["Wolf", "Shere Khan", "Waingunga River", "Mowgli"]
    assert passage.names(["ONE DAY it rained.", "மழை பெய்தது."]) == []


# Lines of Crime and Punishment, as a scan returns them: a whole page, then the torn edge of the one beside it.
WHOLE = """there was no escaping it. This evening,
however, on coming out into the street, he
became acutely aware of his fears. The heat
in the street was terrible: and the
airlessness, the bustle and the plaster,
scaffolding, bricks, and dust all about him,
and that special Petersburg stench, so
familiar to all who are unable to get out of
town in summer, all worked painfully upon the
gleamed for a moment"""
TORN = "He was hopeless:\nwas afraid of me\nbecause he was\ncontrary; but for\nin an overstrain\nverging on hypo"


@pytest.mark.parametrize("page", [f"{WHOLE}\n\n{TORN}", f"{TORN}\n\n{WHOLE}", f"{WHOLE}\n\n{TORN}\n\nprevaricat"])
def test_the_edge_of_the_facing_page_is_found_and_the_page_is_kept_whole(page):
    assert passage.tidy(passage.without(page, passage.scraps(page))) in (
        passage.tidy(WHOLE),
        passage.tidy(WHOLE) + " prevaricat",
    )


def test_an_ordinary_page_has_no_torn_edge():
    assert passage.scraps(WHOLE) == [] and passage.scraps("") == [] and passage.scraps(TORN) == []
    assert passage.scraps(f'{WHOLE}\n\n"Who is it?"\n"Me."\n\n{WHOLE}') == []


def test_paragraphs_on_one_line_each_only_get_their_ends_checked():
    page = "\n\n".join([passage.tidy(TORN), passage.tidy(WHOLE), passage.tidy(WHOLE)])
    assert passage.scraps(page)[0] == range(0, 1)


@pytest.mark.parametrize(("page", "title", "text"), [
    ("# He lived on a small street in C\n\nHe lived on a small street in Coconut Grove.", "", "He lived on a small street in Coconut Grove."),
    ("# It was seven o'clock\n\nof a very warm evening.", "", "It was seven o'clock of a very warm evening."),
    ("# Mowgli's Brothers\n\nIt was seven o'clock.", "Mowgli's Brothers", "It was seven o'clock."),
    ("# Chapter One\n\n## The Cave\n\nit began.", "Chapter One", "The Cave it began."),
    ("# Alone", "Alone", "Alone"),
])
def test_an_opening_line_is_never_mistaken_for_the_title(page, title, text):
    page = passage.opened(page)
    assert (passage.heading(page), passage.tidy(page)) == (title, text)


@pytest.mark.parametrize(
    ("page", "name", "text"),
    [
        ("CRIME AND PUNISHMENT\n\n## CHAPTER I\n\nOn a hot evening he left.", "Crime and Punishment", "On a hot evening he left."),
        ("12 The Jungle Book\n\nHe ran off.", "The Jungle Book", "He ran off."),
        ("CHAPTER IV\n\nHe ran off.", "", "He ran off."),
        ("He ran off.\n\nThen he slept.", "", "He ran off. Then he slept."),
        ("Yes, Sir!\n\nHe ran off.", "", "Yes, Sir! He ran off."),
        ("On a hot evening\nhe left the house.", "", "On a hot evening he left the house."),
        ("THE END", "", "THE END"),
    ],
)
def test_the_books_name_along_the_top_is_not_part_of_the_story(page, name, text):
    found, rest = passage.running(page)
    assert (found, passage.tidy(rest)) == (name, text)
