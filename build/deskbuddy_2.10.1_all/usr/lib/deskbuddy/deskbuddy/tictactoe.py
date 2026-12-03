"""Hover Action Popup (Ngobrol, Main Game, Buka Aplikasi) & Game Tic-Tac-Toe vs Coolby.

Tanpa emoji — seluruh ikon menggunakan sistem vektor kustom icons.py dan desain dark-glass.
"""
import random
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from .icons import Icon, icon_button

WIN_LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
)


class HoverMenu(Gtk.Window):
    """Popup kapsul mengambang saat kursor menyorot Coolby: Ngobrol, Main Game, Buka Aplikasi."""

    def __init__(self, app):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.app = app
        self.pointer_inside = False
        self._hide_id = 0

        self.set_title("coolby-hover-menu")
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_accept_focus(False)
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

        self.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.connect("enter-notify-event", self._on_enter)
        self.connect("leave-notify-event", self._on_leave)

        pill = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        pill.get_style_context().add_class("hover-pill")
        for s in ("start", "end", "top", "bottom"):
            getattr(pill, f"set_margin_{s}")(12)

        actions = [
            ("Ngobrol", "chat", "mint", self._act_chat),
            ("Main Game", "gamepad", "cyan", self._act_game),
            ("Buka Aplikasi", "apps", "amber", self._act_apps),
        ]
        for label, ic, col, cb in actions:
            btn = Gtk.Button()
            btn.get_style_context().add_class("ov-pill-btn")
            btn.set_can_focus(False)
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
            inner.pack_start(Icon(ic, 14, color=col), False, False, 0)
            lbl = Gtk.Label(label=label)
            lbl.get_style_context().add_class("ov-sub")
            inner.pack_start(lbl, False, False, 0)
            btn.add(inner)
            btn.connect("clicked", lambda _b, fn=cb: fn())
            pill.pack_start(btn, False, False, 0)

        self.add(pill)

    @staticmethod
    def _clear_bg(_w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        return False

    def _on_enter(self, *_):
        self.pointer_inside = True
        if self._hide_id:
            GLib.source_remove(self._hide_id)
            self._hide_id = 0
        return False

    def _on_leave(self, _w, e):
        if e.detail == Gdk.NotifyType.INFERIOR:
            return False
        self.pointer_inside = False
        self.schedule_hide()
        return False

    def show_near_pet(self, pet):
        if self._hide_id:
            GLib.source_remove(self._hide_id)
            self._hide_id = 0
        if self.get_visible():
            return
        display = Gdk.Display.get_default()
        wa = (display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
        px, py = pet.get_position()
        pw, ph = pet.get_size()
        w, h = 330, 58
        x = px + pw // 2 - w // 2
        y = py + int(ph * 0.78)
        if y + h > wa.y + wa.height - 6:
            y = py - h + 28
        x = max(wa.x + 6, min(x, wa.x + wa.width - w - 6))
        y = max(wa.y + 6, min(y, wa.y + wa.height - h - 6))
        self.move(int(x), int(y))
        self.show_all()
        gw = self.get_window()
        if gw:
            gw.raise_()

    def schedule_hide(self):
        if self._hide_id or not self.get_visible():
            return
        self._hide_id = GLib.timeout_add(260, self._do_hide)

    def _do_hide(self):
        self._hide_id = 0
        pet = getattr(self.app, "pet", None)
        pet_hover = bool(pet and pet.hover_a > 0.35)
        if not self.pointer_inside and not pet_hover:
            self.hide()
        return False

    def _act_chat(self):
        self.hide()
        self.app.open_claude_chat()

    def _act_game(self):
        self.hide()
        self.app.open_tictactoe()

    def _act_apps(self):
        self.hide()
        self.app.launcher.toggle_near_pet()


class TicTacToeWindow(Gtk.Window):
    """Game Tic-Tac-Toe interaktif (Kamu X vs Coolby O) bergaya dark-glass."""

    def __init__(self, app):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.app = app
        self.board = [""] * 9
        self.locked = False
        self.score_you = 0
        self.score_bot = 0

        self.set_title("coolby-tictactoe")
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

        # Header draggable
        drag = Gtk.EventBox()
        drag.set_visible_window(False)
        drag.connect("button-press-event", self._on_drag)
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        hdr.pack_start(Icon("gamepad", 15, color="cyan"), False, False, 0)
        title = Gtk.Label(label="TIC TAC TOE", xalign=0)
        title.get_style_context().add_class("ov-kicker")
        hdr.pack_start(title, True, True, 0)
        btn_rst = icon_button("reset", "Main ulang", self.reset_board, size=14, color="mint")
        btn_cls = icon_button("close", "Tutup game", self.close_game, size=14, color="muted")
        hdr.pack_end(btn_cls, False, False, 0)
        hdr.pack_end(btn_rst, False, False, 0)
        drag.add(hdr)
        card.pack_start(drag, False, False, 0)

        # Scoreboard & Status
        self.score_lbl = Gtk.Label()
        self.score_lbl.get_style_context().add_class("ov-meta")
        card.pack_start(self.score_lbl, False, False, 0)

        self.status_lbl = Gtk.Label(label="Giliran kamu (X)")
        self.status_lbl.get_style_context().add_class("ov-sub")
        card.pack_start(self.status_lbl, False, False, 0)

        # Grid 3x3
        grid = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True, row_homogeneous=True)
        self.cells = []
        for idx in range(9):
            btn = Gtk.Button()
            btn.get_style_context().add_class("ttt-cell")
            btn.set_size_request(76, 76)
            btn.set_can_focus(False)
            lbl = Gtk.Label()
            btn.add(lbl)
            btn.connect("clicked", self._on_cell, idx)
            self.cells.append((btn, lbl))
            grid.attach(btn, idx % 3, idx // 3, 1, 1)
        card.pack_start(grid, True, True, 0)

        self.add(card)
        self.connect("key-press-event", self._on_key)
        self.connect("delete-event", lambda *_: (self.close_game(), True)[1])
        self._update_score()

    @staticmethod
    def _clear_bg(_w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        return False

    def _on_drag(self, _w, e):
        if e.button == 1 and e.type == Gdk.EventType.BUTTON_PRESS:
            self.begin_move_drag(1, int(e.x_root), int(e.y_root), e.time)
            return True
        return False

    def _on_key(self, _w, e):
        if e.keyval == Gdk.KEY_Escape:
            self.close_game()
            return True
        return False

    def open_near_pet(self):
        pet = getattr(self.app, "pet", None)
        display = Gdk.Display.get_default()
        wa = (display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
        w, h = 300, 360
        if pet:
            px, py = pet.get_position()
            pw, _ph = pet.get_size()
            x = px + pw - 10
            if x + w > wa.x + wa.width - 10:
                x = px - w + 10
            y = py - 20
            pet.set_scene("game", manual=True, msg="Ayo main Tic-Tac-Toe! Giliran kamu duluan.")
            pet.peek_above(12.0, force=True)
        else:
            x = wa.x + (wa.width - w) // 2
            y = wa.y + (wa.height - h) // 2
        x = max(wa.x + 8, min(x, wa.x + wa.width - w - 8))
        y = max(wa.y + 8, min(y, wa.y + wa.height - h - 8))
        self.move(int(x), int(y))
        self.show_all()
        self.present()

    def close_game(self):
        self.hide()
        pet = getattr(self.app, "pet", None)
        if pet and pet.scene == "game":
            pet.end_scene("Seru mainnya!")

    def _update_score(self):
        self.score_lbl.set_markup(
            f"<span foreground='#34d399'><b>KAMU (X) {self.score_you}</b></span>"
            f"   :   "
            f"<span foreground='#fbbf24'><b>{self.score_bot} COOLBY (O)</b></span>"
        )

    def reset_board(self):
        self.board = [""] * 9
        self.locked = False
        self.status_lbl.set_text("Giliran kamu (X)")
        for btn, lbl in self.cells:
            lbl.set_text("")
            btn.get_style_context().remove_class("ttt-win")

    def _set_mark(self, idx, mark):
        self.board[idx] = mark
        _btn, lbl = self.cells[idx]
        col = "#34d399" if mark == "X" else "#fbbf24"
        lbl.set_markup(f"<span font='24' weight='bold' foreground='{col}'>{mark}</span>")

    def _check_winner(self):
        for a, b, c in WIN_LINES:
            if self.board[a] and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a], (a, b, c)
        if all(self.board):
            return "DRAW", ()
        return None, ()

    def _on_cell(self, _btn, idx):
        if self.locked or self.board[idx]:
            return
        self._set_mark(idx, "X")
        winner, line = self._check_winner()
        if winner:
            self._end_round(winner, line)
            return
        self.locked = True
        self.status_lbl.set_text("Coolby sedang berpikir...")
        pet = getattr(self.app, "pet", None)
        if pet:
            pet.set_mood("curious", 1.2)
        GLib.timeout_add(380, self._bot_move)

    def _pick_bot_cell(self):
        empty = [i for i, v in enumerate(self.board) if not v]
        if not empty:
            return None
        # 1. Menang langsung jika bisa
        for i in empty:
            self.board[i] = "O"
            w, _ = self._check_winner()
            self.board[i] = ""
            if w == "O":
                return i
        # 2. Blokir kemenangan pemain (85% akurat agar tetap seru & bisa dikalahkan)
        if random.random() < 0.85:
            for i in empty:
                self.board[i] = "X"
                w, _ = self._check_winner()
                self.board[i] = ""
                if w == "X":
                    return i
        # 3. Pilih tengah, lalu sudut, lalu acak
        if 4 in empty and random.random() < 0.75:
            return 4
        corners = [i for i in (0, 2, 6, 8) if i in empty]
        if corners:
            return random.choice(corners)
        return random.choice(empty)

    def _bot_move(self):
        idx = self._pick_bot_cell()
        if idx is not None:
            self._set_mark(idx, "O")
        winner, line = self._check_winner()
        if winner:
            self._end_round(winner, line)
        else:
            self.locked = False
            self.status_lbl.set_text("Giliran kamu (X)")
        return False

    def _end_round(self, winner, line):
        self.locked = True
        for i in line:
            self.cells[i][0].get_style_context().add_class("ttt-win")
        pet = getattr(self.app, "pet", None)
        if winner == "X":
            self.score_you += 1
            self.status_lbl.set_text("Kamu menang! Klik Ulangi untuk main lagi.")
            if pet:
                pet.set_mood("surprised", 1.8)
                pet.say("Wah, kamu menang! Main lagi yuk.", 3.5)
        elif winner == "O":
            self.score_bot += 1
            self.status_lbl.set_text("Coolby menang! Klik Ulangi untuk balas.")
            if pet:
                pet.set_mood("excited", 3.0)
                pet.wave_until = time.monotonic() + 2.2
                pet.say("Hore, Coolby menang!", 3.5)
        else:
            self.status_lbl.set_text("Seri! Klik Ulangi untuk ronde baru.")
            if pet:
                pet.set_mood("happy", 2.0)
                pet.say("Seri! Sengit juga ya.", 3.0)
        self._update_score()
