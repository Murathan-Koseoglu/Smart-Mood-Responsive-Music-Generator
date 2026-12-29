# Smart Mood-Responsive Music Generator

[![tests](https://github.com/Murathan-Koseoglu/Smart-Mood-Responsive-Music-Generator/actions/workflows/tests.yml/badge.svg)](https://github.com/Murathan-Koseoglu/Smart-Mood-Responsive-Music-Generator/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.12-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**MoodyTunes** is a desktop app that plays music to match your mood. Describe how you feel in your own
words, say it aloud, look into the webcam or pick a mood yourself. The app maps the input to one of seven
moods and plays a matching YouTube playlist. It selects existing music and does not compose new songs.

![MoodyTunes after analyzing the text "I'm exausted after a long week"](docs/screenshot.png)

## How it works

```mermaid
flowchart LR
    T[Text] --> C[Mood from text]
    S[Speech] -->|Google speech recognition| C
    W[Webcam] -->|pretrained FER model| M
    H[Manual choice] --> M
    C --> M{One of<br/>7 moods}
    M --> P[YouTube playlist<br/>via yt-dlp] --> V[Playback<br/>via VLC]
```

Text is classified in three steps, and the first one that gives a result wins:

1. **Keywords**, including phrases such as "burned out". Negation is taken into account.
2. **Misspelled keywords.** Only words missing from the dictionary are corrected, so "exausted" becomes
   *exhausted*, but "made" is not mistaken for *mad*.
3. **Sentiment** of the whole text, using TextBlob.

| Input | Mood |
| --- | --- |
| I am exausted | tired |
| I'm not happy | sad |
| I'm not angry, just tired | tired |
| This is a wonderful day | happy |

The window stays responsive because playlists, streams, speech and webcam run on background threads. They
report through a queue, and only the main thread touches the interface and the player. If you change your
mind while a playlist is loading, the outdated result is dropped.

## Install and run

You need Python 3.10 or newer, an internet connection and [VLC Media Player](https://www.videolan.org/vlc/).

```bash
git clone https://github.com/Murathan-Koseoglu/Smart-Mood-Responsive-Music-Generator.git
cd Smart-Mood-Responsive-Music-Generator
python -m pip install -r requirements.txt
python -m moodytunes
```

Speech and webcam are optional because their libraries are large:

```bash
python -m pip install -r requirements-voice.txt
python -m pip install -r requirements-webcam.txt
```

**Tests:** `python -m pip install -r requirements-dev.txt`, then `python -m pytest`

## Code

| Module | Purpose |
| --- | --- |
| [`mood.py`](moodytunes/mood.py) | Text to mood |
| [`detectors.py`](moodytunes/detectors.py) | Webcam and microphone input |
| [`playlists.py`](moodytunes/playlists.py) | Playlists and audio streams from YouTube |
| [`player.py`](moodytunes/player.py) | VLC playback |
| [`app.py`](moodytunes/app.py) | Window, background work and song control |

## Privacy and limits

- **Microphone:** the recording is sent to Google's speech recognition service.
  **Webcam:** pictures are analyzed on your computer and not stored.
- The mood is a guess from keywords or a facial expression. It has not been validated and is not a
  statement about anyone's mental state.
- Text input understands English only. A word such as "blue" counts as sad even when it means the color.
- Playback depends on YouTube. If songs stop loading, update yt-dlp: `python -m pip install -U yt-dlp`.
- The automated tests use fakes for YouTube, VLC, webcam and microphone.

## Context

Academic project for the course *Innovation and Project Management* in Industrial Engineering at Hochschule Bielefeld (HSBI),
summer semester 2025.
Released under the [MIT License](LICENSE).
