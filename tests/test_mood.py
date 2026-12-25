import pytest

from moodytunes.mood import MOOD_OF, classify


@pytest.mark.parametrize("keyword, mood", MOOD_OF.items())
def test_every_keyword_is_recognized(keyword, mood):
    assert classify(f"Today I feel {keyword}.") == mood


@pytest.mark.parametrize("text, mood", [
    # phrases and hyphens
    ("I am completely burned-out", "tired"),
    ("feeling laid-back today", "calm"),
    # negation
    ("I'm not happy", "sad"),
    ("I don’t feel very happy", "sad"),
    ("I can't stay calm", "anxious"),
    ("I'm not angry, just tired", "tired"),
    ("not angry just tired", "tired"),
    ("I'm not sad", "neutral"),
    ("never been so relaxed but worried about tomorrow", "anxious"),
    # spelling mistakes
    ("I am exausted", "tired"),
    ("so frustated right now", "angry"),
    ("a bit nervos", "anxious"),
    # correctly spelled words that merely look like a keyword
    ("I made a cake", "neutral"),
    # no keyword: sentiment decides
    ("This is a wonderful day", "happy"),
    ("Everything went terribly wrong", "sad"),
    ("I am going to the office", "neutral"),
    ("", "neutral"),
])
def test_classify(text, mood):
    assert classify(text) == mood
