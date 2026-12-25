from app.mix import english_share, pieces


def test_words_are_tagged_by_script():
    tagged = [(p.text, p.lang) for p in pieces("Shere Khan அவன வேட்டையாட வந்தான்")]
    assert tagged == [
        ("Shere", "en"),
        ("Khan", "en"),
        ("அவன", "ta"),
        ("வேட்டையாட", "ta"),
        ("வந்தான்", "ta"),
    ]


def test_tamil_ending_on_an_english_word_is_not_a_word():
    found = pieces("Father Wolf-ஓட குகைக்கு")
    assert [(p.text, p.counts) for p in found] == [
        ("Father", True),
        ("Wolf", True),
        ("ஓட", False),
        ("குகைக்கு", True),
    ]
    assert english_share("Father Wolf-ஓட குகைக்கு") == 2 / 3


def test_share_counts_words_not_letters():
    assert english_share("Father Wolf சொன்னாரு, time to hunt") == 5 / 6


def test_apostrophes_stay_inside_one_word():
    assert [p.text for p in pieces("his day's rest")] == ["his", "day's", "rest"]


def test_positions_point_back_into_the_telling():
    heard = "but Mother Wolf விடல"
    assert all(heard[p.start : p.end] == p.text for p in pieces(heard))


def test_silence_and_numbers_have_no_share():
    assert english_share("") is None
    assert english_share("7, 40!") is None
    assert english_share("குகை") == 0
