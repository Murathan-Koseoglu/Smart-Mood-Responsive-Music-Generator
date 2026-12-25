"""The real window with a fake music library and a fake player."""
import threading
import time

import pytest

from moodytunes.app import MAX_FAILURES, App
from moodytunes.player import VlcMissing
from moodytunes.playlists import Song


class Library:
    def __init__(self):
        self.slow = {}  # mood -> event that has to be set before the playlist arrives
        self.broken = set()

    def load_playlist(self, mood):
        if mood in self.slow:
            assert self.slow[mood].wait(5)
        return [Song(f"{mood} {n}", f"{mood}/{n}") for n in range(1, 6)]

    def stream_url(self, song):
        if song.title in self.broken:
            raise RuntimeError("not available")
        return f"stream:{song.url}"


class FakePlayer:
    def __init__(self, on_end, on_error):
        self.on_end, self.on_error = on_end, on_error
        self.played, self.paused = [], False

    def play(self, url):
        assert threading.current_thread() is threading.main_thread()
        self.played.append(url)

    def stop(self):
        assert threading.current_thread() is threading.main_thread()

    def set_paused(self, paused):
        self.paused = paused

    def position(self):
        return 65_000, 200_000


@pytest.fixture(scope="module")
def window():
    app = App(Library(), FakePlayer)
    app.withdraw()
    yield app
    app.destroy()


@pytest.fixture
def app(window):
    window.library = Library()
    window.player = None
    window.player_factory = FakePlayer
    window.index = None
    return window


def wait_until(app, condition):
    deadline = time.monotonic() + 5
    while not condition():
        assert time.monotonic() < deadline, f"timed out, status: {app.status.cget('text')}"
        app.update()
        time.sleep(0.01)


def played(app):
    return app.player.played if app.player else []


def test_text_leads_to_music(app):
    app.text_input.delete(0, "end")
    app.text_input.insert(0, "I'm exhausted")
    app.analyze_text()
    wait_until(app, lambda: played(app) == ["stream:tired/1"])
    assert app.mood_menu.get() == "tired"
    assert app.song_label.cget("text") == "tired 1"
    assert len(app.rows) == 5


def test_last_chosen_mood_wins_over_a_slow_playlist(app):
    app.library.slow["sad"] = threading.Event()
    app.load_mood("sad")
    app.load_mood("happy")
    wait_until(app, lambda: played(app))
    app.library.slow["sad"].set()
    end = time.monotonic() + 0.3
    wait_until(app, lambda: time.monotonic() > end)
    assert played(app) == ["stream:happy/1"]
    assert app.songs[0].title == "happy 1"


def test_song_end_reported_from_another_thread_starts_the_next_song(app):
    app.load_mood("calm")
    wait_until(app, lambda: len(played(app)) == 1)
    threading.Thread(target=app.player.on_end).start()
    wait_until(app, lambda: len(played(app)) == 2)
    assert played(app)[-1] == "stream:calm/2"


def test_playlist_end(app):
    app.load_mood("calm")
    wait_until(app, lambda: len(played(app)) == 1)
    app.choose_song(4)
    wait_until(app, lambda: played(app)[-1] == "stream:calm/5")
    app.player.on_end()
    wait_until(app, lambda: app.status.cget("text") == "Playlist finished.")
    assert app.next_button.cget("state") == "disabled"
    app.choose_song(0)
    wait_until(app, lambda: played(app)[-1] == "stream:calm/1")


def test_broken_song_is_skipped(app):
    app.library.broken = {"angry 1"}
    app.load_mood("angry")
    wait_until(app, lambda: played(app) == ["stream:angry/2"])


def test_stops_after_several_broken_songs(app):
    app.library.broken = {f"angry {n}" for n in range(1, MAX_FAILURES + 1)}
    app.load_mood("angry")
    wait_until(app, lambda: "could not be played" in app.status.cget("text"))
    assert played(app) == []


def test_pause_and_resume(app):
    app.load_mood("calm")
    wait_until(app, lambda: played(app))
    app.toggle_pause()
    assert app.player.paused and app.pause_button.cget("text") == "Resume"
    app.toggle_pause()
    assert not app.player.paused and app.pause_button.cget("text") == "Pause"


def test_progress(app):
    app.load_mood("calm")
    wait_until(app, lambda: app.elapsed.cget("text") == "1:05")
    assert app.remaining.cget("text") == "2:15"


def test_missing_vlc_is_explained_and_songs_stay_visible(app):
    def no_vlc(**_):
        raise VlcMissing("Install VLC Media Player to play music.")

    app.player_factory = no_vlc
    app.load_mood("happy")
    wait_until(app, lambda: "Install VLC" in app.status.cget("text"))
    assert len(app.rows) == 5
