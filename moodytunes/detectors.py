"""Optional mood input by webcam and microphone.

The heavy libraries are imported on first use, so the app runs without them.
"""
import time
from collections import Counter

FACE_MOODS = {
    "happy": "happy",
    "sad": "sad",
    "angry": "angry",
    "disgust": "angry",
    "fear": "anxious",
    "surprise": "calm",
    "neutral": "neutral",
}


class DetectionError(Exception):
    """A problem to show to the user, such as a missing webcam."""


def mood_from_face(readings=5, timeout=20) -> str:
    """Return the most frequent mood over several webcam readings."""
    try:
        import cv2
        try:
            from fer.fer import FER
        except ImportError:
            from fer import FER
    except ImportError as error:
        raise DetectionError("Webcam input needs: pip install -r requirements-webcam.txt") from error

    camera = cv2.VideoCapture(0)
    try:
        if not camera.isOpened():
            raise DetectionError("No webcam found.")
        detector = FER()
        moods = Counter()
        deadline = time.monotonic() + timeout
        while moods.total() < readings and time.monotonic() < deadline:
            ok, frame = camera.read()
            if not ok:
                raise DetectionError("The webcam stopped sending pictures.")
            emotion, _ = detector.top_emotion(frame) or (None, None)
            if emotion in FACE_MOODS:
                moods[FACE_MOODS[emotion]] += 1
    finally:
        camera.release()
    if not moods:
        raise DetectionError("No face recognized. Look into the camera and try again.")
    return moods.most_common(1)[0][0]


def text_from_speech(timeout=8, phrase_limit=6) -> str:
    """Record one phrase and return Google's transcription of it."""
    try:
        import speech_recognition as sr
    except ImportError as error:
        raise DetectionError("Voice input needs: pip install -r requirements-voice.txt") from error

    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
        return recognizer.recognize_google(audio)
    except (AttributeError, OSError) as error:  # PyAudio missing, or no input device
        raise DetectionError("No microphone found.") from error
    except sr.WaitTimeoutError as error:
        raise DetectionError("I heard nothing. Please try again.") from error
    except sr.UnknownValueError as error:
        raise DetectionError("I could not understand that. Please try again.") from error
    except sr.RequestError as error:
        raise DetectionError("The speech service is not reachable.") from error
