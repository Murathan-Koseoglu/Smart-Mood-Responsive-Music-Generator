from moodytunes import playlists
from moodytunes.mood import MOODS


def test_every_mood_has_a_playlist():
    assert set(playlists.PLAYLISTS) == set(MOODS)


def test_unavailable_videos_are_skipped(monkeypatch):
    class FakeYoutubeDL:
        def __init__(self, options):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def extract_info(self, url, download):
            assert url.endswith(playlists.PLAYLISTS["calm"]) and not download
            return {"entries": [{"id": "a1", "title": "Song"}, None, {"id": "b2", "title": "[Private video]"},
                                {"id": "c3", "title": None}]}

    monkeypatch.setattr(playlists.yt_dlp, "YoutubeDL", FakeYoutubeDL)
    assert playlists.load_playlist("calm") == [playlists.Song("Song", "https://www.youtube.com/watch?v=a1")]
