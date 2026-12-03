"""Aplikasi utama DeskBuddy: widget jurnal & kalender di desktop, sticky note, dan coolby."""
import os
import sys

# coolby butuh jendela transparan yang posisinya bisa dikontrol -> paksa X11/XWayland.
# Di Wayland asli, hint "jangan tampil di dock" diabaikan sehingga tiap widget muncul di dock.
# GDK_BACKEND dari sesi (mis. "wayland") sengaja ditimpa.
_gdk_backend_asli = os.environ.get("GDK_BACKEND")
if os.environ.get("DISPLAY"):
    os.environ["GDK_BACKEND"] = "x11"

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, Gtk  # noqa: E402

# Display sudah dibuka saat import Gtk; kembalikan env agar aplikasi yang diluncurkan tidak ikut X11.
if _gdk_backend_asli is None:
    os.environ.pop("GDK_BACKEND", None)
else:
    os.environ["GDK_BACKEND"] = _gdk_backend_asli

from . import __version__, storage  # noqa: E402
from .calendar_view import CalendarView  # noqa: E402
from .claude_chat import ClaudeChatView  # noqa: E402
from .desk import MARGIN, DeskWidget  # noqa: E402
from .hud_overlay import (  # noqa: E402
    CalculatorOverlay,
    MusicOverlay,
    PomodoroOverlay,
    StopwatchOverlay,
    SystemMonitorOverlay,
    TimerOverlay,
    WeatherOverlay,
)
from .journal import JournalView  # noqa: E402
from .launcher import QuickLauncher, ToolsPopup  # noqa: E402
from .media import MediaWatcher  # noqa: E402
from .pet import Pet  # noqa: E402
from .sticky import CSS as STICKY_CSS  # noqa: E402
from .sticky import StickyManager  # noqa: E402
from .tictactoe import HoverMenu, TicTacToeWindow  # noqa: E402
from .tray import TrayIcon  # noqa: E402

