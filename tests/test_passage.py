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
