"""Webcam and microphone are replaced by fakes."""
import sys
from types import SimpleNamespace

import pytest

from moodytunes import detectors
from moodytunes.detectors import DetectionError, mood_from_face, text_from_speech
from moodytunes.mood import MOODS


@pytest.fixture
def webcam(monkeypatch):
    state = SimpleNamespace(opened=True, emotions=[], released=False)

    class Camera:
        def __init__(self, _):
            pass

        def isOpened(self):
            return state.opened

        def read(self):
            return (True, "frame") if state.emotions else (False, None)

        def release(self):
            state.released = True

    class FER:
        def top_emotion(self, frame):
            return state.emotions.pop(0)

    monkeypatch.setitem(sys.modules, "cv2", SimpleNamespace(VideoCapture=Camera))
    monkeypatch.setitem(sys.modules, "fer", SimpleNamespace(FER=FER))
    monkeypatch.setitem(sys.modules, "fer.fer", SimpleNamespace(FER=FER))
    return state


def test_every_expression_leads_to_a_known_mood():
    assert set(detectors.FACE_MOODS.values()) <= set(MOODS)


def test_most_frequent_expression_wins(webcam):
    webcam.emotions = [("fear", .4), (None, None), ("happy", .9), ("happy", .8), ("sad", .5), ("happy", .9)]
    assert mood_from_face() == "happy"
    assert webcam.released


def test_missing_webcam(webcam):
    webcam.opened = False
    with pytest.raises(DetectionError, match="No webcam"):
        mood_from_face()
    assert webcam.released


def test_no_face(webcam):
    webcam.emotions = [(None, None)]
    with pytest.raises(DetectionError, match="No face"):
        mood_from_face(timeout=0)


def test_missing_webcam_libraries(monkeypatch):
    monkeypatch.setitem(sys.modules, "cv2", None)
    with pytest.raises(DetectionError, match="requirements-webcam.txt"):
        mood_from_face()


class FakeSpeech(SimpleNamespace):
    WaitTimeoutError = type("WaitTimeoutError", (Exception,), {})
    UnknownValueError = type("UnknownValueError", (Exception,), {})
    RequestError = type("RequestError", (Exception,), {})

    def __init__(self, result):
        class Microphone:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

        class Recognizer:
            def adjust_for_ambient_noise(self, *_, **__):
                pass

            def listen(self, *_, **__):
                return "audio"

            def recognize_google(self, audio):
                if isinstance(result, Exception):
                    raise result
                return result

        super().__init__(Microphone=Microphone, Recognizer=Recognizer)


def test_speech(monkeypatch):
    monkeypatch.setitem(sys.modules, "speech_recognition", FakeSpeech("I am so relaxed"))
    assert text_from_speech() == "I am so relaxed"


@pytest.mark.parametrize("error, message", [
    (FakeSpeech.WaitTimeoutError(), "heard nothing"),
    (FakeSpeech.UnknownValueError(), "could not understand"),
    (FakeSpeech.RequestError(), "not reachable"),
    (OSError(), "No microphone"),
])
def test_speech_problems_are_explained(monkeypatch, error, message):
    monkeypatch.setitem(sys.modules, "speech_recognition", FakeSpeech(error))
    with pytest.raises(DetectionError, match=message):
        text_from_speech()
