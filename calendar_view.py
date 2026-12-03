"""Kalender dengan to-do per tanggal. Hari yang punya tugas diberi tanda."""
import calendar
import datetime

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

from . import storage
from .icons import Icon
from .widgets import focus_on_click


class MonthGrid(Gtk.Box):
    """Kalender bulanan dengan titik penanda tugas tepat di bawah angka.

    get_date / select_month / select_day mengikuti Gtk.Calendar (bulan mulai dari 0).
    """

    DAY_NAMES = ["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"]

    def __init__(self, todos, on_select, on_activate):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.todos, self.on_select, self.on_activate = todos, on_select, on_activate
        self.date = datetime.date.today()

        head = Gtk.Box(spacing=0)
        self.title = Gtk.Label()
        self.title.get_style_context().add_class("ov-title")
        for text, tip, months in (("\u00ab", "Tahun sebelumnya", -12), ("\u2039", "Bulan sebelumnya", -1)):
            head.pack_start(self._nav(text, tip, months), False, False, 0)
        head.pack_start(self.title, True, True, 0)
        for text, tip, months in (("\u00bb", "Tahun berikutnya", 12), ("\u203a", "Bulan berikutnya", 1)):
            head.pack_end(self._nav(text, tip, months), False, False, 0)
        self.pack_start(head, False, False, 0)

        table = Gtk.Grid(column_homogeneous=True)
        for col, name in enumerate(self.DAY_NAMES):
            lbl = Gtk.Label(label=name)
            lbl.get_style_context().add_class("ov-meta")
            table.attach(lbl, col, 0, 1, 1)
        self.cells = []
        for i in range(42):
            btn = Gtk.Button()
            btn.set_can_focus(False)
            btn.get_style_context().add_class("cal-day")
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.set_valign(Gtk.Align.CENTER)
            num, dot = Gtk.Label(), Gtk.Label()
            box.add(num)
            box.add(dot)
            btn.add(box)
            btn.connect("clicked", self._on_click, i)
            btn.connect("button-press-event", self._on_press)
            table.attach(btn, i % 7, 1 + i // 7, 1, 1)
            self.cells.append((btn, num, dot))
        self.pack_start(table, False, False, 0)
        self.days = []
        self.render()

    def _nav(self, text, tip, months):
        btn = Gtk.Button(label=text)
        btn.set_can_focus(False)
        btn.set_tooltip_text(tip)
        btn.get_style_context().add_class("cal-day")
        btn.connect("clicked", lambda *_: self._shift(months))
        return btn

    def _shift(self, months):
        y, m = divmod(self.date.year * 12 + self.date.month - 1 + months, 12)
        self.select_month(m, y)

    def get_date(self):
        return self.date.year, self.date.month - 1, self.date.day

    def select_month(self, month, year):
        last = calendar.monthrange(year, month + 1)[1]
        self._set(datetime.date(year, month + 1, min(self.date.day, last)))

    def select_day(self, day):
        self._set(self.date.replace(day=day))

    def _set(self, date):
        self.date = date
        self.render()
        self.on_select()

    def _on_click(self, _btn, i):
        self._set(self.days[i])

    def _on_press(self, _btn, e):
        if e.button == 1 and e.type == Gdk.EventType._2BUTTON_PRESS:
            self.on_activate()
        return False

    def render(self):
        self.title.set_text(f"{storage.BULAN[self.date.month - 1]} {self.date.year}")
        first = self.date.replace(day=1)
        start = first - datetime.timedelta(days=(first.weekday() + 1) % 7)   # mulai hari Minggu
        self.days = [start + datetime.timedelta(days=i) for i in range(42)]
        today = datetime.date.today()
        for d, (btn, num, dot) in zip(self.days, self.cells):
            ctx = btn.get_style_context()
            for name, on in (("selected", d == self.date), ("today", d == today),
                             ("other", d.month != self.date.month)):
                (ctx.add_class if on else ctx.remove_class)(name)
            num.set_text(str(d.day))
            items = self.todos.items(d)
            color = "#022c22" if d == self.date else ("#fbbf24" if self.todos.pending(d) else "#94a3b8")
            dot.set_markup(f"<span size='6000' foreground='{color}'>\u25cf</span>")
            dot.set_opacity(1.0 if items else 0.0)
            btn.set_tooltip_text("\n".join(t["text"] for t in items[:5]) or None)


class CalendarView(Gtk.Box):
    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        self.app = app
        self.todos = app.todos
        self.set_border_width(14)
        self.expanded = False

        # --- kiri: kalender ringkas
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.cal = MonthGrid(self.todos, lambda: self.refresh_list(), lambda: self._on_day_double_click())
        self.cal.set_size_request(260, -1)
        left.pack_start(self.cal, False, False, 0)

        # Bar aksi bawah: Hari ini + tombol Expand/Collapse Tugas
        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        today_btn = Gtk.Button.new_with_label("Hari ini")
        today_btn.get_style_context().add_class("ov-pill-btn")
        today_btn.set_can_focus(False)
        today_btn.connect("clicked", lambda _b: self.go_today())
        btn_row.pack_start(today_btn, False, False, 0)

        self.toggle_btn = Gtk.Button()
        self.toggle_btn.get_style_context().add_class("ov-pill-btn")
        self.toggle_btn.set_can_focus(False)
        tbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.toggle_lbl = Gtk.Label(label="Tugas")
        self.toggle_ic = Icon("chevron_right", 14, color="mint")
        tbox.pack_start(self.toggle_lbl, True, True, 0)
        tbox.pack_end(self.toggle_ic, False, False, 0)
        self.toggle_btn.add(tbox)
        self.toggle_btn.connect("clicked", lambda _b: self.set_expanded(not self.expanded))
        btn_row.pack_start(self.toggle_btn, True, True, 0)
        left.pack_start(btn_row, False, False, 0)

        # --- kanan: panel to-do (bisa di-collapse/expand)
        self.right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.right.set_size_request(270, -1)
        self.right.set_no_show_all(True)
        self.header = Gtk.Label(xalign=0)
        self.sub = Gtk.Label(xalign=0)
        self.sub.get_style_context().add_class("dim-label")
        self.right.pack_start(self.header, False, False, 0)
        self.right.pack_start(self.sub, False, False, 0)

        self.listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.empty = Gtk.Label(label="Belum ada tugas di tanggal ini.")
        self.empty.get_style_context().add_class("dim-label")
        self.empty.set_margin_top(24)
        stack = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        stack.pack_start(self.listbox, False, False, 0)
        stack.pack_start(self.empty, False, False, 0)
        sw = Gtk.ScrolledWindow()
        sw.set_shadow_type(Gtk.ShadowType.IN)
        sw.add(stack)
        self.right.pack_start(sw, True, True, 0)

        add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry = Gtk.Entry(placeholder_text="Tambah tugas lalu tekan Enter…")
        self.entry.connect("activate", lambda _e: self.add_todo())
        focus_on_click(self.entry)
        btn = Gtk.Button.new_with_label("Tambah")
        btn.get_style_context().add_class("ov-pill-btn")
        btn.connect("clicked", lambda _b: self.add_todo())
        add_row.pack_start(self.entry, True, True, 0)
        add_row.pack_start(btn, False, False, 0)
        self.right.pack_start(add_row, False, False, 0)

        self.pack_start(left, False, False, 0)
        self.pack_start(self.right, True, True, 0)

        self.todos.listeners.append(self.on_store_changed)
        self.refresh_marks()
        self.refresh_list()

    def _on_day_double_click(self, *_):
        if not self.expanded:
            self.set_expanded(True)
        self.entry.grab_focus()

    def set_expanded(self, expanded):
        self.expanded = expanded
        if expanded:
            self.right.set_no_show_all(False)
            self.right.show_all()
            self.toggle_ic.set_icon("chevron_left", "mint")
        else:
            self.right.hide()
            self.right.set_no_show_all(True)
            self.toggle_ic.set_icon("chevron_right", "mint")
        top = self.get_toplevel()
        if isinstance(top, Gtk.Window):
            w = 620 if expanded else 320
            h = 370 if expanded else 330
            top.set_size_request(w, h)
            top.resize(w, h)

    # ---------- util
    def selected(self):
        y, m, d = self.cal.get_date()
        return datetime.date(y, m + 1, d)

    def go_today(self):
        t = datetime.date.today()
        self.cal.select_month(t.month - 1, t.year)
        self.cal.select_day(t.day)

    def on_store_changed(self):
        self.refresh_marks()
        self.refresh_list()

    def _day_detail(self, cal, year, month, day, *_):
        """Kuning: ada tugas belum selesai. Abu-abu: semua selesai."""
        try:
            d = datetime.date(year, month + 1, day)
        except ValueError:
            return None
        if not self.todos.items(d):
            return None
        y, m, sel = cal.get_date()
        if (year, month, day) == (y, m, sel):
            color = "#022c22"                 # kontras di atas sorotan hijau
        else:
            color = "#fbbf24" if self.todos.pending(d) else "#94a3b8"
        return f"<span foreground='{color}' size='large'>\u25cf</span>"

    def refresh_marks(self):
        self.cal.render()

    def refresh_list(self):
        d = self.selected()
        for child in self.listbox.get_children():
            self.listbox.remove(child)
        items = self.todos.items(d)
        today = " <span alpha='60%'>(hari ini)</span>" if d == datetime.date.today() else ""
        self.header.set_markup(f"<big><b>{GLib.markup_escape_text(storage.format_date(d))}</b></big>{today}")
        done = sum(1 for t in items if t["done"])
        self.sub.set_text(f"{done} dari {len(items)} selesai" if items else "")
        pending = len(items) - done
        self.toggle_lbl.set_text(f"Tugas ({pending})" if pending else "Tugas")
        self.empty.set_visible(not items)

        for idx, t in enumerate(items):
            row = Gtk.ListBoxRow()
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            box.set_border_width(6)
            check = Gtk.CheckButton()
            check.set_active(t["done"])
            lbl = Gtk.Label(xalign=0, wrap=True)
            lbl.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
            esc = GLib.markup_escape_text(t["text"])
            lbl.set_markup(f"<s><span alpha='55%'>{esc}</span></s>" if t["done"] else esc)
            check.add(lbl)
            check.connect("toggled", lambda _c, i=idx, dd=d: self.todos.toggle(dd, i))
            rm = Gtk.Button()
            rm.add(Icon("close", 16))
            rm.set_relief(Gtk.ReliefStyle.NONE)
            rm.set_tooltip_text("Hapus tugas")
            rm.connect("clicked", lambda _b, i=idx, dd=d: self.todos.remove(dd, i))
            box.pack_start(check, True, True, 0)
            box.pack_end(rm, False, False, 0)
            row.add(box)
            self.listbox.add(row)
        self.listbox.show_all()

    def add_todo(self):
        text = self.entry.get_text().strip()
        if not text:
            return
        self.entry.set_text("")
        self.todos.add(self.selected(), text)
