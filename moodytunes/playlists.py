"""Finds songs and audio streams on YouTube."""
from dataclasses import dataclass

import yt_dlp

PLAYLISTS = {
    "happy": "PLW9z2i0xwq0F3-8LieqflLLWLWZQgvhEX",
    "sad": "PL3-sRm8xAzY-w9GS19pLXMyFRTuJcuUjy",
    "angry": "PLQuudIe95KFPrcus-r9WaUp4-7Ep0YYo7",
    "calm": "PLC1sg9JBPAb1qtb_JDXX73nWJN8_-c8vb",
    "anxious": "PLo3pNg0eiPc9hsnjWTTM4PVTKrmGaXOQ1",
    "tired": "PL7v1FHGMOadDghZ1m-jEIUnVUsGMT9jbH",
    "neutral": "PLwswtbNuwYECk10d_0mpJ2P0NKmrcFZE6",
}
MAX_SONGS = 50
UNAVAILABLE = {"[Private video]", "[Deleted video]"}


@dataclass(frozen=True)
class Song:
    title: str
    url: str


def load_playlist(mood: str) -> list[Song]:
    options = {"quiet": True, "no_warnings": True, "extract_flat": True, "playlistend": MAX_SONGS}
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(f"https://www.youtube.com/playlist?list={PLAYLISTS[mood]}", download=False)
    return [
        Song(entry["title"], f"https://www.youtube.com/watch?v={entry['id']}")
        for entry in info["entries"]
        if entry and entry.get("title") and entry["title"] not in UNAVAILABLE
    ]


def stream_url(song: Song) -> str:
    """Return the direct audio address of a song. It expires, so request it just before playing."""
    options = {"quiet": True, "no_warnings": True, "format": "bestaudio/best", "noplaylist": True}
    with yt_dlp.YoutubeDL(options) as ydl:
        return ydl.extract_info(song.url, download=False)["url"]
