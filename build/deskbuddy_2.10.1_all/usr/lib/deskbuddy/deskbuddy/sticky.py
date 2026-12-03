"""Sticky note: jendela kecil tanpa bingkai, bisa digeser, diubah ukuran, diberi warna."""
import uuid

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from . import storage
from .desk import DeskWidget
from .drag import Drag
from .icons import Icon, icon_button
from .widgets import confirm, focus_on_click

COLORS = [
    ("yellow", "Kuning"),
    ("pink", "Pink"),
    ("green", "Hijau"),
    ("blue", "Biru"),
    ("orange", "Oranye"),
    ("purple", "Ungu"),
]

CSS = """
.sticky-yellow .sticky-card { background-color: rgba(254, 240, 138, 0.86); }
.sticky-pink .sticky-card { background-color: rgba(251, 207, 232, 0.86); }
.sticky-green .sticky-card { background-color: rgba(187, 247, 208, 0.86); }
.sticky-blue .sticky-card { background-color: rgba(186, 230, 253, 0.86); }
.sticky-orange .sticky-card { background-color: rgba(254, 215, 170, 0.86); }
.sticky-purple .sticky-card { background-color: rgba(233, 213, 255, 0.86); }
window.sticky, window.sticky decoration { background: transparent; border: none; box-shadow: none; }
.sticky-card { border: 1px solid rgba(255, 255, 255, 0.35); border-radius: 14px; }
button.swatch, .sticky button.swatch { min-width: 28px; min-height: 28px; padding: 0; border-radius: 14px;
    background-image: none; border: 1px solid rgba(0,0,0,0.35); box-shadow: none; }
button.swatch-on, .sticky button.swatch-on { border: 3px solid #333; }
button.swatch-yellow, .sticky button.swatch-yellow { background-color: #FFF59D; }
button.swatch-pink, .sticky button.swatch-pink { background-color: #F8BBD0; }
button.swatch-green, .sticky button.swatch-green { background-color: #C8E6C9; }
button.swatch-blue, .sticky button.swatch-blue { background-color: #BBDEFB; }
button.swatch-orange, .sticky button.swatch-orange { background-color: #FFE0B2; }
button.swatch-purple, .sticky button.swatch-purple { background-color: #E1BEE7; }
.sticky-bar { background-color: rgba(0,0,0,0.08); border-radius: 14px 14px 0 0; }
.sticky textview, .sticky textview text, .sticky scrolledwindow {
    background-color: transparent; color: #1e293b; font-size: 11pt; font-weight: 500; }
.sticky button { background: none; border: none; box-shadow: none; padding: 1px 7px;
    min-height: 0; min-width: 0; color: #334155; text-shadow: none; }
.sticky button:hover { background-color: rgba(0,0,0,0.12); border-radius: 6px; }
"""


