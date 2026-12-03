"""Sumbot: robot abu-abu & putih yang hidup di desktop.

- matanya melirik ke kursor, berkedip, "bernapas"; mengikuti kursor dan sesekali jalan-jalan
- klik: berputar & menyapa | klik 2x: buka aplikasi | seret: pindahkan | klik kanan: menu
- musik (MPRIS): memakai headphone, bergoyang, menampilkan judul lagu;
  arahkan kursor untuk tombol sebelumnya / putar-jeda / berikutnya, scroll untuk volume, klik tengah = jeda
- aktivitas: tidur kalau lama tak ada aktivitas, duduk saat waktunya istirahat,
  bersantai di pantai/kolam renang saat akhir pekan, atau pilih sendiri lewat menu
"""
import datetime
import math
import random
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from . import art, storage

W, H = 330, 380
OX, OY = 65, 70          # posisi kotak robot (200 x 260) di dalam jendela
BAR = (48, 272, 104, 30)  # bar kontrol musik (koordinat lokal robot)

PHRASES = [
    "Halo, aku coolby.", "Waktunya istirahat sejenak.", "Musik yang bagus.",
    "Mau lanjut fokus lagi nanti?", "Sudah minum air?", "Semangat ya, bos.",
    "Jangan lupa istirahat.", "Aku temani mejamu.", "Bip bop.",
    "Regangkan badan dulu yuk.", "Kamu hebat hari ini.",
]
MUSIC_PHRASES = ["Lagunya enak.", "Bip bop, ikut goyang.", "Volume pas ya?", "Aku suka lagu ini."]

SCENE_NAMES = {
    "stand": "Normal",
    "work": "Bekerja (Laptop)",
    "analyze": "Menganalisis Grafik",
    "coffee": "Istirahat Kopi",
    "read": "Membaca Buku",
    "game": "Bermain Game",
    "drone": "Main Mini Drone",
    "chair": "Duduk Santai",
    "beach": "Pantai",
    "pool": "Kolam Renang",
    "sleep": "Tidur",
}
AUTO_SCENES = ("work", "analyze", "coffee", "read", "game", "drone")
SIZE_SCALES = {"small": 0.72, "normal": 1.0, "large": 1.30}
SIZE_LABELS = [("small", "Small"), ("normal", "Normal"), ("large", "Large")]
WEATHER_LABELS = [("clear", "Cerah"), ("cloudy", "Berawan"), ("rain", "Hujan")]
LAYER_LABELS = [
    ("smart", "Otomatis (Saat Idle / Info)"),
    ("always", "Selalu di Atas"),
    ("desktop", "Hanya di Desktop"),
]


def ease_out_back(k):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (k - 1) ** 3 + c1 * (k - 1) ** 2