APP_CSS = STICKY_CSS + """
/* ---------- panel widget desktop (True Glassmorphism Overlay HUD) ---------- */
window.deskwin, window.deskwin decoration {
    background-color: transparent;
    background-image: none;
    box-shadow: none;
    border: none;
}
.deskframe { 
    background-color: rgba(15, 22, 36, 0.84); 
    border-radius: 18px; 
    color: #f1f5f9;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 5px 14px rgba(0, 0, 0, 0.32); 
}
.desk-title { font-weight: bold; color: #ffffff; text-shadow: 0 1px 3px rgba(0, 0, 0, 0.65); }
.deskframe .dim-label { color: rgba(241, 245, 249, 0.75); text-shadow: 0 1px 2px rgba(0, 0, 0, 0.5); }
.deskframe button.flat { background: none; border-color: transparent; box-shadow: none; color: #f1f5f9;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.4); border-radius: 8px; }
.deskframe button.flat:hover { background-color: rgba(255, 255, 255, 0.16); }
.deskframe entry { background-color: rgba(255, 255, 255, 0.12); color: #ffffff; border: 1px solid rgba(255, 255, 255, 0.22);
    box-shadow: none; background-image: none; border-radius: 8px; }
.deskframe scrolledwindow { border: 1px solid rgba(255, 255, 255, 0.14); border-radius: 12px; }
.deskframe scrolledwindow.tabscroll { border: none; border-radius: 0; background: transparent; }
.deskframe list, .deskframe row { background: transparent; color: #f1f5f9; }
.deskframe button.cal-day { background: transparent; background-image: none; border: 1px solid transparent;
    box-shadow: none; text-shadow: none; padding: 0; min-width: 26px; min-height: 28px; border-radius: 8px; color: #f1f5f9; }
.deskframe button.cal-day label { color: #f1f5f9; }
.deskframe button.cal-day.other label { color: rgba(241, 245, 249, 0.35); }
.deskframe button.cal-day:hover { background-color: rgba(255, 255, 255, 0.12); }
.deskframe button.cal-day.today { border-color: rgba(52, 211, 153, 0.70); }
.deskframe button.cal-day.selected { background-color: #10b981; }
.deskframe button.cal-day.selected label { color: #022c22; font-weight: bold; }

/* ---------- buku jurnal (Modern Dark Glass - nyaman dibaca) ---------- */
.book-cover { 
    background-color: rgba(15, 23, 38, 0.88); 
    border-radius: 16px; 
    padding: 12px 14px;
    border: 1px solid rgba(255, 255, 255, 0.12); 
    box-shadow: none; 
}
.page { 
    background-color: rgba(24, 34, 52, 0.86); 
    padding: 14px 10px 8px 10px; 
    color: #f1f5f9; 
    border-radius: 12px;
}
.page-left { 
    background: rgba(24, 34, 52, 0.86);
    border-radius: 12px 0 0 12px; 
    border-right: 1px solid rgba(255, 255, 255, 0.10);
}
.page-right { 
    background: rgba(26, 37, 56, 0.88);
    border-radius: 0 12px 12px 0; 
}
.book-spine { background: rgba(255, 255, 255, 0.12); min-width: 2px; }
.page textview, .page textview text { 
    background-color: transparent; 
    color: #f8fafc; 
    font-size: 11pt; 
    font-family: Sans;
}
.page scrolledwindow { background: transparent; border: none; }
.page-title { 
    font-family: Sans; 
    font-weight: 700; 
    font-size: 13pt; 
    color: #34d399; 
    margin: 0 18px 6px 18px; 
    text-shadow: 0 1px 3px rgba(0, 0, 0, 0.6);
}
.page-no { color: rgba(241, 245, 249, 0.55); font-size: 9pt; margin-top: 4px; }
.page-no-active { color: #34d399; font-weight: bold; }
.page button { color: #f1f5f9; background: rgba(255, 255, 255, 0.08); border-radius: 6px; }
.page button:hover { background: rgba(255, 255, 255, 0.18); }
.sec-tab { 
    border-radius: 8px 8px 0 0; 
    padding: 4px 14px; 
    border: 1px solid rgba(255, 255, 255, 0.12); 
    border-bottom: none;
    box-shadow: none;
    background-image: none; 
    color: #cbd5e1; 
    min-height: 0; 
    text-shadow: none; 
}
.sec-tab:checked { 
    padding-top: 8px; 
    background-color: rgba(52, 211, 153, 0.30); 
    color: #34d399;
    font-weight: bold; 
    border-color: rgba(52, 211, 153, 0.5);
}
.sec-c0 { background-color: rgba(174, 191, 211, 0.3); } .sec-c1 { background-color: rgba(185, 211, 182, 0.3); }
.sec-c2 { background-color: rgba(227, 185, 166, 0.3); } .sec-c3 { background-color: rgba(234, 215, 154, 0.3); }
.sec-c4 { background-color: rgba(205, 180, 214, 0.3); } .sec-c5 { background-color: rgba(169, 211, 208, 0.3); }
.sec-tab:not(:checked) { opacity: 0.85; }

/* ---------- widget overlay independen (design system Coolby) ---------- */
.overlay-card {
    background-color: rgba(14, 20, 32, 0.52);
    border-radius: 18px;
    padding: 12px 14px;
    color: #f1f5f9;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.28);
}
.pure-overlay {
    background-color: transparent;
    border-color: transparent;
    box-shadow: none;
}
.ov-kicker {
    font-size: 8.5pt;
    font-weight: bold;
    letter-spacing: 1px;
    color: rgba(241, 245, 249, 0.72);
    text-shadow: 0 1px 3px rgba(0, 0, 0, 0.70);
}
.ov-meta {
    font-size: 8.5pt;
    color: rgba(148, 163, 184, 0.92);
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.70);
}
.ov-title {
    font-size: 10.5pt;
    font-weight: bold;
    color: #f8fafc;
    text-shadow: 0 1px 3px rgba(0, 0, 0, 0.70);
}
.ov-sub {
    font-size: 9.5pt;
    color: #cbd5e1;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.70);
}
.ov-clock {
    color: #ffffff;
    text-shadow: 0 2px 6px rgba(0, 0, 0, 0.70);
}
.ov-disc {
    background-color: rgba(34, 211, 238, 0.12);
    border: 1px solid rgba(34, 211, 238, 0.28);
    border-radius: 12px;
}
.ov-pill-btn {
    background-color: rgba(255, 255, 255, 0.09);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 10px;
    padding: 5px 11px;
    min-height: 0;
    min-width: 0;
    box-shadow: none;
    background-image: none;
}
.ov-pill-btn:hover {
    background-color: rgba(52, 211, 153, 0.22);
    border-color: rgba(52, 211, 153, 0.45);
}
.launcher-card {
    background-color: rgba(15, 22, 36, 0.90);
    border-radius: 18px;
    padding: 14px 16px;
    color: #f1f5f9;
    border: 1px solid rgba(52, 211, 153, 0.35);
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.45);
}
.launcher-btn {
    background-color: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 12px;
    min-width: 88px;
    min-height: 64px;
    box-shadow: none;
    background-image: none;
}
.launcher-btn:hover {
    background-color: rgba(52, 211, 153, 0.18);
    border-color: rgba(52, 211, 153, 0.50);
}
.chat-user {
    background-color: rgba(16, 185, 129, 0.24);
    border: 1px solid rgba(52, 211, 153, 0.42);
    border-radius: 14px 14px 4px 14px;
    padding: 8px 12px;
    color: #f8fafc;
}
.chat-ai {
    background-color: rgba(30, 41, 59, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 14px 14px 14px 4px;
    padding: 8px 12px;
    color: #f1f5f9;
}
.chat-chip {
    background-color: rgba(34, 211, 238, 0.14);
    border: 1px solid rgba(34, 211, 238, 0.35);
    border-radius: 8px;
    padding: 2px 7px;
    font-size: 8.5pt;
    color: #e0f2fe;
}
.hover-pill {
    background-color: rgba(12, 18, 30, 0.88);
    border-radius: 16px;
    padding: 6px 8px;
    border: 1px solid rgba(52, 211, 153, 0.38);
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.45);
}
.ttt-cell {
    background-color: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 12px;
    box-shadow: none;
    background-image: none;
}
.ttt-cell:hover {
    background-color: rgba(52, 211, 153, 0.16);
    border-color: rgba(52, 211, 153, 0.45);
}
.ttt-win {
    background-color: rgba(52, 211, 153, 0.28);
    border-color: rgba(52, 211, 153, 0.80);
}
.ov-mini-btn {
    background-color: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.13);
    border-radius: 8px;
    padding: 3px 8px;
    font-size: 8.5pt;
    font-weight: bold;
    color: #e2e8f0;
    min-height: 0;
    min-width: 0;
    box-shadow: none;
    background-image: none;
}
.ov-mini-btn:hover {
    background-color: rgba(34, 211, 238, 0.22);
    border-color: rgba(34, 211, 238, 0.45);
}
.calc-btn {
    background-color: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 10px;
    font-weight: bold;
    color: #f1f5f9;
    min-height: 0;
    min-width: 0;
    box-shadow: none;
    background-image: none;
}
.calc-btn:hover { background-color: rgba(255, 255, 255, 0.15); }
.calc-op {
    background-color: rgba(34, 211, 238, 0.14);
    border: 1px solid rgba(34, 211, 238, 0.28);
    border-radius: 10px;
    font-weight: bold;
    color: #67e8f9;
    min-height: 0;
    min-width: 0;
    box-shadow: none;
    background-image: none;
}
.calc-op:hover { background-color: rgba(34, 211, 238, 0.26); }
.calc-eq {
    background-color: rgba(16, 185, 129, 0.82);
    border: 1px solid rgba(52, 211, 153, 0.90);
    border-radius: 10px;
    font-weight: bold;
    color: #022c22;
    min-height: 0;
    min-width: 0;
    box-shadow: none;
    background-image: none;
}
.calc-eq:hover { background-color: rgba(52, 211, 153, 0.95); }
window.sumbot, window.sumbot *, window.coolby, window.coolby * { background: transparent; box-shadow: none; }
"""

