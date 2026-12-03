"""Membaca & mengontrol pemutar musik lewat MPRIS (D-Bus), tanpa dependensi tambahan."""
import subprocess
import time

import gi

from gi.repository import Gio, GLib  # noqa: E402

PREFIX = "org.mpris.MediaPlayer2."
PATH = "/org/mpris/MediaPlayer2"
IFACE = "org.mpris.MediaPlayer2.Player"
PROPS = "org.freedesktop.DBus.Properties"


class MediaWatcher:
    def __init__(self, on_change=None):
        self.on_change = on_change
        self.players = {}        # nama -> {status,title,artist,volume,seen}
        self.active = None
        self.playing = False
        self.title = ""
        self.artist = ""
        try:
            self.conn = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        except GLib.Error:
            self.conn = None
        if self.conn:
            GLib.timeout_add(1500, self._poll)
            self._poll()

    # ---------- status
    @property
    def has_player(self):
        return self.active is not None

    def _poll(self):
        try:
            res = self.conn.call_sync(
                "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames",
                None, GLib.VariantType("(as)"), Gio.DBusCallFlags.NONE, 300, None)
            names = [n for n in res.unpack()[0] if n.startswith(PREFIX) and "playerctld" not in n]
        except GLib.Error:
            return True
        for gone in [n for n in self.players if n not in names]:
            del self.players[gone]
        for n in names:
            self.conn.call(
                n, PATH, PROPS, "GetAll", GLib.Variant("(s)", (IFACE,)), GLib.VariantType("(a{sv})"),
                Gio.DBusCallFlags.NONE, 500, None, self._on_props, n)
        self._recompute()
        return True

    def _on_props(self, conn, res, name):
        try:
            v = conn.call_finish(res).unpack()[0]
        except GLib.Error:
            self.players.pop(name, None)
            return
        md = v.get("Metadata", {}) or {}
        artist = md.get("xesam:artist", "")
        if isinstance(artist, (list, tuple)):
            artist = ", ".join(artist)
        p = self.players.setdefault(name, {"seen": time.monotonic()})
        p.update(status=v.get("PlaybackStatus", "Stopped"), title=str(md.get("xesam:title", "")),
                 artist=str(artist), volume=v.get("Volume"))
        if p["status"] == "Playing":
            p["seen"] = time.monotonic()
        self._recompute()

    def _recompute(self):
        playing = [n for n, p in self.players.items() if p.get("status") == "Playing"]
        pool = playing or list(self.players)
        self.active = max(pool, key=lambda n: self.players[n].get("seen", 0)) if pool else None
        p = self.players.get(self.active, {})
        state = (p.get("status") == "Playing", p.get("title", ""), p.get("artist", ""))
        if state != (self.playing, self.title, self.artist):
            old_playing, old_title = self.playing, self.title
            self.playing, self.title, self.artist = state
            if self.on_change:
                self.on_change(old_playing, old_title)

    def now_playing(self):
        if self.title and self.artist:
            return f"{self.title} - {self.artist}"
        return self.title or "Musik"

    # ---------- kontrol
    def _call(self, method):
        if not (self.conn and self.active):
            return
        self.conn.call(self.active, PATH, IFACE, method, None, None, Gio.DBusCallFlags.NONE, 500, None, None, None)

    def play_pause(self):
        self._call("PlayPause")
        self._optimistic_toggle()

    def next(self):
        self._call("Next")

    def prev(self):
        self._call("Previous")

    def _optimistic_toggle(self):
        p = self.players.get(self.active)
        if p:
            p["status"] = "Paused" if p.get("status") == "Playing" else "Playing"
            self._recompute()

    def change_volume(self, delta):
        """Mengembalikan volume baru (0-100) atau None kalau gagal."""
        p = self.players.get(self.active)
        if p and p.get("volume") is not None and self.conn:
            new = max(0.0, min(1.0, float(p["volume"]) + delta))
            p["volume"] = new
            self.conn.call(
                self.active, PATH, PROPS, "Set",
                GLib.Variant("(ssv)", (IFACE, "Volume", GLib.Variant("d", new))), None,
                Gio.DBusCallFlags.NONE, 500, None, None, None)
            return round(new * 100)
        try:
            arg = ("+" if delta > 0 else "-") + "5%"
            subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", arg],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return -1
        except OSError:
            return None