class Pet(Gtk.Window):
    def __init__(self, app):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.app = app
        self.media = app.media
        self.media.on_change = self.on_media
        self.set_title("coolby")
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_app_paintable(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.layer_mode = storage.get_config("pet_layer", "smart")
        self._is_above = None
        self.peek_until = 0.0
        self.set_accept_focus(False)
        self.set_resizable(False)
        self.stick()
        self._apply_layer(above=(self.layer_mode == "always"))
        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        self.connect("realize", lambda *_: self.set_shape())

        self.size_key = storage.get_config("pet_size", "normal")
        self.scale = SIZE_SCALES.get(self.size_key, 1.0)
        self.area = Gtk.DrawingArea()
        self.area.set_size_request(int(W * self.scale), int(H * self.scale))
        self.area.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON1_MOTION_MASK
            | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK
        )
        self.area.connect("draw", self.on_draw)
        self.area.connect("button-press-event", self.on_press)
        self.area.connect("motion-notify-event", self.on_motion)
        self.area.connect("button-release-event", self.on_release)
        self.area.connect("scroll-event", self.on_scroll)
        self.add(self.area)

        now = time.monotonic()
        self.t0 = now
        self.follow = bool(storage.get_config("pet_follow", True))
        self.break_s = 60 * float(storage.get_config("break_minutes", 50))
        self.look = (0.0, 0.0)
        self.glance_goal = (0.0, 0.0)
        self.glance_until = 0.0
        self.next_glance = now + 4.0
        self.moving = False
        self.chasing = False
        self.wander_goal = None
        self.next_wander = now + 10
        self.pause_until = 0.0
        self.user_drag = False
        self.press = None
        self.clicks = []
        self.mood, self.mood_until = "normal", 0.0
        self.say_text, self.say_until = "", 0.0
        self.spin_start = None
        self.wave_until = now + 2.5
        self.blink_next, self.blink_until = now + 3, 0.0
        self.next_chat = now + random.uniform(60, 120)
        self.last_ptr, self.last_ptr_change = (0, 0), now
        self.last_set = None
        self.hover_a = 0.0
        self.arch_hover = None
        self.arm_ext, self.arms_until, self.next_arms = 0.0, 0.0, now + 6
        self.vx, self.lean = 0.0, 0.0
        self.shape_key = None

        # aktivitas: default melayang aktif dengan rotasi aktivitas otomatis
        self.scene, self.scene_since = "stand", now
        self.scene_manual, self.scene_until = False, 0.0
        self.auto_activity = bool(storage.get_config("pet_auto_activity", True))
        self.next_auto_scene = now + random.uniform(25, 45)
        self.auto_scene_until = 0.0
        self.break_until, self.break_done = 0.0, False
        self.active_since = now
        self.idle_pick = None
        self.idle_s, self.idle_next, self.idle_ok = 0.0, 0.0, None
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        except GLib.Error:
            self.bus = None
            self.idle_ok = False

        wa = self._workarea_primary()
        saved_pos = storage.get_config("pet_pos", None)
        if isinstance(saved_pos, list) and len(saved_pos) == 2:
            self.x, self.y = float(saved_pos[0]), float(saved_pos[1])
            self.clamp()
        else:
            self.x = float(wa.x + 160)
            self.y = float(wa.y + wa.height - OY - 254 - 24)
        self.move(int(self.x), int(self.y))
        self.last_set = (int(self.x), int(self.y))

        app.todos.listeners.append(self.on_todos_changed)
        GLib.timeout_add(1500, self.greet)
        GLib.timeout_add(33, self.tick)

    # ---------- layar
    def _display(self):
        return Gdk.Display.get_default()

    def _workarea_primary(self):
        d = self._display()
        return (d.get_primary_monitor() or d.get_monitor(0)).get_workarea()

    def pointer(self):
        _, x, y = self._display().get_default_seat().get_pointer().get_position()
        return x, y

    def set_pet_size(self, key):
        if key not in SIZE_SCALES:
            return
        self.size_key = key
        self.scale = SIZE_SCALES[key]
        storage.set_config("pet_size", key)
        sw, sh = int(W * self.scale), int(H * self.scale)
        self.area.set_size_request(sw, sh)
        self.resize(sw, sh)
        self.shape_key = None
        self.set_shape()
        self.spin_start = time.monotonic()
        self.set_mood("happy", 1.8)
        self.area.queue_draw()

    def set_shape(self):
        """Hanya badan robot (dan bar musik) yang menerima klik; area transparan tembus."""
        gw = self.get_window()
        if not gw:
            return
        key = (self.scene, self.media.has_player, self.size_key)
        if key == self.shape_key:
            return
        self.shape_key = key
        s = self.scale

        def rect(x, y, w, h):
            return cairo.RectangleInt(int(x * s), int(y * s), int(w * s), int(h * s))

        if self.scene == "stand":
            region = cairo.Region(rect(OX - 12, OY - 44, 224, 304))
        elif self.scene == "sleep":
            region = cairo.Region(rect(OX + 20, OY + 80, 160, 190))
        else:
            region = cairo.Region(rect(OX - 45, OY - 44, 290, 319))
        if self.media.has_player and self.scene != "sleep":
            region.union(rect(OX + BAR[0], OY + BAR[1], BAR[2], BAR[3]))
        gw.input_shape_combine_region(region, 0, 0)

    def _apply_layer(self, above):
        if self._is_above == above:
            return
        self._is_above = above
        if above:
            self.set_keep_below(False)
            self.set_keep_above(True)
            gw = self.get_window()
            if gw:
                gw.raise_()
        else:
            self.set_keep_above(False)
            self.set_keep_below(True)

    def set_layer_mode(self, mode):
        if mode not in ("smart", "always", "desktop"):
            return
        self.layer_mode = mode
        storage.set_config("pet_layer", mode)
        self._apply_layer(above=(mode == "always"))

    def peek_above(self, secs=5.0, force=False):
        """Munculkan Coolby sementara di atas jendela saat ada info/notifikasi atau dipanggil."""
        self.peek_until = max(self.peek_until, time.monotonic() + secs)
        if self.layer_mode == "smart" or force:
            self._is_above = None
            self._apply_layer(True)

    # ---------- ucapan, suasana
    def say(self, text, secs=None):
        dur = secs or (3.2 + 0.05 * len(text))
        self.say_text = text
        self.say_until = time.monotonic() + dur
        self.peek_above(dur + 0.8)

    def set_mood(self, mood, secs):
        self.mood, self.mood_until = mood, time.monotonic() + secs

    def greet(self):
        self.wave_until = time.monotonic() + 2.6
        self.set_mood("happy", 3.0)
        self.say("Halo, aku coolby. Klik kanan untuk pilih widget.", 4.5)
        return False

    def say_tasks(self, prefix=""):
        n = self.app.todos.pending(datetime.date.today())
        self.say(f"{prefix}Hari ini ada {n} tugas." if n else f"{prefix}Tidak ada tugas hari ini.")
        self.set_mood("happy", 2)

    def on_todos_changed(self):
        today = datetime.date.today()
        if self.app.todos.items(today) and self.app.todos.pending(today) == 0:
            self.say("Semua tugas hari ini selesai. Hebat!", 4.5)
            self.set_mood("happy", 4)
            self.spin_start = time.monotonic()

    def on_media(self, old_playing, old_title):
        m = self.media
        if m.playing and (not old_playing or m.title != old_title):
            if self.scene == "sleep":
                self.end_scene(None)
            self.say(f"Memutar: {m.now_playing()}", 5.5)
        elif not m.playing and old_playing:
            self.say("Musik dijeda.", 2.5)
        self.set_shape()

    def react(self):
        now = time.monotonic()
        self.clicks = [c for c in self.clicks if now - c < 3] + [now]
        self.spin_start = now
        self.set_mood("happy", 2.2)
        if len(self.clicks) >= 5:
            self.say("Hihi, geli! Sudah ya!")
            self.clicks = []
        elif random.random() < 0.3:
            self.say_tasks()
        else:
            self.say(random.choice(MUSIC_PHRASES if self.media.playing and random.random() < .6 else PHRASES))

    # ---------- aktivitas
    def set_scene(self, name, manual=False, msg=None):
        now = time.monotonic()
        self.scene, self.scene_since = name, now
        self.scene_manual = manual
        self.scene_until = now + 600 if manual else 0.0
        self.chasing, self.wander_goal = False, None
        self.set_shape()
        if msg is None:
            msg = {
                "sleep": "Zzz... selamat tidur.",
                "chair": "Duduk dulu sambil istirahat.",
                "beach": "Waktunya santai sebentar.",
                "pool": "Segarnya, santai dulu.",
                "work": "Lagi fokus kerja bareng kamu.",
                "analyze": "Aku bantu cek data dulu.",
                "coffee": "Saatnya istirahat kopi sebentar.",
                "read": "Lagi baca-baca bentar.",
                "game": "Main game sebentar biar segar.",
                "drone": "Lagi uji coba mini drone.",
            }.get(name)
        if msg:
            self.say(msg, 4)

    def end_scene(self, msg="Oke, kembali bekerja!"):
        self.set_scene("stand", msg="")
        self.break_until = 0.0
        self.idle_pick = None
        self.active_since = time.monotonic()
        self.set_mood("happy", 2)
        self.spin_start = time.monotonic()
        if msg:
            self.say(msg)

    def poll_idle(self, now):
        if now < self.idle_next:
            return
        self.idle_next = now + 2
        if self.idle_ok is not False:
            try:
                r = self.bus.call_sync(
                    "org.gnome.Mutter.IdleMonitor", "/org/gnome/Mutter/IdleMonitor/Core",
                    "org.gnome.Mutter.IdleMonitor", "GetIdletime", None, GLib.VariantType("(t)"),
                    Gio.DBusCallFlags.NONE, 200, None)
                self.idle_s, self.idle_ok = r.unpack()[0] / 1000.0, True
                return
            except GLib.Error:
                self.idle_ok = False
        self.idle_s = now - self.last_ptr_change   # cadangan: berdasarkan gerakan kursor

    def update_scene(self, now):
        if self.scene_manual:
            if now > self.scene_until:
                self.end_scene("Liburan selesai!")
            return
        idle = self.idle_s
        playing = self.media.playing
        dt = datetime.datetime.now()
        night = dt.hour >= 23 or dt.hour < 5
        weekend = dt.weekday() >= 5
        if idle >= 120:
            self.active_since, self.break_done = now, False
        sleep_after = 120 if night else 600
        if self.scene == "stand":
            want = None
            if idle > sleep_after and not playing:
                want = "sleep"
            elif idle > 180:
                if self.idle_pick is None:
                    self.idle_pick = random.choice(["coffee", "read", "game", "beach"]) if weekend else random.choice(["coffee", "read", "drone"])
                want = self.idle_pick
            elif now - self.active_since > self.break_s and not self.break_done:
                self.break_done = True
                self.break_until = now + 300
                self.set_scene("coffee", msg="Sudah lama bekerja. Istirahat kopi 5 menit yuk.")
                return
            elif self.auto_activity and now > self.next_auto_scene and not self.user_drag:
                pomo_on = bool(getattr(getattr(self.app, "pomodoro_w", None), "running", False))
                if pomo_on:
                    pool = ("work", "analyze")
                elif self.app.weather_state == "rain":
                    pool = ("coffee", "read", "work")
                else:
                    pool = AUTO_SCENES
                pick = random.choice(pool)
                self.set_scene(pick, manual=False, msg="")
                self.auto_scene_until = now + random.uniform(35, 70)
                self.next_auto_scene = self.auto_scene_until + random.uniform(30, 65)
                return
            if want:
                self.set_scene(want)
        elif self.break_until:
            if now > self.break_until:
                self.end_scene("Istirahat selesai. Semangat!")
        elif self.auto_scene_until:
            if now > self.auto_scene_until:
                self.auto_scene_until = 0.0
                self.set_scene("stand", manual=False, msg="")
        elif idle < 5:
            self.end_scene("Selamat datang kembali!" if self.scene != "sleep" else "Hoaam... selamat datang kembali!")
        elif self.scene != "sleep" and idle > sleep_after and not playing:
            self.set_scene("sleep")

    # ---------- input
    def on_press(self, _w, e):
        if e.button == 3:
            self.show_menu(e)
            return True
        if e.button == 2:
            self.media.play_pause()
            return True
        if e.button == 1:
            ex, ey = e.x / self.scale, e.y / self.scale
            # Cek klik pada 3 tombol arch di atas kepala Coolby (Ngobrol, Game, Aplikasi)
            if self.hover_a > 0.35 and self.scene != "sleep" and time.monotonic() >= self.say_until:
                for key, _lbl, bx, by, _col in art.ARCH_BUTTONS:
                    if math.hypot(ex - (OX + bx), ey - (OY + by)) <= 24:
                        self.press = None
                        if key == "chat":
                            self.app.open_claude_chat()
                        elif key == "game":
                            self.app.open_tictactoe()
                        elif key == "tools":
                            self.app.open_tools_popup()
                        elif key == "apps":
                            self.app.launcher.toggle_near_pet()
                        return True
            if self.hover_a > 0.3 and self.media.has_player and self.scene != "sleep":
                bx, by, bw, bh = BAR
                if OX + bx <= ex <= OX + bx + bw and OY + by <= ey <= OY + by + bh:
                    if ex < OX + 86.5:
                        self.media.prev()
                    elif ex < OX + 112.5:
                        self.media.play_pause()
                    else:
                        self.media.next()
                    self.press = None
                    return True
            if e.type == Gdk.EventType._2BUTTON_PRESS:
                self.press = None
                self.app.toggle_widgets()
                return True
            if e.type == Gdk.EventType.BUTTON_PRESS:
                self.press = (e.x_root, e.y_root)
                wx, wy = self.get_position()      # posisi asli, bisa beda dari self.x/y
                self.grab_offset = (e.x_root - wx, e.y_root - wy)
            return True
        return False

    def _drag_to(self, e):
        self.x = e.x_root - self.grab_offset[0]
        self.y = e.y_root - self.grab_offset[1]
        self.last_set = (int(self.x), int(self.y))
        self.move(*self.last_set)

    def on_motion(self, _w, e):
        if self.user_drag:
            self._drag_to(e)
            return True
        if self.press and (e.state & Gdk.ModifierType.BUTTON1_MASK):
            if math.hypot(e.x_root - self.press[0], e.y_root - self.press[1]) > 6:
                self.press = None
                self.user_drag = True
                self.wander_goal, self.chasing = None, False
                self.pause_until = time.monotonic() + 8
                if self.scene != "stand":
                    self.end_scene(None)
                self.set_mood("surprised", 2)
                self.say("Wuaa! Mau dibawa ke mana?", 2.5)
                self._drag_to(e)
        return True

    def on_release(self, _w, e):
        if e.button == 1 and self.user_drag:
            self.user_drag = False
            self.pause_until = time.monotonic() + 8
            self.clamp()
            self.move(int(self.x), int(self.y))
            self.save_position()
        elif e.button == 1 and self.press:
            self.press = None
            now = time.monotonic()
            self.wave_until = now + 2.0
            if self.scene != "stand":
                self.end_scene("Hoaam... aku bangun." if self.scene == "sleep" else "Oke, kembali bekerja.")
            else:
                self.react()
                self.set_mood("excited", 1.5)
        return True

    def on_scroll(self, _w, e):
        if not self.media.has_player:
            return False
        d = 0
        if e.direction == Gdk.ScrollDirection.UP:
            d = 1
        elif e.direction == Gdk.ScrollDirection.DOWN:
            d = -1
        elif e.direction == Gdk.ScrollDirection.SMOOTH:
            _ok, _dx, dy = e.get_scroll_deltas()
            d = -1 if dy > 0 else (1 if dy < 0 else 0)
        if d:
            vol = self.media.change_volume(0.05 * d)
            if vol is not None:
                self.say(f"Volume {vol}%" if vol >= 0 else "Volume diubah", 1.6)
        return True

    def show_menu(self, e):
        menu = Gtk.Menu()

        def item(label, cb, check=None, sensitive=True, parent=None):
            if check is None:
                mi = Gtk.MenuItem(label=label)
            else:
                mi = Gtk.CheckMenuItem(label=label)
                mi.set_active(check)
            mi.set_sensitive(sensitive)
            if cb:
                mi.connect("activate", lambda _i: cb())
            (parent or menu).append(mi)
            return mi

        def sep():
            menu.append(Gtk.SeparatorMenuItem())

        # Akses cepat Coolby Chat & Game
        item("Coolby Chat", self.app.open_claude_chat)
        item("Main Tic-Tac-Toe", self.app.open_tictactoe)
        item("Widget ke depan", self.app.toggle_front, check=self.app.widgets_front)

        # Submenu Buka Aplikasi cepat
        from .launcher import QUICK_APPS, launch_app
        appm = Gtk.Menu()
        for key, label, _ic, _col, _cmds in QUICK_APPS:
            item(label, lambda k=key: launch_app(k, pet=self), parent=appm)
        appm.append(Gtk.SeparatorMenuItem())
        item("Buka Quick Launcher (Ctrl+Shift+Q)", self.app.summon_coolby, parent=appm)
        approot = Gtk.MenuItem(label="Buka Aplikasi")
        approot.set_submenu(appm)
        menu.append(approot)

        # Submenu Widget Desktop (bisa dipilih satu per satu)
        wm = Gtk.Menu()
        for key, label in self.app.WIDGET_LABELS:
            item(label, lambda k=key: self.app.toggle_widget(k),
                 check=self.app.widget_visible(key), parent=wm)
        wm.append(Gtk.SeparatorMenuItem())
        item("Sticky note baru", self.app.stickies.new, parent=wm)
        item("Tampilkan semua sticky", self.app.stickies.present_all, parent=wm)
        wm.append(Gtk.SeparatorMenuItem())
        item("Mode Transparan Penuh (Pure Overlay)", self.app.toggle_pure_overlay,
             check=self.app.pure_overlay, parent=wm)
        item("Atur ulang posisi widget", self.app.reset_widget_positions, parent=wm)
        wroot = Gtk.MenuItem(label="Widget Desktop")
        wroot.set_submenu(wm)
        menu.append(wroot)
        sep()
        if self.media.has_player:
            item(self.media.now_playing()[:40], None, sensitive=False)
            item("Jeda" if self.media.playing else "Putar", self.media.play_pause)
            item("Berikutnya", self.media.next)
            item("Sebelumnya", self.media.prev)
            sep()
        sub = Gtk.Menu()
        item("Aktivitas otomatis (berganti sendiri)", self.toggle_auto_activity,
             check=self.auto_activity, parent=sub)
        sub.append(Gtk.SeparatorMenuItem())
        for key, label in SCENE_NAMES.items():
            mi = Gtk.CheckMenuItem(label=label)
            mi.set_active(self.scene == key)
            mi.connect("activate", lambda i, k=key: i.get_active() and self.pick_scene(k))
            sub.append(mi)
        root = Gtk.MenuItem(label="Aktivitas coolby")
        root.set_submenu(sub)
        menu.append(root)

        # Submenu Ukuran Coolby (Small / Normal / Large)
        szm = Gtk.Menu()
        for key, label in SIZE_LABELS:
            item(label, lambda k=key: self.set_pet_size(k), check=(self.size_key == key), parent=szm)
        szroot = Gtk.MenuItem(label="Ukuran coolby")
        szroot.set_submenu(szm)
        menu.append(szroot)

        # Submenu Tampilan Layer (Smart / Selalu di Atas / Hanya di Desktop)
        lym = Gtk.Menu()
        for key, label in LAYER_LABELS:
            item(label, lambda k=key: self.set_layer_mode(k), check=(self.layer_mode == key), parent=lym)
        lyroot = Gtk.MenuItem(label="Tampilan Layer")
        lyroot.set_submenu(lym)
        menu.append(lyroot)

        # Submenu Cuaca (berpengaruh ke efek hujan/cerah pada Coolby & widget cuaca)
        wtm = Gtk.Menu()
        for key, label in WEATHER_LABELS:
            item(label, lambda k=key: self.app.set_weather(k), check=(self.app.weather_state == key), parent=wtm)
        wtm.append(Gtk.SeparatorMenuItem())
        item("Ganti Lokasi Kota...", self.app.choose_weather_city, parent=wtm)
        item("Deteksi Lokasi Otomatis", self.app.auto_detect_weather, parent=wtm)
        wtroot = Gtk.MenuItem(label="Cuaca")
        wtroot.set_submenu(wtm)
        menu.append(wtroot)
        item("Ngobrol", lambda: (self.say(random.choice(PHRASES)), self.set_mood("happy", 2)))
        item("Ada tugas apa hari ini?", self.say_tasks)
        item("Ikuti kursor & jalan-jalan", self.toggle_follow, check=self.follow)
        sep()
        setm = Gtk.Menu()
        item("Buka folder jurnal", self.app.open_journal_folder, parent=setm)
        item("Ganti folder jurnal...", self.app.choose_journal_dir, parent=setm)
        item("Jalankan otomatis saat login", self.app.toggle_autostart, check=self.app.autostart_on(), parent=setm)
        item("Tentang DeskBuddy", self.app.about, parent=setm)
        setroot = Gtk.MenuItem(label="Pengaturan")
        setroot.set_submenu(setm)
        menu.append(setroot)
        item("Keluar", self.app.quit_app)
        menu.show_all()
        menu.popup_at_pointer(e)

    def toggle_auto_activity(self):
        self.auto_activity = not self.auto_activity
        storage.set_config("pet_auto_activity", self.auto_activity)
        self.auto_scene_until = 0.0
        self.next_auto_scene = time.monotonic() + random.uniform(15, 30)
        self.say("Aktivitas otomatis aktif." if self.auto_activity else "Aktivitas otomatis dimatikan.", 2.5)

    def pick_scene(self, key):
        self.auto_scene_until = 0.0
        if key == "stand":
            self.end_scene("Siap bekerja!")
        else:
            self.set_scene(key, manual=True)

    def toggle_follow(self):
        self.follow = not self.follow
        storage.set_config("pet_follow", self.follow)
        self.chasing, self.wander_goal = False, None
        self.say("Oke, aku jalan-jalan!" if self.follow else "Oke, aku diam di sini.")

    # ---------- animasi & gerak
    def save_position(self):
        storage.set_config("pet_pos", [int(round(self.x)), int(round(self.y))])

    def clamp(self):
        wa = self._display().get_monitor_at_point(int(self.x + W / 2), int(self.y + H / 2)).get_workarea()
        self.x = max(wa.x - OX - 70, min(self.x, wa.x + wa.width - OX - 130))
        self.y = max(wa.y - OY - 80, min(self.y, wa.y + wa.height - OY - 254 + 8))

    def tick(self):
        now = time.monotonic()
        px, py = self.pointer()
        if math.hypot(px - self.last_ptr[0], py - self.last_ptr[1]) > 2:
            self.last_ptr, self.last_ptr_change = (px, py), now
        self.poll_idle(now)
        self.update_scene(now)
        # Smart layering: muncul di atas window saat ada info/notifikasi atau user sedang idle (>30 dtk)
        if self.layer_mode == "smart":
            idle_now = self.idle_s if self.idle_ok else (now - self.last_ptr_change)
            want_above = (now < self.peek_until) or (now < self.say_until) or (idle_now >= 30) or self.user_drag
            self._apply_layer(want_above)
        elif self.layer_mode == "always":
            self._apply_layer(True)
        else:
            self._apply_layer(False)

        cx, cy = self.x + (OX + 100) * self.scale, self.y + (OY + 125) * self.scale
        dx, dy = px - cx, py - cy
        dist = math.hypot(dx, dy) or 1.0
        if now - self.last_ptr_change < 3.0:
            k = min(1.0, dist / 250)
            target_look = (dx / dist * k, dy / dist * k)
        else:
            # Lihat-lihat sekitar secara alami saat kursor diam
            if now > self.next_glance:
                if self.app.weather_state == "rain" and random.random() < 0.55:
                    self.glance_goal = (random.uniform(-0.6, 0.6), -0.85)
                else:
                    self.glance_goal = (random.uniform(-0.9, 0.9), random.uniform(-0.5, 0.35))
                self.glance_until = now + random.uniform(1.4, 2.8)
                self.next_glance = now + random.uniform(3.2, 6.5)
                if random.random() < 0.35:
                    self.set_mood("curious", 1.8)
            target_look = self.glance_goal if now < self.glance_until else (0.0, 0.0)
        self.look = (
            self.look[0] + (target_look[0] - self.look[0]) * 0.14,
            self.look[1] + (target_look[1] - self.look[1]) * 0.14,
        )

        if self.user_drag:
            self.moving = False
        else:
            prev_x = self.x
            self.moving = self._auto_move(now, px, py, dist) if self.scene == "stand" else False
            self.vx = self.x - prev_x
        self.lean += (max(-1.0, min(1.0, self.vx / 9)) * 0.16 - self.lean) * 0.2
        # lengan: biasanya tersembunyi, sesekali muncul sebentar lalu masuk lagi
        if now > self.next_arms:
            self.arms_until = now + random.uniform(2.5, 4.0)
            self.next_arms = now + random.uniform(8, 16)
        want = 1.0 if (now < self.arms_until or (self.mood == "happy" and now < self.mood_until)) else 0.0
        self.arm_ext += (want - self.arm_ext) * 0.12

        wx, wy = (px - self.x) / self.scale, (py - self.y) / self.scale
        over_body = OX + 20 <= wx <= OX + 180 and OY + 15 <= wy <= OY + 305
        over_arch = (self.hover_a > 0.2) and (OX - 12 <= wx <= OX + 212 and OY - 44 <= wy <= OY + 55)
        over = over_body or over_arch
        target = 1.0 if (over and self.scene != "sleep" and not self.user_drag) else 0.0
        self.hover_a += (target - self.hover_a) * 0.24

        # Deteksi tombol arch mana yang sedang disorot
        self.arch_hover = None
        if self.hover_a > 0.35 and self.scene != "sleep":
            for key, _lbl, bx, by, _col in art.ARCH_BUTTONS:
                if math.hypot(wx - (OX + bx), wy - (OY + by)) <= 24:
                    self.arch_hover = key
                    break

        if now > self.blink_next:
            self.blink_until = now + 0.14
            self.blink_next = now + random.uniform(2.5, 5.5)
        if self.scene == "stand" and now > self.next_chat and now > self.say_until:
            self.next_chat = now + random.uniform(90, 180)
            if self.media.playing and random.random() < 0.4:
                self.say(random.choice(MUSIC_PHRASES))
            elif random.random() < 0.5:
                self.say_tasks()
            else:
                self.say(random.choice(PHRASES))

        self.area.queue_draw()
        return True

    def _auto_move(self, now, px, py, dist):
        if not self.follow or now < self.pause_until:
            return False
        moved = False
        if self.chasing:
            if dist < 170:
                self.chasing = False
        elif dist > 320:
            self.chasing, self.wander_goal = True, None
        if self.chasing:
            gx, gy = px - 75, py - 150
            vx, vy = (gx - self.x) * 0.06, (gy - self.y) * 0.06
            m = math.hypot(vx, vy)
            if m > 11:
                vx, vy = vx / m * 11, vy / m * 11
            self.x += vx
            self.y += vy
            moved = m > 0.6
        elif self.wander_goal:
            gx, gy = self.wander_goal
            d = math.hypot(gx - self.x, gy - self.y)
            if d < 4:
                self.wander_goal = None
                self.next_wander = now + random.uniform(8, 20)
            else:
                step = min(2.4, d)
                self.x += (gx - self.x) / d * step
                self.y += (gy - self.y) / d * step
                moved = True
        elif now - self.last_ptr_change > 12 and now > self.next_wander:
            self.wander_goal = (self.x + random.uniform(-260, 260), self.y + random.uniform(-40, 40))
        self.clamp()
        ix, iy = int(round(self.x)), int(round(self.y))
        if (ix, iy) != self.last_set:
            self.move(ix, iy)
            self.last_set = (ix, iy)
        return moved

    # ---------- gambar
    def eye_state(self, now):
        if now < self.mood_until:
            return self.mood
        return "blink" if now < self.blink_until else "normal"

    def on_draw(self, _area, cr):
        now = time.monotonic()
        t = now - self.t0
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        cr.scale(self.scale, self.scale)

        eyes = self.eye_state(now)
        hp = self.media.playing and self.scene != "sleep"
        cr.save()
        cr.translate(OX, OY)
        k = min(1.0, (now - self.scene_since) / 0.35)
        if k < 1.0:
            s = 0.7 + 0.3 * ease_out_back(k)
            cr.translate(100, 255)
            cr.scale(s, s)
            cr.translate(-100, -255)
        if self.scene == "stand":
            sx, sy, jump, rot = 1.0, 1.0, 0.0, 0.0
            if self.spin_start:
                a = (now - self.spin_start) / 0.9
                if a >= 1:
                    self.spin_start = None
                else:
                    jump = abs(math.sin(a * 2 * math.pi)) * 26 * (1 - 0.4 * a)   # dua lompatan kecil
                    land = max(0.0, (6 - jump) / 6) * 0.07                       # gepeng saat mendarat
                    sx, sy = 1 + land * 0.8, 1 - land
                    rot = math.sin(a * 4 * math.pi) * 0.06 * (1 - a)
            cr.translate(100, 254)
            cr.rotate(rot)
            cr.scale(sx, sy)
            cr.translate(-100, -254 - jump)
            wave = 1.0 if now < self.wave_until else 0.0
            art.scene_stand(cr, t, look=self.look, eyes=eyes, walk=(t if self.moving else None),
                            headphones=hp, talking=now < self.say_until, arms=self.arm_ext, lean=self.lean,
                            wave=wave, blush=False, weather=self.app.weather_state, cool=self.hover_a)
        else:
            wave = 1.0 if now < self.wave_until else 0.0
            art.SCENES[self.scene](cr, t, look=self.look, eyes=eyes, headphones=hp,
                                   wave=wave, blush=False, cool=self.hover_a)
        cr.restore()

        if self.hover_a > 0.02 and self.media.has_player and self.scene != "sleep":
            cr.save()
            cr.translate(OX, OY)
            art.controls(cr, self.media.playing, self.hover_a)
            cr.restore()
        if self.say_text and now < self.say_until:
            art.bubble(cr, self.say_text, cx=W / 2, y=2, width=W, alpha=min(1.0, (self.say_until - now) / 0.4))
        elif self.hover_a > 0.02 and self.scene != "sleep":
            cr.save()
            cr.translate(OX, OY)
            art.hover_arch(cr, self.hover_a, self.arch_hover)
            cr.restore()
        return False
