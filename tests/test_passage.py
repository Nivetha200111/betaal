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


def test_a_heading_becomes_the_title_and_page_numbers_go():
    page = "## The *Ten*-Minute Tea\n\nMeena sold tea.\n\n47"
    assert passage.heading(page) == "The Ten-Minute Tea"
    assert passage.tidy(page) == "Meena sold tea."
    assert passage.heading("No heading here") == "" and passage.tidy("# Only a heading") == "Only a heading"
