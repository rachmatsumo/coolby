"""Widget overlay desktop independen (borderless, draggable, tanpa emoji, ikon vektor kustom).

Setiap widget adalah jendela transparan mandiri yang menempel di desktop dan dapat
dipilih/disembunyikan satu per satu melalui klik kanan pada widget atau pada Coolby.
"""
import ast
import datetime
import math
import operator
import os
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

try:
    import psutil
except ImportError:
    psutil = None

from . import storage
from .drag import Drag
from .icons import Icon, icon_button

FILE = "widgets.json"
MARGIN = 16


def _build_overlay_menu(app, widget_key, is_pinned, on_toggle_pin, on_hide):
    """Menu klik kanan terpadu untuk setiap widget overlay."""
    menu = Gtk.Menu()

    def add_item(label, cb, check=None, parent=None):
        if check is None:
            mi = Gtk.MenuItem(label=label)
        else:
            mi = Gtk.CheckMenuItem(label=label)
            mi.set_active(check)
        if cb:
            mi.connect("activate", lambda _i: cb())
        (parent or menu).append(mi)
        return mi

    add_item("Sematkan di atas jendela lain", on_toggle_pin, check=is_pinned)
    add_item("Sembunyikan widget ini", on_hide)
    menu.append(Gtk.SeparatorMenuItem())

    sub = Gtk.Menu()
    for key, label in app.WIDGET_LABELS:
        add_item(label, lambda k=key: app.toggle_widget(k), check=app.widget_visible(key), parent=sub)
    sub.append(Gtk.SeparatorMenuItem())
    add_item("Sticky note baru", app.stickies.new, parent=sub)
    root = Gtk.MenuItem(label="Pilih Widget Desktop")
    root.set_submenu(sub)
    menu.append(root)

    add_item("Mode Transparan Penuh (Pure Overlay)", app.toggle_pure_overlay, check=app.pure_overlay)
    if widget_key == "weather":
        menu.append(Gtk.SeparatorMenuItem())
        add_item("Ganti Lokasi Kota...", app.choose_weather_city)
        add_item("Deteksi Lokasi Otomatis", app.auto_detect_weather)
    add_item("Atur ulang posisi semua widget", app.reset_widget_positions)
    menu.show_all()
    return menu


