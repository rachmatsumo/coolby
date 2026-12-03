"""Quick App Launcher untuk Coolby (dipanggil via Ctrl+Shift+Q atau menu).

Menyediakan akses cepat ke 6 aplikasi utama dengan ikon vektor kustom (tanpa emoji)
serta pintasan angka 1-6 dan Esc untuk menutup.
"""
import os
import shutil
import subprocess

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

from .icons import Icon

QUICK_APPS = [
    ("antigravity", "Antigravity", "app_antigravity", "mint", [["antigravity"], ["agy"]]),
    ("vscode", "VSCode", "app_vscode", "sky", [["code"]]),
    ("chrome", "Chrome", "app_chrome", "amber", [["google-chrome"], ["google-chrome-stable"], ["chromium"]]),
    ("folder", "Folder", "folder", "cyan", [["nautilus"], ["xdg-open", os.path.expanduser("~")]]),
    ("calculator", "Calculator", "app_calc", "violet", [["gnome-calculator"], ["qalculate-gtk"]]),
    ("wps", "WPS", "app_wps", "rose", [["flatpak", "run", "com.wps.Office"], ["wps"]]),
]


def launch_app(key, pet=None):
    """Jalankan aplikasi berdasarkan key tanpa memblokir UI."""
    entry = next((a for a in QUICK_APPS if a[0] == key), None)
    if not entry:
        return False
    _k, label, _ic, _col, cmds = entry
    for cmd in cmds:
        if shutil.which(cmd[0]):
            try:
                subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                if pet:
                    pet.say(f"Membuka {label}.", 2.5)
                    pet.set_mood("happy", 2.0)
                return True
            except OSError:
                continue
    if pet:
        pet.say(f"{label} tidak ditemukan di sistem.", 3.0)
    return False


