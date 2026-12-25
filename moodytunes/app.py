"""Desktop interface."""
import queue
import threading
from collections import Counter

import customtkinter as ctk

from . import detectors, playlists
from .mood import MOODS, classify
from .player import Player, VlcMissing

BLACK, PANEL, ROW, TEXT, MUTED = "#0B0D12", "#171A21", "#1F232C", "#E5E9F0", "#9AA3B2"
BLUE, BLUE_HOVER, ORANGE = "#5E81AC", "#81A1C1", "#D08770"
MAX_FAILURES = 3  # songs in a row that may fail before playback stops


def clock(milliseconds):
    minutes, seconds = divmod(milliseconds // 1000, 60)
    return f"{minutes}:{seconds:02d}"


class App(ctk.CTk):
    """Slow work runs on background threads, which report back through a queue.

    Only the main thread touches the widgets and the player. Every job belongs to a channel
    ("mood" or "song"), and starting a new job makes older results of that channel obsolete.
    So a slow playlist cannot replace the one that was chosen after it.
    """

    def __init__(self, library=playlists, player_factory=Player):
        super().__init__(fg_color=BLACK)
        self.library = library
        self.player_factory = player_factory
        self.player = None
        self.songs = []
        self.rows = []
        self.index = None
        self.paused = False
        self.failures = 0
        self._events = queue.SimpleQueue()
        self._latest = Counter()

        self.title("MoodyTunes")
        self.geometry("880x720")
        self.minsize(720, 560)
        self._build()
        self.after(50, self._process_events)
        self.after(500, self._update_progress)

    # ---------------------------------------------------------------- layout

    def _build(self):
        def button(parent, text, command, **options):
            return ctk.CTkButton(parent, text=text, command=command, fg_color=BLUE, hover_color=BLUE_HOVER, **options)

        ctk.CTkLabel(self, text="MoodyTunes", font=ctk.CTkFont(size=32, weight="bold"), text_color=TEXT).pack(pady=(24, 0))
        ctk.CTkLabel(self, text="The world where your emotions make the music",
                     font=ctk.CTkFont(size=15), text_color=MUTED).pack(pady=(0, 16))

        inputs = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=12)
        inputs.pack(padx=24, fill="x")
        inputs.grid_columnconfigure(0, weight=1)
        self.text_input = ctk.CTkEntry(inputs, placeholder_text="How do you feel? For example: worn out, but in a good way",
                                       fg_color=ROW, border_color="#3B4252", text_color=TEXT, height=36)
        self.text_input.grid(row=0, column=0, columnspan=3, padx=(16, 8), pady=(16, 8), sticky="ew")
        self.text_input.bind("<Return>", lambda _: self.analyze_text())
        button(inputs, "Analyze", self.analyze_text, height=36).grid(row=0, column=3, padx=(0, 16), pady=(16, 8))
        ctk.CTkLabel(inputs, text="Or choose another way:", text_color=MUTED).grid(row=1, column=0, padx=16, pady=(0, 16), sticky="w")
        self.mood_menu = ctk.CTkOptionMenu(inputs, values=list(MOODS), command=self.load_mood, fg_color=ROW,
                                           button_color=BLUE, button_hover_color=BLUE_HOVER, text_color=TEXT)
        self.mood_menu.set("Select mood")
        self.mood_menu.grid(row=1, column=1, pady=(0, 16))
        button(inputs, "Webcam", self.detect_face).grid(row=1, column=2, padx=8, pady=(0, 16))
        button(inputs, "Microphone", self.detect_voice).grid(row=1, column=3, padx=(0, 16), pady=(0, 16))

        self.status = ctk.CTkLabel(self, text="Tell me how you feel.", text_color=MUTED, wraplength=800)
        self.status.pack(pady=(14, 0))
        self.song_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=16, weight="bold"), text_color=ORANGE, wraplength=800)
        self.song_label.pack(pady=(2, 4))

        progress = ctk.CTkFrame(self, fg_color="transparent")
        progress.pack(padx=24, fill="x")
        self.elapsed = ctk.CTkLabel(progress, text="0:00", text_color=MUTED, width=44)
        self.elapsed.pack(side="left")
        self.slider = ctk.CTkSlider(progress, from_=0, to=1, command=self.seek, button_color=BLUE,
                                    button_hover_color=BLUE_HOVER, progress_color=BLUE_HOVER, fg_color=ROW)
        self.slider.set(0)
        self.slider.pack(side="left", fill="x", expand=True, padx=8)
        self.remaining = ctk.CTkLabel(progress, text="0:00", text_color=MUTED, width=44)
        self.remaining.pack(side="left")

        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(pady=10)
        self.pause_button = button(controls, "Pause", self.toggle_pause, state="disabled")
        self.pause_button.pack(side="left", padx=6)
        self.next_button = button(controls, "Next", self.next_song, state="disabled")
        self.next_button.pack(side="left", padx=6)

        self.song_list = ctk.CTkScrollableFrame(self, fg_color=PANEL, corner_radius=12)
        self.song_list.pack(padx=24, pady=(6, 20), fill="both", expand=True)

    # ------------------------------------------------------- background work

    def _start(self, channel, work, on_success, on_error):
        self._latest[channel] += 1
        job = self._latest[channel]

        def run():
            try:
                handler, value = on_success, work()
            except Exception as error:  # shown to the user by on_error
                handler, value = on_error, error
            self._events.put((channel, job, handler, value))

        threading.Thread(target=run, daemon=True).start()

    def _process_events(self):
        while not self._events.empty():
            channel, job, handler, value = self._events.get()
            if job == self._latest[channel]:
                handler(value)
        self.after(50, self._process_events)

    # ------------------------------------------------------------ mood input

    def analyze_text(self):
        text = self.text_input.get().strip()
        if not text:
            self._say("Please describe your mood first.")
            return
        self._say("Analyzing...")
        self._start("mood", lambda: classify(text), self.load_mood, self._show_error)

    def detect_face(self):
        self._say("Starting the webcam. Look into the camera...")
        self._start("mood", detectors.mood_from_face, self.load_mood, self._show_error)

    def detect_voice(self):
        self._say("Listening... say how you feel.")
        self._start("mood", lambda: classify(detectors.text_from_speech()), self.load_mood, self._show_error)

    def load_mood(self, mood):
        self.mood_menu.set(mood)
        self._say(f"Mood: {mood}. Loading playlist...")
        self._start("mood", lambda: self.library.load_playlist(mood), lambda songs: self._show_songs(mood, songs),
                    lambda _: self._say(f"Could not load the {mood} playlist. Check your internet connection."))

    def _show_songs(self, mood, songs):
        for row in self.rows:
            row.destroy()
        self.songs, self.rows, self.failures = songs, [], 0
        for i, song in enumerate(songs):
            row = ctk.CTkLabel(self.song_list, text=f"{i + 1}.  {song.title}", anchor="w", fg_color=ROW,
                               text_color=TEXT, corner_radius=6, height=30, cursor="hand2")
            row.pack(fill="x", pady=2)
            row.bind("<Button-1>", lambda _, i=i: self.choose_song(i))
            self.rows.append(row)
        self._say(f"Mood: {mood} · {len(songs)} songs" if songs else f"The {mood} playlist is empty.")
        if songs:
            self.play_song(0)

    # -------------------------------------------------------------- playback

    def choose_song(self, index):
        self.failures = 0
        self.play_song(index)

    def play_song(self, index):
        if self.player is None:
            try:
                self.player = self.player_factory(on_end=self._report_end, on_error=self._report_playback_error)
            except VlcMissing as error:
                self._show_error(error)
                return
        self.player.stop()
        self.index = index
        for i, row in enumerate(self.rows):
            row.configure(fg_color=BLUE if i == index else ROW)
        song = self.songs[index]
        self.song_label.configure(text=song.title)
        self._start("song", lambda: self.library.stream_url(song), self._play_stream, self._song_failed)

    def _play_stream(self, url):
        self.player.play(url)
        self.paused = False
        self.pause_button.configure(state="normal", text="Pause")
        self.next_button.configure(state="normal")

    # These two run on a VLC thread, so they only leave a message for the main thread.
    def _report_end(self):
        self._events.put(("song", self._latest["song"], self._song_ended, None))

    def _report_playback_error(self):
        self._events.put(("song", self._latest["song"], self._song_failed, None))

    def _song_ended(self, _):
        self.failures = 0
        self.next_song()

    def _song_failed(self, _):
        self.failures += 1
        if self.failures >= MAX_FAILURES:
            self._stop("Several songs could not be played. Updating yt-dlp often helps: pip install -U yt-dlp")
        else:
            self.next_song()

    def next_song(self):
        if self.index is not None and self.index + 1 < len(self.songs):
            self.play_song(self.index + 1)
        else:
            self._stop("Playlist finished.")

    def _stop(self, message):
        self._latest["song"] += 1
        self.player.stop()
        self.index = None
        self.song_label.configure(text="")
        self.pause_button.configure(state="disabled", text="Pause")
        self.next_button.configure(state="disabled")
        self._show_position(0, 0)
        self._say(message)

    def toggle_pause(self):
        self.paused = not self.paused
        self.player.set_paused(self.paused)
        self.pause_button.configure(text="Resume" if self.paused else "Pause")

    def seek(self, share):
        if self.player and self.index is not None:
            self.player.seek(share)

    def _update_progress(self):
        if self.player and self.index is not None:
            self._show_position(*self.player.position())
        self.after(500, self._update_progress)

    def _show_position(self, elapsed, total):
        self.slider.set(elapsed / total if total else 0)
        self.elapsed.configure(text=clock(elapsed))
        self.remaining.configure(text=clock(max(0, total - elapsed)))

    # -------------------------------------------------------------- messages

    def _say(self, message):
        self.status.configure(text=message)

    def _show_error(self, error):
        known = isinstance(error, (detectors.DetectionError, VlcMissing))
        self._say(str(error) if known else f"Something went wrong: {error}")


def main():
    App().mainloop()
