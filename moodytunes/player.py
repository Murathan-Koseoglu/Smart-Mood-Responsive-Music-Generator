"""Audio playback through VLC."""


class VlcMissing(Exception):
    pass


class Player:
    """Plays one stream at a time.

    ``on_end`` and ``on_error`` are called on a VLC thread. They must not call back into the
    player, because VLC deadlocks when it is controlled from its own event thread.
    """

    def __init__(self, on_end, on_error):
        try:
            import vlc
        except (ImportError, OSError) as error:
            raise VlcMissing("Install VLC Media Player to play music.") from error
        self._player = vlc.MediaPlayer()
        events = self._player.event_manager()
        events.event_attach(vlc.EventType.MediaPlayerEndReached, lambda _: on_end())
        events.event_attach(vlc.EventType.MediaPlayerEncounteredError, lambda _: on_error())

    def play(self, url: str):
        self._player.set_mrl(url)
        self._player.play()

    def set_paused(self, paused: bool):
        self._player.set_pause(int(paused))

    def stop(self):
        self._player.stop()

    def position(self) -> tuple[int, int]:
        """Elapsed and total time in milliseconds, 0 while unknown."""
        return max(0, self._player.get_time()), max(0, self._player.get_length())

    def seek(self, share: float):
        self._player.set_position(share)