class OverlayCard(Gtk.Window):
    """Jendela overlay desktop independen tanpa titlebar/tombol kontrol jendela."""

    def __init__(self, app, key, default_cfg):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.app = app
        self.key = key
        self.default_cfg = dict(default_cfg)
        self.cfg = dict(default_cfg)
        self.cfg.update(storage.load_json(FILE, {}).get(key, {}))
        self._save_id = 0

        self.set_title(f"coolby-{key}")
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_app_paintable(True)
        self.set_resizable(False)
        self.stick()
        self._ready = False

        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        self.connect("draw", self._clear_bg)
        self.get_style_context().add_class("deskwin")

        self.set_default_size(self.cfg["w"], self.cfg["h"])
        self._apply_stack()

        # EventBox agar seluruh area kartu bisa digeser & diklik kanan
        self.ebox = Gtk.EventBox()
        self.ebox.set_visible_window(False)
        self.ebox.connect("button-press-event", self._on_press)
        self._mover = Drag(self, self.ebox)

        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.card.get_style_context().add_class("overlay-card")
        self.card.set_margin_start(MARGIN)
        self.card.set_margin_end(MARGIN)
        self.card.set_margin_top(MARGIN)
        self.card.set_margin_bottom(MARGIN)

        self.ebox.add(self.card)
        self.add(self.ebox)

        self.connect("configure-event", self._on_configure)
        self.connect("delete-event", lambda *_: (self.hide_widget(), True)[1])
        self._place()
        GLib.timeout_add(450, self._mark_ready)

    def _mark_ready(self):
        self._ready = True
        return False

    @staticmethod
    def _clear_bg(_w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        return False

    def set_pure_overlay(self, pure):
        ctx = self.card.get_style_context()
        if pure:
            ctx.add_class("pure-overlay")
        else:
            ctx.remove_class("pure-overlay")

    def _place(self):
        x, y = self.cfg["x"], self.cfg["y"]
        w, h = self.cfg["w"], self.cfg["h"]
        display = Gdk.Display.get_default()
        if display:
            wa = display.get_monitor_at_point(x + w // 2, y + h // 2).get_workarea()
            x = max(wa.x - MARGIN, min(x, wa.x + wa.width - w + MARGIN))
            y = max(wa.y - MARGIN, min(y, wa.y + wa.height - h + MARGIN))
        self.move(int(x), int(y))

    def reset_position(self):
        self.cfg["x"] = self.default_cfg["x"]
        self.cfg["y"] = self.default_cfg["y"]
        self._place()
        self._schedule_save()

    def _apply_stack(self):
        pin = bool(self.cfg.get("pin", False))
        self.set_keep_above(pin)
        self.set_keep_below(not pin)

    def toggle_pin(self):
        self.cfg["pin"] = not self.cfg.get("pin", False)
        self._apply_stack()
        self._schedule_save()

    def _on_press(self, _w, e):
        if e.button == 1 and e.type == Gdk.EventType.BUTTON_PRESS:
            self._mover.start(e)
            return True
        if e.button == 3:
            menu = _build_overlay_menu(
                self.app, self.key, bool(self.cfg.get("pin", False)),
                self.toggle_pin, self.hide_widget,
            )
            menu.popup_at_pointer(e)
            return True
        return False

    def _on_configure(self, *_):
        if not self._ready or not self.get_visible():
            return False
        x, y = self.get_position()
        self.cfg["x"], self.cfg["y"] = x, y
        self._schedule_save()
        return False

    def hide_widget(self):
        if self._ready and self.get_visible():
            x, y = self.get_position()
            self.cfg["x"], self.cfg["y"] = x, y
        self.cfg["visible"] = False
        self.hide()
        self.save()

    def reveal(self, front=False):
        self._ready = False
        self.cfg["visible"] = True
        self._place()
        self.show_all()
        self._place()
        self._apply_stack()
        if front:
            self.present()
        GLib.timeout_add(350, self._mark_ready)
        self.save()

    def _schedule_save(self):
        if self._save_id:
            GLib.source_remove(self._save_id)
        self._save_id = GLib.timeout_add(400, self.save)

    def save(self):
        self._save_id = 0
        all_cfg = storage.load_json(FILE, {})
        all_cfg[self.key] = dict(self.cfg)
        storage.save_json(FILE, all_cfg)
        return False


def _widget_header(icon_name, title, color="mint", right_text=None):
    """Header mikro bergaya design system: ikon vektor + label uppercase tipis."""
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    row.pack_start(Icon(icon_name, 14, color=color), False, False, 0)
    lbl = Gtk.Label(label=title.upper(), xalign=0)
    lbl.get_style_context().add_class("ov-kicker")
    row.pack_start(lbl, True, True, 0)
    right_lbl = None
    if right_text is not None:
        right_lbl = Gtk.Label(label=right_text, xalign=1)
        right_lbl.get_style_context().add_class("ov-meta")
        row.pack_end(right_lbl, False, False, 0)
    return row, right_lbl


# ================================================================== 1. System Monitor
class _SystemGauges(Gtk.DrawingArea):
    def __init__(self):
        super().__init__()
        self.set_size_request(236, 76)
        self.cpu, self.ram, self.disk = 24.0, 62.0, 50.0
        self.connect("draw", self.on_draw)
        self.update_stats()
        GLib.timeout_add(2000, self.update_stats)

    def update_stats(self):
        if psutil:
            try:
                self.cpu = psutil.cpu_percent(interval=None)
                self.ram = psutil.virtual_memory().percent
                self.disk = psutil.disk_usage(os.path.expanduser("~")).percent
            except Exception:
                pass
        self.queue_draw()
        return True

    def on_draw(self, _w, cr):
        alloc = self.get_allocation()
        w, h = alloc.width, alloc.height
        items = [
            ("CPU", self.cpu, (0.20, 0.83, 0.60)),
            ("RAM", self.ram, (0.13, 0.83, 0.93)),
            ("DISK", self.disk, (0.65, 0.55, 0.98)),
        ]
        step = w / 3.0
        r = min(step * 0.36, h * 0.35)
        for i, (label, val, col) in enumerate(items):
            cx = step * i + step / 2.0
            cy = h * 0.43

            # Track lingkaran halus
            cr.new_sub_path()
            cr.set_line_width(4.2)
            cr.set_source_rgba(col[0], col[1], col[2], 0.18)
            cr.arc(cx, cy, r, 0, 2 * math.pi)
            cr.stroke()

            # Arc aktif + glow tipis
            v = max(0.0, min(100.0, val))
            if v > 0:
                a0 = -math.pi / 2
                a1 = a0 + (v / 100.0) * 2 * math.pi
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                cr.new_sub_path()
                cr.set_source_rgba(col[0], col[1], col[2], 0.25)
                cr.set_line_width(8.0)
                cr.arc(cx, cy, r, a0, a1)
                cr.stroke()
                cr.new_sub_path()
                cr.set_source_rgba(col[0], col[1], col[2], 0.98)
                cr.set_line_width(4.2)
                cr.arc(cx, cy, r, a0, a1)
                cr.stroke()

            # Angka persentase
            cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(11.0)
            cr.set_source_rgba(0.96, 0.98, 1.0, 0.96)
            txt = f"{int(round(v))}%"
            e = cr.text_extents(txt)
            cr.move_to(cx - e.x_advance / 2, cy + e.height / 2)
            cr.show_text(txt)

            # Label bawah
            cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(8.5)
            cr.set_source_rgba(0.75, 0.82, 0.90, 0.78)
            el = cr.text_extents(label)
            cr.move_to(cx - el.x_advance / 2, h - 2)
            cr.show_text(label)
        return False


class SystemMonitorOverlay(OverlayCard):
    def __init__(self, app, default_cfg):
        super().__init__(app, "sysmon", default_cfg)
        hdr, _ = _widget_header("activity", "System", color="mint", right_text="LIVE")
        self.card.pack_start(hdr, False, False, 0)
        self.gauges = _SystemGauges()
        self.card.pack_start(self.gauges, True, True, 0)


# ================================================================== 2. Pomodoro
class PomodoroOverlay(OverlayCard):
    def __init__(self, app, default_cfg):
        super().__init__(app, "pomodoro", default_cfg)
        self.total_sec = 25 * 60
        self.remaining = self.total_sec
        self.running = False
        self.cycle = 1

        hdr, self.badge = _widget_header("timer", "Focus", color="amber", right_text="1 / 4")
        self.card.pack_start(hdr, False, False, 0)

        self.time_lbl = Gtk.Label()
        self.time_lbl.get_style_context().add_class("ov-clock")
        self.card.pack_start(self.time_lbl, True, True, 2)

        # Progress bar vektor tipis
        self.prog = Gtk.DrawingArea()
        self.prog.set_size_request(160, 5)
        self.prog.connect("draw", self._draw_bar)
        self.card.pack_start(self.prog, False, False, 2)

        # Tombol vektor kustom (tanpa emoji)
        btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btns.set_halign(Gtk.Align.CENTER)
        self.play_icon = Icon("play", 15, color="mint")
        self.btn_play = Gtk.Button()
        self.btn_play.add(self.play_icon)
        self.btn_play.set_can_focus(False)
        self.btn_play.set_tooltip_text("Mulai / Jeda")
        self.btn_play.get_style_context().add_class("ov-pill-btn")
        self.btn_play.connect("clicked", self._toggle)

        btn_reset = icon_button("reset", "Ulangi timer", self._reset, size=15, flat=False, color="muted")
        btn_reset.get_style_context().add_class("ov-pill-btn")

        btns.pack_start(self.btn_play, False, False, 0)
        btns.pack_start(btn_reset, False, False, 0)
        self.card.pack_start(btns, False, False, 0)

        self._update_display()
        GLib.timeout_add_seconds(1, self._tick)

    def _draw_bar(self, _w, cr):
        alloc = self.prog.get_allocation()
        w, h = alloc.width, alloc.height
        cr.set_source_rgba(1, 1, 1, 0.14)
        cr.rectangle(0, 0, w, h)
        cr.fill()
        ratio = 1.0 - (self.remaining / self.total_sec)
        if ratio > 0:
            cr.set_source_rgba(0.20, 0.83, 0.60, 0.95)
            cr.rectangle(0, 0, w * ratio, h)
            cr.fill()
        return False

    def _toggle(self, _b):
        self.running = not self.running
        self.play_icon.set_icon("pause" if self.running else "play", "amber" if self.running else "mint")

    def _reset(self):
        self.running = False
        self.remaining = self.total_sec
        self.play_icon.set_icon("play", "mint")
        self._update_display()

    def _tick(self):
        if self.running and self.remaining > 0:
            self.remaining -= 1
            self._update_display()
            if self.remaining == 0:
                self.running = False
                self.play_icon.set_icon("play", "mint")
                self.cycle = (self.cycle % 4) + 1
                self.badge.set_text(f"{self.cycle} / 4")
                if hasattr(self.app, "pet"):
                    self.app.pet.say("Sesi fokus selesai. Istirahat sebentar yuk.", 5.0)
                    self.app.pet.set_mood("happy", 4.0)
        return True

    def _update_display(self):
        m, s = divmod(self.remaining, 60)
        self.time_lbl.set_markup(f"<span font='22' weight='bold' font_family='Monospace'>{m:02d}:{s:02d}</span>")
        self.prog.queue_draw()


# ================================================================== 3. Weather
WEATHER_INFO = {
    "clear": ("sun", "amber", "29°", "Cerah", "H 31°  L 24°"),
    "cloudy": ("sun_cloud", "amber", "28°", "Cerah Berawan", "H 30°  L 24°"),
    "rain": ("rain", "sky", "24°", "Hujan Ringan", "H 26°  L 22°"),
}


class WeatherOverlay(OverlayCard):
    def __init__(self, app, default_cfg):
        super().__init__(app, "weather", default_cfg)
        hdr, self.clock_lbl = _widget_header("map_pin", self.app.weather_city, color="sky",
                                             right_text=datetime.datetime.now().strftime("%H:%M"))
        # Simpan referensi label kota agar bisa berubah dinamis
        self.city_lbl = hdr.get_children()[1]
        self.card.pack_start(hdr, False, False, 0)

        mid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.deg_lbl = Gtk.Label(xalign=0)
        mid.pack_start(self.deg_lbl, True, True, 0)
        self.w_icon = Icon("sun_cloud", 34, color="amber")
        mid.pack_end(self.w_icon, False, False, 0)
        self.card.pack_start(mid, True, True, 0)

        foot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.cond_lbl = Gtk.Label(xalign=0)
        self.cond_lbl.get_style_context().add_class("ov-sub")
        self.hl_lbl = Gtk.Label(xalign=1)
        self.hl_lbl.get_style_context().add_class("ov-meta")
        foot.pack_start(self.cond_lbl, True, True, 0)
        foot.pack_end(self.hl_lbl, False, False, 0)
        self.card.pack_start(foot, False, False, 0)

        self.apply_weather(self.app.weather_state)
        GLib.timeout_add_seconds(30, self._refresh_clock)

    def apply_weather(self, state, temp=None, desc=None, city=None, hl=None):
        ic, col, def_t, def_d, def_hl = WEATHER_INFO.get(state, WEATHER_INFO["cloudy"])
        self.is_live = temp is not None     # tanpa data asli, angka yang tampil hanya contoh
        if city:
            self.city_lbl.set_text(city.upper())
        self.w_icon.set_icon(ic, col)
        self.deg_lbl.set_markup(f"<span font='24' weight='bold'>{temp or def_t}</span>")
        self.cond_lbl.set_text(desc or def_d)
        self.hl_lbl.set_text(hl or def_hl)

    def _refresh_clock(self):
        self.clock_lbl.set_text(datetime.datetime.now().strftime("%H:%M"))
        return True


# ================================================================== 4. Music Player
class _WaveBars(Gtk.DrawingArea):
    """Indikator equalizer mikro vektor (bergerak saat musik diputar)."""

    def __init__(self, media):
        super().__init__()
        self.media = media
        self.t = 0.0
        self.set_size_request(22, 14)
        self.connect("draw", self.on_draw)
        GLib.timeout_add(90, self._step)

    def _step(self):
        if self.media.playing:
            self.t += 0.32
            self.queue_draw()
        return True

    def on_draw(self, _w, cr):
        playing = self.media.playing
        cr.set_source_rgba(0.20, 0.83, 0.60, 0.95 if playing else 0.35)
        for i in range(4):
            bh = (4 + 9 * abs(math.sin(self.t + i * 0.9))) if playing else 3.5
            x = i * 5.2 + 1
            y = 13 - bh
            cr.rectangle(x, y, 2.8, bh)
        cr.fill()
        return False


class MusicOverlay(OverlayCard):
    def __init__(self, app, default_cfg):
        super().__init__(app, "music", default_cfg)
        self.media = app.media

        hdr, _ = _widget_header("music", "Now Playing", color="mint")
        hdr.pack_end(_WaveBars(self.media), False, False, 0)
        self.card.pack_start(hdr, False, False, 0)

        mid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        disc_wrap = Gtk.Box()
        disc_wrap.get_style_context().add_class("ov-disc")
        disc_wrap.set_border_width(8)
        disc_wrap.pack_start(Icon("disc", 24, color="cyan"), True, True, 0)
        mid.pack_start(disc_wrap, False, False, 0)

        meta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        meta.set_valign(Gtk.Align.CENTER)
        self.title_lbl = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.title_lbl.get_style_context().add_class("ov-title")
        self.artist_lbl = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.artist_lbl.get_style_context().add_class("ov-meta")
        meta.pack_start(self.title_lbl, False, False, 0)
        meta.pack_start(self.artist_lbl, False, False, 0)
        mid.pack_start(meta, True, True, 0)
        self.card.pack_start(mid, True, True, 0)

        ctrls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        ctrls.set_halign(Gtk.Align.CENTER)
        b_prev = icon_button("skip_prev", "Sebelumnya", self.media.prev, size=14, flat=False, color="text")
        b_prev.get_style_context().add_class("ov-pill-btn")

        self.play_ic = Icon("play", 15, color="mint")
        b_play = Gtk.Button()
        b_play.add(self.play_ic)
        b_play.set_can_focus(False)
        b_play.set_tooltip_text("Putar / Jeda")
        b_play.get_style_context().add_class("ov-pill-btn")
        b_play.connect("clicked", lambda *_: self.media.play_pause())

        b_next = icon_button("skip_next", "Berikutnya", self.media.next, size=14, flat=False, color="text")
        b_next.get_style_context().add_class("ov-pill-btn")

        ctrls.pack_start(b_prev, False, False, 0)
        ctrls.pack_start(b_play, False, False, 0)
        ctrls.pack_start(b_next, False, False, 0)
        self.card.pack_start(ctrls, False, False, 0)

        # Subscribe tanpa menimpa listener pet
        prev_cb = self.media.on_change

        def _both():
            if prev_cb:
                prev_cb()
            self.refresh()

        self.media.on_change = _both
        self.refresh()

    def refresh(self):
        title = self.media.now_playing()
        if title:
            self.title_lbl.set_text(title)
            self.artist_lbl.set_text(self.media.artist or "MPRIS Active")
            self.play_ic.set_icon("pause" if self.media.playing else "play", "mint")
        else:
            self.title_lbl.set_text("Tidak ada musik")
            self.artist_lbl.set_text("Putar musik dari pemutar lokal")
            self.play_ic.set_icon("play", "muted")


# ================================================================== 5. Timer
class TimerOverlay(OverlayCard):
    """Countdown timer overlay independen dengan preset cepat 1m/5m/10m/15m."""

    def __init__(self, app, default_cfg):
        super().__init__(app, "timer", default_cfg)
        self.total_sec = 5 * 60
        self.remaining = self.total_sec
        self.running = False

        hdr, self.stat_lbl = _widget_header("timer", "Timer", color="cyan", right_text="SIAP")
        self.card.pack_start(hdr, False, False, 0)

        self.time_lbl = Gtk.Label()
        self.time_lbl.get_style_context().add_class("ov-clock")
        self.card.pack_start(self.time_lbl, True, True, 0)

        self.prog = Gtk.DrawingArea()
        self.prog.set_size_request(180, 5)
        self.prog.connect("draw", self._draw_bar)
        self.card.pack_start(self.prog, False, False, 2)

        # Bar preset durasi cepat
        presets = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        presets.set_halign(Gtk.Align.CENTER)
        for lbl, secs in (("1m", 60), ("5m", 300), ("10m", 600), ("15m", 900)):
            b = Gtk.Button.new_with_label(lbl)
            b.set_can_focus(False)
            b.get_style_context().add_class("ov-mini-btn")
            b.connect("clicked", lambda _b, s=secs: self._set_duration(s))
            presets.pack_start(b, False, False, 0)
        self.card.pack_start(presets, False, False, 0)

        # Kontrol Play/Pause, +1m, Reset
        btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btns.set_halign(Gtk.Align.CENTER)
        self.play_ic = Icon("play", 14, color="cyan")
        btn_play = Gtk.Button()
        btn_play.add(self.play_ic)
        btn_play.set_can_focus(False)
        btn_play.set_tooltip_text("Mulai / Jeda")
        btn_play.get_style_context().add_class("ov-pill-btn")
        btn_play.connect("clicked", self._toggle)

        btn_plus = Gtk.Button.new_with_label("+1m")
        btn_plus.set_can_focus(False)
        btn_plus.get_style_context().add_class("ov-mini-btn")
        btn_plus.connect("clicked", lambda *_: self._add_minute())

        btn_rst = icon_button("reset", "Ulangi timer", self._reset, size=14, flat=False, color="muted")
        btn_rst.get_style_context().add_class("ov-pill-btn")

        btns.pack_start(btn_play, False, False, 0)
        btns.pack_start(btn_plus, False, False, 0)
        btns.pack_start(btn_rst, False, False, 0)
        self.card.pack_start(btns, False, False, 0)

        self._update_display()
        GLib.timeout_add_seconds(1, self._tick)

    def _draw_bar(self, _w, cr):
        alloc = self.prog.get_allocation()
        w, h = alloc.width, alloc.height
        cr.set_source_rgba(1, 1, 1, 0.14)
        cr.rectangle(0, 0, w, h)
        cr.fill()
        ratio = (self.remaining / self.total_sec) if self.total_sec > 0 else 0.0
        if ratio > 0:
            cr.set_source_rgba(0.13, 0.83, 0.93, 0.95)
            cr.rectangle(0, 0, w * ratio, h)
            cr.fill()
        return False

    def _set_duration(self, secs):
        self.running = False
        self.total_sec = max(10, secs)
        self.remaining = self.total_sec
        self.play_ic.set_icon("play", "cyan")
        self.stat_lbl.set_text("SIAP")
        self._update_display()

    def _add_minute(self):
        self.remaining += 60
        self.total_sec = max(self.total_sec, self.remaining)
        self._update_display()

    def _toggle(self, _b):
        if self.remaining <= 0:
            self.remaining = self.total_sec
        self.running = not self.running
        self.play_ic.set_icon("pause" if self.running else "play", "amber" if self.running else "cyan")
        self.stat_lbl.set_text("JALAN" if self.running else "JEDA")

    def _reset(self):
        self.running = False
        self.remaining = self.total_sec
        self.play_ic.set_icon("play", "cyan")
        self.stat_lbl.set_text("SIAP")
        self._update_display()

    def _tick(self):
        if self.running and self.remaining > 0:
            self.remaining -= 1
            self._update_display()
            if self.remaining == 0:
                self.running = False
                self.play_ic.set_icon("play", "cyan")
                self.stat_lbl.set_text("SELESAI")
                pet = getattr(self.app, "pet", None)
                if pet:
                    pet.peek_above(8.0, force=True)
                    pet.set_mood("excited", 3.5)
                    pet.wave_until = time.monotonic() + 2.5
                    pet.say("Timer selesai!", 4.5)
        return True

    def _update_display(self):
        h, rem = divmod(self.remaining, 3600)
        m, s = divmod(rem, 60)
        txt = f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
        self.time_lbl.set_markup(f"<span font='22' weight='bold' font_family='Monospace'>{txt}</span>")
        self.prog.queue_draw()


# ================================================================== 6. Stopwatch
class StopwatchOverlay(OverlayCard):
    """Stopwatch presisi 0.1 detik dengan pencatat putaran (Lap)."""

    def __init__(self, app, default_cfg):
        super().__init__(app, "stopwatch", default_cfg)
        self.running = False
        self.elapsed = 0.0
        self.start_ts = 0.0
        self.laps = []

        hdr, self.lap_badge = _widget_header("stopwatch", "Stopwatch", color="violet", right_text="0 LAP")
        self.card.pack_start(hdr, False, False, 0)

        self.time_lbl = Gtk.Label()
        self.time_lbl.get_style_context().add_class("ov-clock")
        self.card.pack_start(self.time_lbl, True, True, 0)

        self.last_lap_lbl = Gtk.Label(label="Tekan Play untuk mulai")
        self.last_lap_lbl.get_style_context().add_class("ov-meta")
        self.card.pack_start(self.last_lap_lbl, False, False, 0)

        btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btns.set_halign(Gtk.Align.CENTER)
        self.play_ic = Icon("play", 14, color="violet")
        btn_play = Gtk.Button()
        btn_play.add(self.play_ic)
        btn_play.set_can_focus(False)
        btn_play.set_tooltip_text("Mulai / Jeda")
        btn_play.get_style_context().add_class("ov-pill-btn")
        btn_play.connect("clicked", self._toggle)

        btn_lap = Gtk.Button.new_with_label("Lap")
        btn_lap.set_can_focus(False)
        btn_lap.get_style_context().add_class("ov-mini-btn")
        btn_lap.connect("clicked", lambda *_: self._record_lap())

        btn_rst = icon_button("reset", "Ulangi stopwatch", self._reset, size=14, flat=False, color="muted")
        btn_rst.get_style_context().add_class("ov-pill-btn")

        btns.pack_start(btn_play, False, False, 0)
        btns.pack_start(btn_lap, False, False, 0)
        btns.pack_start(btn_rst, False, False, 0)
        self.card.pack_start(btns, False, False, 0)

        self._update_display()
        GLib.timeout_add(100, self._tick)

    def _current(self):
        return self.elapsed + (time.monotonic() - self.start_ts if self.running else 0.0)

    @staticmethod
    def _fmt(sec):
        m = int(sec) // 60
        s = int(sec) % 60
        d = int((sec - int(sec)) * 10)
        return f"{m:02d}:{s:02d}.{d}"

    def _toggle(self, _b):
        if self.running:
            self.elapsed += time.monotonic() - self.start_ts
            self.running = False
            self.play_ic.set_icon("play", "violet")
        else:
            self.start_ts = time.monotonic()
            self.running = True
            self.play_ic.set_icon("pause", "amber")
        self._update_display()

    def _record_lap(self):
        cur = self._current()
        if cur <= 0.0:
            return
        self.laps.append(cur)
        self.lap_badge.set_text(f"{len(self.laps)} LAP")
        self.last_lap_lbl.set_text(f"Lap #{len(self.laps)}  {self._fmt(cur)}")

    def _reset(self):
        self.running = False
        self.elapsed = 0.0
        self.laps.clear()
        self.play_ic.set_icon("play", "violet")
        self.lap_badge.set_text("0 LAP")
        self.last_lap_lbl.set_text("Tekan Play untuk mulai")
        self._update_display()

    def _tick(self):
        if self.running:
            self._update_display()
        return True

    def _update_display(self):
        self.time_lbl.set_markup(
            f"<span font='22' weight='bold' font_family='Monospace'>{self._fmt(self._current())}</span>"
        )


# ================================================================== 7. Kalkulator
_CALC_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_expr(expr):
    """Evaluasi ekspresi aritmetika dasar secara aman memakai AST (tanpa eval)."""
    cleaned = expr.replace("×", "*").replace("÷", "/").replace("−", "-").strip()
    if not cleaned:
        return "0"
    tree = ast.parse(cleaned, mode="eval")

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _CALC_OPS:
            return _CALC_OPS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _CALC_OPS:
            return _CALC_OPS[type(node.op)](_eval(node.operand))
        raise ValueError("Ekspresi tidak valid")

    val = _eval(tree)
    if math.isnan(val) or math.isinf(val):
        return "Error"
    if abs(val - round(val)) < 1e-10:
        return str(int(round(val)))
    return f"{val:.8f}".rstrip("0").rstrip(".")


class CalculatorOverlay(OverlayCard):
    """Kalkulator dark-glass overlay dengan dukungan klik & keyboard."""

    def __init__(self, app, default_cfg):
        super().__init__(app, "calculator", default_cfg)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_accept_focus(True)
        self.expr = ""
        self.just_eval = False

        hdr, _ = _widget_header("app_calc", "Kalkulator", color="mint")
        self.card.pack_start(hdr, False, False, 0)

        self.expr_lbl = Gtk.Label(label="", xalign=1, ellipsize=Pango.EllipsizeMode.START)
        self.expr_lbl.get_style_context().add_class("ov-meta")
        self.card.pack_start(self.expr_lbl, False, False, 0)

        self.disp_lbl = Gtk.Label(xalign=1, ellipsize=Pango.EllipsizeMode.START)
        self.disp_lbl.get_style_context().add_class("ov-clock")
        self.card.pack_start(self.disp_lbl, False, False, 2)

        keys = [
            ("C", "op"), ("⌫", "op"), ("%", "op"), ("÷", "op"),
            ("7", "num"), ("8", "num"), ("9", "num"), ("×", "op"),
            ("4", "num"), ("5", "num"), ("6", "num"), ("−", "op"),
            ("1", "num"), ("2", "num"), ("3", "num"), ("+", "op"),
            ("±", "num"), ("0", "num"), (".", "num"), ("=", "eq"),
        ]
        grid = Gtk.Grid(column_spacing=5, row_spacing=5, column_homogeneous=True, row_homogeneous=True)
        for i, (tok, kind) in enumerate(keys):
            btn = Gtk.Button.new_with_label(tok)
            btn.set_can_focus(False)
            btn.set_size_request(46, 36)
            ctx = btn.get_style_context()
            ctx.add_class("calc-eq" if kind == "eq" else ("calc-op" if kind == "op" else "calc-btn"))
            btn.connect("clicked", lambda _b, t=tok: self._press(t))
            grid.attach(btn, i % 4, i // 4, 1, 1)
        self.card.pack_start(grid, True, True, 2)

        self.connect("key-press-event", self._on_key)
        self._refresh()

    def _on_key(self, _w, e):
        k = Gdk.keyval_name(e.keyval) or ""
        km = {
            "Return": "=", "KP_Enter": "=", "BackSpace": "⌫", "Escape": "C",
            "plus": "+", "KP_Add": "+", "minus": "−", "KP_Subtract": "−",
            "asterisk": "×", "KP_Multiply": "×", "slash": "÷", "KP_Divide": "÷",
            "percent": "%", "period": ".", "KP_Decimal": ".",
        }
        if k in km:
            self._press(km[k])
            return True
        if len(k) == 1 and k.isdigit():
            self._press(k)
            return True
        if k.startswith("KP_") and len(k) == 4 and k[3].isdigit():
            self._press(k[3])
            return True
        return False

    def _press(self, tok):
        if tok == "C":
            self.expr = ""
            self.expr_lbl.set_text("")
            self.just_eval = False
        elif tok == "⌫":
            self.expr = self.expr[:-1]
            self.just_eval = False
        elif tok == "±":
            if self.expr.startswith("-"):
                self.expr = self.expr[1:]
            elif self.expr:
                self.expr = "-" + self.expr
        elif tok == "=":
            try:
                res = _safe_eval_expr(self.expr)
                self.expr_lbl.set_text(f"{self.expr} =")
                self.expr = "" if res == "Error" else res
                self.just_eval = True
                if res == "Error":
                    self.disp_lbl.set_markup("<span font='20' weight='bold' foreground='#fb7185'>Error</span>")
                    return
            except Exception:
                self.disp_lbl.set_markup("<span font='20' weight='bold' foreground='#fb7185'>Error</span>")
                self.expr = ""
                self.just_eval = True
                return
        else:
            ops = ("+", "−", "×", "÷", "%")
            if self.just_eval and tok not in ops:
                self.expr = ""
            self.just_eval = False
            if tok in ops and (not self.expr or self.expr[-1] in ops):
                if self.expr and self.expr[-1] in ops:
                    self.expr = self.expr[:-1] + tok
            else:
                self.expr += tok
        self._refresh()

    def _refresh(self):
        shown = self.expr or "0"
        self.disp_lbl.set_markup(f"<span font='20' weight='bold' font_family='Monospace'>{GLib.markup_escape_text(shown)}</span>")
