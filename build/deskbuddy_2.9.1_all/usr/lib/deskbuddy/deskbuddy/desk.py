"""Widget desktop: panel tanpa bingkai yang menempel di desktop (jurnal, kalender).

- digeser lewat bar atas, diubah ukurannya lewat pojok kanan bawah
- posisi, ukuran, dan status tampil/sembunyi diingat
- default berada DI BAWAH jendela aplikasi lain (seperti widget desktop); ikon pin = selalu di atas
"""
import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from . import storage
from .drag import Drag
from .icons import Icon, icon_button

FILE = "widgets.json"
MARGIN = 16   # ruang transparan di sekeliling panel untuk bayangan


class DeskWidget(Gtk.Window):
    def __init__(self, app, key, title, icon, content, default, min_size=(480, 320)):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.app, self.key = app, key
        self.default_cfg = dict(default)
        self.cfg = dict(default)
        self.cfg.update(storage.load_json(FILE, {}).get(key, {}))
        self._save_id = 0
        self._front_id = 0

        self.set_title(title)
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_accept_focus(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_app_paintable(True)
        self.stick()                      # tampil di semua workspace
        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        self.connect("draw", self._clear_bg)
        self.get_style_context().add_class("deskwin")
        self.set_size_request(*min_size)
        self.set_default_size(self.cfg["w"], self.cfg["h"])
        self._apply_stack()

        # --- panel (overlay bersih tanpa bar kontrol jendela yang mengganggu)
        frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        frame.get_style_context().add_class("deskframe")
        for side in ("start", "end", "top", "bottom"):
            getattr(frame, f"set_margin_{side}")(MARGIN)
        self.frame = frame

        bar = Gtk.EventBox()
        bar.set_visible_window(False)
        bar.connect("button-press-event", self.on_bar_press)
        self._mover = Drag(self, bar)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.set_margin_start(14)
        row.set_margin_end(12)
        row.set_margin_top(10)
        row.set_margin_bottom(2)
        row.pack_start(Icon(icon, 14, color="mint"), False, False, 0)
        lbl = Gtk.Label(label=title.upper(), xalign=0)
        lbl.get_style_context().add_class("ov-kicker")
        row.pack_start(lbl, True, True, 0)
        bar.add(row)

        frame.pack_start(bar, False, False, 0)
        frame.pack_start(content, True, True, 0)

        grip = Gtk.EventBox()
        grip.set_halign(Gtk.Align.END)
        grip.set_valign(Gtk.Align.END)
        grip.set_margin_end(MARGIN + 4)
        grip.set_margin_bottom(MARGIN + 4)
        gl = Gtk.DrawingArea()
        gl.set_size_request(16, 16)
        gl.connect("draw", self._draw_grip)
        grip.add(gl)
        grip.connect("button-press-event", self.on_grip_press)
        self._sizer = Drag(self, grip, resize=True)
        grip.connect("realize", lambda w: w.get_window().set_cursor(
            Gdk.Cursor.new_from_name(w.get_display(), "se-resize")))

        overlay = Gtk.Overlay()
        overlay.add(frame)
        overlay.add_overlay(grip)
        self.add(overlay)

        self.connect("configure-event", self.on_configure)
        self.connect("delete-event", lambda *_: (self.hide_widget(), True)[1])
        self._ready = False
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

    # ---------- posisi
    def _place(self):
        w, h = self.cfg["w"], self.cfg["h"]
        x, y = self.cfg["x"], self.cfg["y"]
        display = Gdk.Display.get_default()
        wa = display.get_monitor_at_point(x + w // 2, y + 40).get_workarea()
        x = max(wa.x - w + 120, min(x, wa.x + wa.width - 120))
        y = max(wa.y - MARGIN, min(y, wa.y + wa.height - 80))
        self.move(x, y)

    def on_configure(self, *_):
        if not self._ready or not self.get_visible():
            return False
        x, y = self.get_position()
        w, h = self.get_size()
        self.cfg.update(x=x, y=y, w=w, h=h)
        self._schedule_save()
        return False

    # ---------- tumpukan jendela
    def _apply_stack(self):
        pin = bool(self.cfg.get("pin"))
        self.set_keep_above(pin)
        self.set_keep_below(not pin)

    def toggle_pin(self):
        self.cfg["pin"] = not self.cfg.get("pin")
        self._apply_stack()
        self._update_pin_look()
        self._schedule_save()

    def _update_pin_look(self):
        btn = getattr(self, "pin_btn", None)
        if btn:
            btn.set_opacity(1.0 if self.cfg.get("pin") else 0.45)

    def set_pure_overlay(self, pure):
        ctx = self.frame.get_style_context()
        if pure:
            ctx.add_class("pure-overlay")
        else:
            ctx.remove_class("pure-overlay")

    def reset_position(self):
        self.cfg["x"] = self.default_cfg["x"]
        self.cfg["y"] = self.default_cfg["y"]
        self._place()
        self._schedule_save()

    def bring_front(self):
        """Munculkan sebentar di atas semua jendela, lalu kembali ke mode semula."""
        self.set_keep_below(False)
        self.set_keep_above(True)
        self.present()
        if self._front_id:
            GLib.source_remove(self._front_id)
        self._front_id = GLib.timeout_add_seconds(6, self._restore_stack)

    def _restore_stack(self):
        self._front_id = 0
        self._apply_stack()
        return False

    # ---------- tampil / sembunyi
    def reveal(self, front=False):
        self._ready = False
        self.cfg["visible"] = True
        self._place()
        self.show_all()
        self._place()
        GLib.timeout_add(350, self._mark_ready)
        self._schedule_save()
        if front:
            self.bring_front()

    def hide_widget(self):
        if self._ready and self.get_visible():
            x, y = self.get_position()
            w, h = self.get_size()
            self.cfg.update(x=x, y=y, w=w, h=h)
        self.cfg["visible"] = False
        self.hide()
        self.save()

    # ---------- interaksi
    def on_bar_press(self, _w, e):
        if e.button == 1 and e.type == Gdk.EventType.BUTTON_PRESS:
            self._mover.start(e)
            return True
        if e.button == 3:
            from .hud_overlay import _build_overlay_menu
            menu = _build_overlay_menu(
                self.app, self.key, bool(self.cfg.get("pin", False)),
                self.toggle_pin, self.hide_widget,
            )
            menu.popup_at_pointer(e)
            return True
        return False

    def on_grip_press(self, _w, e):
        if e.button == 1:
            self._sizer.start(e)
            return True
        return False

    @staticmethod
    def _draw_grip(_w, cr):
        cr.set_source_rgba(1, 1, 1, 0.45)
        cr.set_line_width(1.6)
        for k in (5, 9, 13):
            cr.move_to(15, k)
            cr.line_to(k, 15)
        cr.stroke()
        return False

    # ---------- penyimpanan
    def _schedule_save(self):
        if self._save_id:
            GLib.source_remove(self._save_id)
        self._save_id = GLib.timeout_add(500, self.save)

    def save(self):
        self._save_id = 0
        data = storage.load_json(FILE, {})
        data[self.key] = self.cfg
        storage.save_json(FILE, data)
        return False