class QuickLauncher(Gtk.Window):
    """Popup peluncur aplikasi cepat bergaya dark glass di dekat Coolby."""

    def __init__(self, app):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.app = app
        self.set_title("coolby-launcher")
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_accept_focus(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_app_paintable(True)
        self.set_resizable(False)
        self.stick()

        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        self.connect("draw", self._clear_bg)
        self.get_style_context().add_class("deskwin")

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.get_style_context().add_class("launcher-card")
        for s in ("start", "end", "top", "bottom"):
            getattr(card, f"set_margin_{s}")(16)

        # Header mikro
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        hdr.pack_start(Icon("apps", 14, color="mint"), False, False, 0)
        title = Gtk.Label(label="COOLBY LAUNCHER", xalign=0)
        title.get_style_context().add_class("ov-kicker")
        hdr.pack_start(title, True, True, 0)
        hint = Gtk.Label(label="C / W / 1-6 / ESC", xalign=1)
        hint.get_style_context().add_class("ov-meta")
        hdr.pack_end(hint, False, False, 0)
        card.pack_start(hdr, False, False, 0)

        # Tombol cepat Chat Claude
        btn_chat = Gtk.Button()
        btn_chat.get_style_context().add_class("ov-pill-btn")
        btn_chat.set_can_focus(False)
        cbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        cbox.set_border_width(4)
        cbox.pack_start(Icon("chat", 16, color="mint"), False, False, 0)
        clbl = Gtk.Label(label="Coolby Chat (Lampirkan file / gambar)", xalign=0)
        clbl.get_style_context().add_class("ov-sub")
        cbox.pack_start(clbl, True, True, 0)
        ckey = Gtk.Label(label="C", xalign=1)
        ckey.get_style_context().add_class("ov-meta")
        cbox.pack_end(ckey, False, False, 0)
        btn_chat.add(cbox)
        btn_chat.connect("clicked", self._on_chat)
        card.pack_start(btn_chat, False, False, 0)

        btn_front = Gtk.Button(label="Widget ke depan / kembali  (W)")
        btn_front.get_style_context().add_class("ov-pill-btn")
        btn_front.set_can_focus(False)
        btn_front.connect("clicked", lambda _b: (self.hide(), self.app.toggle_front()))
        card.pack_start(btn_front, False, False, 0)

        # Grid 3x2 aplikasi
        grid = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True)
        for idx, (key, label, ic_name, col, _cmds) in enumerate(QUICK_APPS):
            btn = Gtk.Button()
            btn.get_style_context().add_class("launcher-btn")
            btn.set_can_focus(False)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            box.set_border_width(8)
            box.pack_start(Icon(ic_name, 22, color=col), False, False, 0)
            lbl = Gtk.Label(label=label)
            lbl.get_style_context().add_class("ov-sub")
            box.pack_start(lbl, False, False, 0)
            btn.add(box)
            btn.connect("clicked", self._on_pick, key)
            grid.attach(btn, idx % 3, idx // 3, 1, 1)

        card.pack_start(grid, True, True, 0)
        self.add(card)

        self.connect("key-press-event", self._on_key)
        self.connect("focus-out-event", lambda *_: (self.hide(), False)[1])
        self.connect("delete-event", lambda *_: (self.hide(), True)[1])

    @staticmethod
    def _clear_bg(_w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        return False

    def _on_chat(self, _btn=None):
        self.hide()
        self.app.open_claude_chat()

    def _on_pick(self, _btn, key):
        self.hide()
        launch_app(key, pet=getattr(self.app, "pet", None))

    def _on_key(self, _w, e):
        if e.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        ch = (Gdk.keyval_name(e.keyval) or "").lower()
        if ch == "w":
            self.hide()
            self.app.toggle_front()
            return True
        if ch == "c":
            self._on_chat()
            return True
        if ch in ("1", "2", "3", "4", "5", "6"):
            idx = int(ch) - 1
            self.hide()
            launch_app(QUICK_APPS[idx][0], pet=getattr(self.app, "pet", None))
            return True
        return False

    def toggle_near_pet(self):
        if self.get_visible():
            self.hide()
            return
        pet = getattr(self.app, "pet", None)
        display = Gdk.Display.get_default()
        wa = (display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
        w, h = 340, 260
        if pet:
            px, py = pet.get_position()
            pw, _ph = pet.get_size()
            x = px + pw // 2 - w // 2
            y = py - h + 30
            if y < wa.y + 10:
                y = py + 180
        else:
            x = wa.x + (wa.width - w) // 2
            y = wa.y + (wa.height - h) // 2
        x = max(wa.x + 8, min(x, wa.x + wa.width - w - 8))
        y = max(wa.y + 8, min(y, wa.y + wa.height - h - 8))
        self.move(int(x), int(y))
        self.show_all()
        self.present()



class ToolsPopup(Gtk.Window):
    """Popup pilihan Tools ringkas di dekat Coolby: Timer, Stopwatch, Kalkulator."""

    TOOLS = (
        ("timer", "Timer", "timer", "cyan", "T"),
        ("stopwatch", "Stopwatch", "stopwatch", "violet", "S"),
        ("calculator", "Kalkulator", "app_calc", "mint", "K"),
    )

    def __init__(self, app):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.app = app
        self.set_title("coolby-tools")
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_accept_focus(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_app_paintable(True)
        self.set_resizable(False)
        self.stick()

        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        self.connect("draw", self._clear_bg)
        self.get_style_context().add_class("deskwin")

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.get_style_context().add_class("launcher-card")
        for s in ("start", "end", "top", "bottom"):
            getattr(card, f"set_margin_{s}")(16)

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        hdr.pack_start(Icon("stopwatch", 14, color="violet"), False, False, 0)
        title = Gtk.Label(label="COOLBY TOOLS", xalign=0)
        title.get_style_context().add_class("ov-kicker")
        hdr.pack_start(title, True, True, 0)
        hint = Gtk.Label(label="T / S / K / ESC", xalign=1)
        hint.get_style_context().add_class("ov-meta")
        hdr.pack_end(hint, False, False, 0)
        card.pack_start(hdr, False, False, 0)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.set_homogeneous(True)
        for key, label, ic, col, _hk in self.TOOLS:
            btn = Gtk.Button()
            btn.get_style_context().add_class("launcher-btn")
            btn.set_can_focus(False)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            box.set_border_width(8)
            box.pack_start(Icon(ic, 22, color=col), False, False, 0)
            lbl = Gtk.Label(label=label)
            lbl.get_style_context().add_class("ov-sub")
            box.pack_start(lbl, False, False, 0)
            btn.add(box)
            btn.connect("clicked", self._on_pick, key)
            row.pack_start(btn, True, True, 0)

        card.pack_start(row, True, True, 0)
        self.add(card)

        self.connect("key-press-event", self._on_key)
        self.connect("focus-out-event", lambda *_: (self.hide(), False)[1])
        self.connect("delete-event", lambda *_: (self.hide(), True)[1])

    @staticmethod
    def _clear_bg(_w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        return False

    def _on_pick(self, _btn, key):
        self.hide()
        self.app.open_tool(key)

    def _on_key(self, _w, e):
        if e.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        ch = (Gdk.keyval_name(e.keyval) or "").lower()
        for key, _lbl, _ic, _col, hk in self.TOOLS:
            if ch == hk.lower():
                self.hide()
                self.app.open_tool(key)
                return True
        return False

    def toggle_near_pet(self):
        if self.get_visible():
            self.hide()
            return
        pet = getattr(self.app, "pet", None)
        display = Gdk.Display.get_default()
        wa = (display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
        w, h = 330, 150
        if pet:
            px, py = pet.get_position()
            pw, _ph = pet.get_size()
            x = px + pw // 2 - w // 2
            y = py - h + 28
            if y < wa.y + 10:
                y = py + 180
        else:
            x = wa.x + (wa.width - w) // 2
            y = wa.y + (wa.height - h) // 2
        x = max(wa.x + 8, min(x, wa.x + wa.width - w - 8))
        y = max(wa.y + 8, min(y, wa.y + wa.height - h - 8))
        self.move(int(x), int(y))
        self.show_all()
        self.present()