class StickyWindow(Gtk.Window):
    def __init__(self, mgr, data):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.mgr = mgr
        self.data = data
        self._save_id = 0

        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_accept_focus(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_title("Sticky")
        self.set_default_size(data["w"], data["h"])
        self.set_size_request(230, 130)
        self.set_keep_above(bool(data.get("pin")))
        self.set_app_paintable(True)
        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        self.connect("draw", DeskWidget._clear_bg)
        ctx = self.get_style_context()
        ctx.add_class("sticky")
        self._color_class = None
        self.set_color(data.get("color", "yellow"), save=False)

        # --- bar atas
        bar = Gtk.EventBox()
        bar.get_style_context().add_class("sticky-bar")
        bar.connect("button-press-event", self.on_bar_press)
        self._mover = Drag(self, bar)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        row.set_border_width(2)
        bar.add(row)

        row.pack_start(icon_button("plus", "Sticky baru", lambda: mgr.new(near=self), 16), False, False, 0)
        self.color_btn = icon_button("drop", "Ganti warna", self.show_color_menu, 16)
        row.pack_start(self.color_btn, False, False, 0)
        self.pin_btn = icon_button("pin", "Selalu di atas", self.toggle_pin, 16)
        row.pack_start(self.pin_btn, False, False, 0)
        row.pack_end(icon_button("close", "Hapus sticky", self.delete, 16), False, False, 0)
        self._update_pin_look()

        # --- isi
        self.text = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
        focus_on_click(self.text)
        self.text.set_left_margin(10)
        self.text.set_right_margin(10)
        self.text.set_top_margin(8)
        self.text.set_bottom_margin(18)
        self.text.get_buffer().set_text(data.get("text", ""))
        self.text.get_buffer().connect("changed", self.on_text_changed)
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.add(self.text)

        grip = Gtk.EventBox()
        grip.set_halign(Gtk.Align.END)
        grip.set_valign(Gtk.Align.END)
        gl = Gtk.DrawingArea()
        gl.set_size_request(16, 16)
        gl.connect("draw", self._draw_grip)
        grip.add(gl)
        grip.connect("button-press-event", self.on_grip_press)
        self._sizer = Drag(self, grip, resize=True)
        grip.connect("realize", self._grip_cursor)

        overlay = Gtk.Overlay()
        overlay.add(sw)
        overlay.add_overlay(grip)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.get_style_context().add_class("sticky-card")
        box.pack_start(bar, False, False, 0)
        box.pack_start(overlay, True, True, 0)
        self.add(box)

        self.connect("configure-event", self.on_configure)
        self.move(data["x"], data["y"])

    # ---------- interaksi
    def on_bar_press(self, _w, e):
        if e.button == 1:
            self._mover.start(e)
            return True
        return False

    def on_grip_press(self, _w, e):
        if e.button == 1:
            self._sizer.start(e)
            return True
        return False

    @staticmethod
    def _draw_grip(_w, cr):
        cr.set_source_rgba(0, 0, 0, 0.4)
        cr.set_line_width(1.6)
        for k in (5, 9, 13):
            cr.move_to(15, k)
            cr.line_to(k, 15)
        cr.stroke()
        return False

    def _grip_cursor(self, w):
        w.get_window().set_cursor(Gdk.Cursor.new_from_name(w.get_display(), "se-resize"))

    def show_color_menu(self):
        pop = self._pop = Gtk.Popover.new(self.color_btn)
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.set_border_width(8)
        for key, label in COLORS:
            b = Gtk.Button()
            b.set_size_request(28, 28)
            b.set_tooltip_text(label)
            b.set_can_focus(False)
            ctx = b.get_style_context()
            ctx.add_class("swatch")
            ctx.add_class(f"swatch-{key}")
            if key == self.data.get("color"):
                ctx.add_class("swatch-on")
            b.connect("clicked", lambda _b, k=key, p=pop: (self.set_color(k), p.popdown()))
            box.pack_start(b, False, False, 0)
        pop.add(box)
        box.show_all()
        pop.popup()

    def set_color(self, key, save=True):
        ctx = self.get_style_context()
        if self._color_class:
            ctx.remove_class(self._color_class)
        self._color_class = f"sticky-{key}"
        ctx.add_class(self._color_class)
        self.data["color"] = key
        if save:
            self.mgr.schedule_save()

    def toggle_pin(self):
        self.data["pin"] = not self.data.get("pin")
        self.set_keep_above(self.data["pin"])
        self._update_pin_look()
        self.mgr.schedule_save()

    def _update_pin_look(self):
        self.pin_btn.set_opacity(1.0 if self.data.get("pin") else 0.4)

    def delete(self):
        buf = self.text.get_buffer()
        has_text = buf.get_char_count() > 0
        if has_text and not confirm(self, "Hapus sticky ini?", "Isinya tidak bisa dikembalikan."):
            return
        self.mgr.remove(self)

    def on_text_changed(self, buf):
        self.data["text"] = buf.get_text(*buf.get_bounds(), True)
        self.mgr.schedule_save()

    def on_configure(self, *_):
        x, y = self.get_position()
        w, h = self.get_size()
        self.data.update(x=x, y=y, w=w, h=h)
        self.mgr.schedule_save()
        return False


class StickyManager:
    FILE = "sticky.json"

    def __init__(self):
        first_run = not storage.exists(self.FILE)
        notes = storage.load_json(self.FILE, {}).get("notes", [])
        self.windows = []
        self._save_id = 0
        if first_run:
            notes = [self._make(
                10 ** 6, 80,  # x di-clamp ke tepi kanan layar
                "Selamat datang di DeskBuddy!\n\n"
                "- Geser sticky lewat bar atas\n"
                "- Tarik pojok kanan bawah untuk ubah ukuran\n"
                "- Ikon tetesan: ganti warna\n"
                "- Ikon pin: selalu di atas",
            )]
        display = Gdk.Display.get_default()
        primary = display.get_primary_monitor() or display.get_monitor(0)
        for d in notes:
            self._open(d, primary if first_run else None)

    @staticmethod
    def _make(x, y, text="", color="yellow"):
        return {"id": uuid.uuid4().hex[:8], "x": x, "y": y, "w": 240, "h": 220,
                "text": text, "color": color, "pin": False}

    @staticmethod
    def _clamp(data, mon=None):
        display = Gdk.Display.get_default()
        if mon is None:
            mon = display.get_monitor_at_point(data["x"], data["y"])
        wa = mon.get_workarea()
        data["x"] = max(wa.x, min(data["x"], wa.x + wa.width - data["w"]))
        data["y"] = max(wa.y, min(data["y"], wa.y + wa.height - data["h"]))

    def _open(self, data, mon=None):
        self._clamp(data, mon)
        win = StickyWindow(self, data)
        self.windows.append(win)
        win.show_all()
        return win

    def new(self, near=None):
        display = Gdk.Display.get_default()
        mon = display.get_primary_monitor() or display.get_monitor(0)
        if near:
            x, y = near.get_position()
            x, y = x + 30, y + 30
            gw = near.get_window()
            if gw:
                mon = display.get_monitor_at_window(gw) or mon
        else:
            x, y = 120 + 30 * len(self.windows), 120 + 30 * len(self.windows)
        colors = [c for c, _ in COLORS]
        color = colors[len(self.windows) % len(colors)]
        win = self._open(self._make(x, y, color=color), mon)
        win.present()
        win.text.grab_focus()
        self.schedule_save()

    def remove(self, win):
        if win in self.windows:
            self.windows.remove(win)
        win.destroy()
        self.save()

    def present_all(self):
        if not self.windows:
            self.new()
            return
        for w in self.windows:
            w.present()

    def schedule_save(self):
        if self._save_id:
            GLib.source_remove(self._save_id)
        self._save_id = GLib.timeout_add(500, self._timer)

    def _timer(self):
        self._save_id = 0
        self.save()
        return False

    def save(self):
        if self._save_id:
            GLib.source_remove(self._save_id)
            self._save_id = 0
        storage.save_json(self.FILE, {"notes": [w.data for w in self.windows]})
