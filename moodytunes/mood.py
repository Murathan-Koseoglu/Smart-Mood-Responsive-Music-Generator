"""Turns a short text into one of the supported moods."""
import difflib
import re

from textblob import TextBlob, Word

KEYWORDS = {
    "happy": ["joy", "glad", "cheerful", "excited", "delighted", "grateful", "content", "ecstatic", "elated", "happy"],
    "sad": ["down", "depressed", "unhappy", "blue", "melancholy", "heartbroken", "gloomy", "miserable", "crying", "sad"],
    "angry": ["mad", "furious", "irritated", "annoyed", "frustrated", "enraged", "agitated", "angry"],
    "calm": ["relaxed", "peaceful", "chill", "easygoing", "serene", "laid back", "calm"],
    "anxious": ["nervous", "worried", "uneasy", "panicked", "scared", "stressed", "anxious"],
    "tired": ["exhausted", "fatigued", "sleepy", "drained", "burned out", "burnt out", "tired"],
    "neutral": ["fine", "okay", "meh", "average", "normal", "neutral", "just there"],
}
MOODS = tuple(KEYWORDS)
MOOD_OF = {keyword: mood for mood, keywords in KEYWORDS.items() for keyword in keywords}

NEGATIONS = {"not", "never", "no", "cannot", "without", "hardly"}
NEGATION_REACH = 3  # "not feeling very happy": the keyword may follow up to three words later
OPPOSITE = {"happy": "sad", "calm": "anxious"}

SIMILARITY = 0.75  # how close a misspelled word must be to a keyword
POLARITY = 0.2  # sentiment beyond +/- this value counts as happy or sad


def classify(text: str) -> str:
    """Return the mood of ``text``: keywords first, then misspelled keywords, then sentiment."""
    clauses = [
        re.findall(r"[a-z]+(?:'[a-z]+)?", clause.replace("-", " "))
        for clause in re.split(r"[.,;:!?\n]|\bbut\b", text.lower().replace("’", "'"))
    ]
    found = _find_moods(clauses) or _find_moods([[_correct(word) for word in words] for words in clauses])
    for mood, negated in found:
        if not negated:
            return mood
    if found:
        return OPPOSITE.get(found[0][0], "neutral")

    polarity = TextBlob(text).sentiment.polarity
    if polarity > POLARITY:
        return "happy"
    return "sad" if polarity < -POLARITY else "neutral"


def _find_moods(clauses):
    """List (mood, negated) for every keyword in order. A negation applies to one keyword."""
    found = []
    for words in clauses:
        negated_until = -1
        for i, word in enumerate(words):
            if word in NEGATIONS or word.endswith("n't"):
                negated_until = i + NEGATION_REACH
            mood = MOOD_OF.get(" ".join(words[i:i + 2])) or MOOD_OF.get(word)
            if mood:
                found.append((mood, i <= negated_until))
                negated_until = -1
    return found


def _correct(word):
    """Replace a misspelled word by the keyword it resembles. Real words stay as they are."""
    if len(word) < 4 or Word(word).spellcheck()[0] == (word, 1.0):
        return word
    return next(iter(difflib.get_close_matches(word, MOOD_OF, n=1, cutoff=SIMILARITY)), word)