AUTOSTART = os.path.expanduser("~/.config/autostart/deskbuddy.desktop")


class DeskBuddy(Gtk.Application):
    WIDGET_LABELS = [
        ("claude", "Coolby Chat"),
        ("sysmon", "System Monitor"),
        ("pomodoro", "Pomodoro Focus"),
        ("timer", "Timer"),
        ("stopwatch", "Stopwatch"),
        ("calculator", "Kalkulator"),
        ("weather", "Cuaca"),
        ("music", "Pemutar Musik"),
        ("calendar", "Kalender & To-Do"),
        ("journal", "Jurnal"),
    ]

    def __init__(self, background=False):
        super().__init__(
            application_id="id.deskbuddy.app",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self.background = background
        self.started = False
        self.pure_overlay = False
        self.widgets_front = False
        self.weather_state = "cloudy"
        self.widgets = {}

    def do_command_line(self, command_line):
        args = command_line.get_arguments()[1:]
        if "--front" in args:
            if not self.started:
                self.activate()
            self.toggle_front()
            return 0
        if "--summon" in args:
            if not self.started:
                self.activate()
            self.summon_coolby()
            return 0
        self.activate()
        return 0

    def do_startup(self):
        Gtk.Application.do_startup(self)
        provider = Gtk.CssProvider()
        provider.load_from_data(APP_CSS.encode())
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.todos = storage.TodoStore()
        self.media = MediaWatcher()
        self.hold()

    def do_activate(self):
        if self.started:           # aplikasi dijalankan lagi -> munculkan widget
            self.show_main()
            return
        self.started = True
        display = Gdk.Display.get_default()
        wa = (display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
        jw, jh = 880 + 2 * MARGIN, 540 + 2 * MARGIN
        cw, ch = 640 + 2 * MARGIN, 400 + 2 * MARGIN
        jx, jy = wa.x + 30, wa.y + 50
        cx = max(wa.x + 30, wa.x + wa.width - cw - 30)
        cy = wa.y + 50
        if cx < jx + jw - 40:                  # layar sempit: kalender di bawah jurnal
            cy = min(jy + jh - 20, wa.y + wa.height - 120)

        self.pure_overlay = bool(storage.get_config("pure_overlay", False))
        self.weather_state = storage.get_config("weather_state", "cloudy")
        self.weather_city = storage.get_config("weather_city", "Bogor")
        self.weather_lat = storage.get_config("weather_lat", -6.597)
        self.weather_lon = storage.get_config("weather_lon", 106.806)
        self.weather_auto = bool(storage.get_config("weather_auto", True))
        self.stickies = StickyManager()
        self.journal = JournalView(self)
        self.calendar = CalendarView(self)
        self.claude_view = ClaudeChatView(self)
        self.journal_w = DeskWidget(self, "journal", "Jurnal", "book", self.journal,
                                    dict(x=jx, y=jy, w=jw, h=jh, visible=False, pin=False), (620 + 2 * MARGIN, 380))
        self.calendar_w = DeskWidget(self, "calendar", "Kalender", "calendar", self.calendar,
                                     dict(x=cx, y=cy, w=320, h=330, visible=False, pin=False), (300, 310))
        self.claude_w = DeskWidget(self, "claude", "Coolby Chat", "chat", self.claude_view,
                                   dict(x=wa.x + 80, y=wa.y + 80, w=450, h=520, visible=False, pin=True), (360, 400))

        # Posisi default rapi di sisi kanan desktop (tiap widget mandiri & bisa dipilih)
        rx = wa.x + wa.width - 280
        rx2 = rx - 232
        ry = wa.y + 28

        self.sysmon_w = SystemMonitorOverlay(self, dict(x=rx, y=ry, w=268, h=126, visible=True, pin=False))
        self.weather_w = WeatherOverlay(self, dict(x=rx2, y=ry, w=220, h=126, visible=True, pin=False))
        self.music_w = MusicOverlay(self, dict(x=rx, y=ry + 138, w=268, h=132, visible=True, pin=False))
        self.pomodoro_w = PomodoroOverlay(self, dict(x=rx2, y=ry + 138, w=220, h=152, visible=True, pin=False))
        self.timer_w = TimerOverlay(self, dict(x=rx2, y=ry + 302, w=230, h=178, visible=False, pin=False))
        self.stopwatch_w = StopwatchOverlay(self, dict(x=rx, y=ry + 282, w=230, h=172, visible=False, pin=False))
        self.calculator_w = CalculatorOverlay(self, dict(x=rx2 - 260, y=ry + 20, w=256, h=336, visible=False, pin=True))

        self.widgets = {
            "claude": self.claude_w,
            "sysmon": self.sysmon_w,
            "pomodoro": self.pomodoro_w,
            "timer": self.timer_w,
            "stopwatch": self.stopwatch_w,
            "calculator": self.calculator_w,
            "weather": self.weather_w,
            "music": self.music_w,
            "calendar": self.calendar_w,
            "journal": self.journal_w,
        }

        self.pet = Pet(self)
        self.pet.get_style_context().add_class("coolby")
        self.pet.get_style_context().add_class("sumbot")
        self.pet.show_all()

        for w in self.widgets.values():
            w.set_pure_overlay(self.pure_overlay)
            if w.cfg.get("visible", False):
                w.show_all()

        self.launcher = QuickLauncher(self)
        self.tools_popup = ToolsPopup(self)
        self.tictactoe = TicTacToeWindow(self)
        self.tray = TrayIcon(self)
        if self.weather_auto:
            self.auto_detect_weather(silent=True)
        else:
            self._fetch_live_weather()

    def open_claude_chat(self):
        self.claude_w.reveal(front=True)
        self.claude_view.entry.grab_focus()

    def open_tictactoe(self):
        self.tictactoe.open_near_pet()

    def open_tools_popup(self):
        self.tools_popup.toggle_near_pet()

    def open_tool(self, key):
        if key not in self.widgets:
            return
        w = self.widgets[key]
        if w.get_visible():
            w.hide_widget()
        else:
            w.reveal(front=True)

    def summon_coolby(self):
        """Panggil Coolby ke atas jendela aktif dan tampilkan Quick Launcher (Ctrl+Shift+Q)."""
        if hasattr(self, "pet"):
            if not self.pet.get_visible():
                self.pet.show_all()
            self.pet.clamp()
            self.pet.move(int(self.pet.x), int(self.pet.y))
            self.pet.peek_above(12.0, force=True)
            self.pet.wave_until = __import__("time").monotonic() + 2.2
            self.pet.set_mood("happy", 2.5)
            self.pet.queue_draw()
        if hasattr(self, "launcher"):
            self.launcher.toggle_near_pet()

    def set_weather(self, state, temp=None, desc=None, city=None, hl=None, silent=False):
        if state not in ("clear", "cloudy", "rain"):
            return
        self.weather_state = state
        if city:
            self.weather_city = city
            storage.set_config("weather_city", city)
        storage.set_config("weather_state", state)
        if hasattr(self, "weather_w"):
            self.weather_w.apply_weather(state, temp=temp, desc=desc, city=self.weather_city, hl=hl)
        if not silent and hasattr(self, "pet"):
            if state == "rain":
                self.pet.say(f"Lagi hujan di {self.weather_city}. Aku pakai payung.", 4.2)
                self.pet.set_mood("curious", 2.5)
            elif state == "clear":
                self.pet.say(f"Cuaca cerah di {self.weather_city}.", 3.5)
                self.pet.set_mood("happy", 2.5)
            else:
                self.pet.say(f"Cuaca berawan di {self.weather_city}.", 3.5)

    def choose_weather_city(self):
        from .widgets import ask_text
        name = ask_text(None, "Lokasi Cuaca", "Masukkan nama kota (misal: Jakarta, Bandung, Tokyo):", self.weather_city)
        if not name:
            return
        self.weather_auto = False
        storage.set_config("weather_auto", False)
        self._geocode_and_fetch(name)

    def auto_detect_weather(self, silent=False):
        import json
        import threading
        import urllib.request
        from gi.repository import GLib

        self.weather_auto = True
        storage.set_config("weather_auto", True)

        def worker():
            city, lat, lon = None, None, None
            for url, keys in (
                ("https://ipwho.is/", ("city", "latitude", "longitude")),
                ("https://ipapi.co/json/", ("city", "latitude", "longitude")),
            ):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "coolby-deskbuddy/1.0"})
                    with urllib.request.urlopen(req, timeout=4) as resp:
                        d = json.loads(resp.read().decode())
                    if d.get(keys[0]) and d.get(keys[1]) is not None:
                        city, lat, lon = str(d[keys[0]]), float(d[keys[1]]), float(d[keys[2]])
                        break
                except Exception:
                    continue
            if city and lat is not None:
                self.weather_city, self.weather_lat, self.weather_lon = city, lat, lon
                storage.set_config("weather_city", city)
                storage.set_config("weather_lat", lat)
                storage.set_config("weather_lon", lon)
                GLib.idle_add(self._fetch_live_weather, silent)
            else:
                GLib.idle_add(self._fetch_live_weather, True)

        threading.Thread(target=worker, daemon=True).start()

    def _geocode_and_fetch(self, city_query):
        import json
        import threading
        import urllib.parse
        import urllib.request
        from gi.repository import GLib

        def worker():
            q = urllib.parse.quote(city_query)
            url = f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1&language=id"
            try:
                with urllib.request.urlopen(url, timeout=5) as resp:
                    d = json.loads(resp.read().decode())
                res = (d.get("results") or [None])[0]
                if not res:
                    if hasattr(self, "pet"):
                        GLib.idle_add(self.pet.say, f"Kota '{city_query}' tidak ditemukan.", 3.5)
                    return
                self.weather_city = res.get("name", city_query)
                self.weather_lat = float(res["latitude"])
                self.weather_lon = float(res["longitude"])
                storage.set_config("weather_city", self.weather_city)
                storage.set_config("weather_lat", self.weather_lat)
                storage.set_config("weather_lon", self.weather_lon)
                GLib.idle_add(self._fetch_live_weather, False)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def _fetch_live_weather(self, silent=True):
        import json
        import threading
        import urllib.request
        from gi.repository import GLib

        lat, lon, city = self.weather_lat, self.weather_lon, self.weather_city

        def worker():
            url = (f"https://api.open-meteo.com/v1/forecast?"
                   f"latitude={lat}&longitude={lon}&current=temperature_2m,weather_code"
                   f"&daily=temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=1")
            try:
                with urllib.request.urlopen(url, timeout=5) as resp:
                    data = json.loads(resp.read().decode())
                cur = data.get("current", {})
                daily = data.get("daily", {})
                temp = cur.get("temperature_2m")
                code = int(cur.get("weather_code", 2))
                if code == 0:
                    st, desc = "clear", "Cerah"
                elif code in (1, 2, 3, 45, 48):
                    st, desc = "cloudy", "Cerah Berawan"
                else:
                    st, desc = "rain", "Hujan"
                t_str = f"{int(round(temp))}°" if temp is not None else None
                hi = (daily.get("temperature_2m_max") or [None])[0]
                lo = (daily.get("temperature_2m_min") or [None])[0]
                hl = f"H {int(round(hi))}°  L {int(round(lo))}°" if (hi is not None and lo is not None) else None
                GLib.idle_add(self.set_weather, st, t_str, desc, city, hl, silent)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()
        return False

    # ---------- widget
    def widget(self, key):
        return self.widgets[key]

    def widget_visible(self, key):
        return self.widgets[key].get_visible()

    def toggle_widget(self, key):
        w = self.widgets[key]
        w.hide_widget() if w.get_visible() else w.reveal(front=False)

    def toggle_front(self):
        """Widget yang tampil + sticky naik di atas semua jendela; panggil lagi untuk mengembalikan."""
        self.widgets_front = not self.widgets_front
        if self.widgets_front and not any(w.get_visible() for w in self.widgets.values()):
            self.widgets["calendar"].reveal()
        for w in self.widgets.values():
            if self.widgets_front:
                w.set_keep_below(False)
                w.set_keep_above(True)
            else:
                w._apply_stack()
        for note in self.stickies.windows:
            note.set_keep_above(self.widgets_front or bool(note.data.get("pin")))
            if self.widgets_front:
                note.present()

    def toggle_widgets(self):
        ws = list(self.widgets.values())
        if any(w.get_visible() for w in ws):
            for w in ws:
                w.hide_widget()
        else:
            for key in ("sysmon", "weather", "pomodoro", "music"):
                self.widgets[key].reveal(front=False)

    def toggle_pure_overlay(self):
        self.pure_overlay = not self.pure_overlay
        storage.set_config("pure_overlay", self.pure_overlay)
        for w in self.widgets.values():
            w.set_pure_overlay(self.pure_overlay)

    def reset_widget_positions(self):
        for w in self.widgets.values():
            w.reset_position()

    def show_main(self, tab=None):
        if tab and tab in self.widgets:
            self.widgets[tab].reveal(front=True)
            return
        for w in self.widgets.values():
            if w.cfg.get("visible", False):
                w.reveal(front=False)

    # ---------- pengaturan
    def open_journal_folder(self):
        self.journal.open_folder()

    def choose_journal_dir(self):
        d = Gtk.FileChooserNative.new(
            "Pilih folder jurnal", self.journal_w, Gtk.FileChooserAction.SELECT_FOLDER, "Pilih", "Batal")
        d.set_current_folder(self.journal.root)
        if d.run() == Gtk.ResponseType.ACCEPT:
            path = d.get_filename()
            storage.set_config("journal_dir", path)
            self.journal.set_root(path)
        d.destroy()

    @staticmethod
    def autostart_on():
        return os.path.exists(AUTOSTART)

    def toggle_autostart(self):
        if os.path.exists(AUTOSTART):
            os.remove(AUTOSTART)
            return
        os.makedirs(os.path.dirname(AUTOSTART), exist_ok=True)
        with open(AUTOSTART, "w", encoding="utf-8") as f:
            f.write("[Desktop Entry]\nType=Application\nName=DeskBuddy\n"
                    "Exec=deskbuddy --background\nIcon=deskbuddy\n"
                    "X-GNOME-Autostart-enabled=true\n")

    def about(self):
        d = Gtk.AboutDialog(modal=True)
        d.set_skip_taskbar_hint(True)
        d.set_program_name("DeskBuddy")
        d.set_version(__version__)
        d.set_comments("Widget jurnal & kalender, sticky note, dan coolby si robot kecil.")
        d.set_logo_icon_name("deskbuddy")
        d.run()
        d.destroy()

    def quit_app(self):
        self.journal.flush()
        self.stickies.save()
        if hasattr(self, "pet"):
            self.pet.save_position()
        for w in self.widgets.values():
            w.save()
        self.quit()


def _install_error_log():
    import traceback

    path = os.path.join(storage.DATA_DIR, "deskbuddy.log")

    def hook(etype, value, tb):
        try:
            os.makedirs(storage.DATA_DIR, exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                os.chmod(path, 0o600)
                f.write("".join(traceback.format_exception(etype, value, tb)) + "\n")
        except OSError:
            pass
        sys.__excepthook__(etype, value, tb)

    sys.excepthook = hook


def main():
    from gi.repository import GLib
    GLib.set_prgname("deskbuddy")
    GLib.set_application_name("Coolby")
    _install_error_log()
    background = "--background" in sys.argv
    argv = [a for a in sys.argv if a != "--background"]
    return DeskBuddy(background).run(argv)
