"""Jurnal gaya buku: tab bagian (folder) di atas, dua halaman berdampingan (tiap halaman = satu file .txt)."""
import datetime
import json
import os
import shutil

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk, Pango  # noqa: E402

from . import storage
from .icons import Icon, icon_button
from .widgets import ask_text, confirm, focus_on_click, info

TAB_COLORS = 6
ORDER_FILE = ".urutan.json"


class RuledView(Gtk.TextView):
    """TextView dengan garis buku tulis."""

    def __init__(self):
        super().__init__(wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.set_left_margin(18)
        self.set_right_margin(14)
        self.set_top_margin(6)
        self.set_bottom_margin(10)
        self.connect_after("draw", self._draw_lines)

    def _draw_lines(self, _w, cr):
        return False


class PageView(Gtk.Box):
    """Satu halaman buku."""

    def __init__(self, journal, side):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.journal, self.side = journal, side
        self.path = None
        self.name = None
        self.number = 0
        self.dirty = False
        self.loading = False
        self.save_source = 0
        ctx = self.get_style_context()
        ctx.add_class("page")
        ctx.add_class("page-left" if side == "left" else "page-right")

        self.title = Gtk.Label(xalign=0)
        self.title.get_style_context().add_class("page-title")
        self.title.set_ellipsize(Pango.EllipsizeMode.END)
        self.text = RuledView()
        focus_on_click(self.text)
        self.buf = self.text.get_buffer()
        self.buf.connect("changed", self._on_changed)
        self.text.connect("focus-in-event", lambda *_: journal.set_active(self))
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.add(self.text)
        self.number_label = Gtk.Label()
        self.number_label.get_style_context().add_class("page-no")

        # keadaan kosong
        empty = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        empty.set_valign(Gtk.Align.CENTER)
        empty.set_halign(Gtk.Align.CENTER)
        lbl = Gtk.Label(label="Halaman kosong")
        lbl.get_style_context().add_class("page-no")
        btn = Gtk.Button()
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.pack_start(Icon("plus", 16), False, False, 0)
        row.pack_start(Gtk.Label(label="Halaman baru"), False, False, 0)
        btn.add(row)
        btn.connect("clicked", lambda _b: journal.add_page())
        empty.pack_start(lbl, False, False, 0)
        empty.pack_start(btn, False, False, 0)

        self.stack = Gtk.Stack()
        self.stack.add_named(sw, "page")
        self.stack.add_named(empty, "empty")

        self.pack_start(self.title, False, False, 0)
        self.pack_start(self.stack, True, True, 0)
        self.pack_start(self.number_label, False, False, 0)
        self.set_size_request(300, -1)

    # ---------- muat/simpan
    def show_page(self, sec, name, number):
        self.flush()
        self.loading = True
        self.name, self.number = name, number
        self.path = os.path.join(storage_root(self.journal), sec, name + ".txt")
        try:
            with open(self.path, encoding="utf-8", errors="replace") as f:
                content = f.read()
        except OSError:
            content = ""
        self.buf.set_text(content)
        self.buf.place_cursor(self.buf.get_start_iter())
        self.title.set_text(name)
        self.number_label.set_text(str(number))
        self.stack.set_visible_child_name("page")
        self.dirty = False
        self.loading = False

    def show_empty(self):
        self.flush()
        self.path = self.name = None
        self.number = 0
        self.title.set_text("")
        self.number_label.set_text("")
        self.stack.set_visible_child_name("empty")
        self.dirty = False

    def _on_changed(self, _b):
        if self.loading or not self.path:
            return
        self.dirty = True
        self.journal.status.set_text("Menyimpan...")
        if self.save_source:
            GLib.source_remove(self.save_source)
        self.save_source = GLib.timeout_add(700, self._timer)

    def _timer(self):
        self.save_source = 0
        self.save_now()
        return False

    def save_now(self):
        if not (self.path and self.dirty):
            return
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                f.write(self.buf.get_text(*self.buf.get_bounds(), True))
            self.dirty = False
            self.journal.status.set_text(f"Tersimpan {datetime.datetime.now():%H:%M:%S}  |  {self.path}")
        except OSError as e:
            self.journal.status.set_text(f"Gagal menyimpan: {e}")

    def flush(self):
        if self.save_source:
            GLib.source_remove(self.save_source)
            self.save_source = 0
        self.save_now()


def storage_root(journal):
    return journal.root


class JournalView(Gtk.Box):
    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.app = app
        self.root = storage.journal_root()
        self.section = None
        self.pages = []
        self.spread = 0
        self.loading = False
        self.active = None
        self._tabs = {}

        # --- baris tab bagian
        tabrow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        tabrow.set_border_width(0)
        tabrow.set_margin_start(24)
        tabrow.set_margin_end(14)
        tabrow.set_margin_top(10)
        self.tabbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=3)
        tabscroll = Gtk.ScrolledWindow()
        tabscroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        tabscroll.set_shadow_type(Gtk.ShadowType.NONE)
        tabscroll.get_style_context().add_class("tabscroll")
        tabscroll.add(self.tabbox)
        tabrow.pack_start(tabscroll, True, True, 0)
        tabrow.pack_start(icon_button("plus", "Bagian baru", self.add_section), False, False, 0)
        tabrow.pack_start(icon_button("pencil", "Ubah nama bagian", self.rename_section), False, False, 0)
        tabrow.pack_start(icon_button("trash", "Hapus bagian", self.delete_section), False, False, 0)
        self.pack_start(tabrow, False, False, 0)

        # --- buku
        self.left = PageView(self, "left")
        self.right = PageView(self, "right")
        spine = Gtk.Box()
        spine.get_style_context().add_class("book-spine")
        spine.set_size_request(10, -1)
        pages = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        pages.pack_start(self.left, True, True, 0)
        pages.pack_start(spine, False, False, 0)
        pages.pack_start(self.right, True, True, 0)
        cover = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        cover.get_style_context().add_class("book-cover")
        cover.pack_start(pages, True, True, 0)
        cover.set_margin_start(18)
        cover.set_margin_end(18)
        cover.set_margin_top(0)
        self.pack_start(cover, True, True, 0)

        # --- navigasi
        nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        nav.set_margin_start(18)
        nav.set_margin_end(18)
        nav.set_margin_top(8)
        nav.set_margin_bottom(8)
        self.prev_btn = icon_button("prev", "Halaman sebelumnya", self.prev_spread, 20)
        self.next_btn = icon_button("next", "Halaman berikutnya", self.next_spread, 20)
        self.pos_label = Gtk.Label()
        self.list_btn = Gtk.MenuButton()
        self.list_btn.add(Icon("list", 18))
        self.list_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.list_btn.set_tooltip_text("Daftar halaman")
        self.pop = Gtk.Popover()
        self.list_btn.set_popover(self.pop)
        self.list_box = Gtk.ListBox()
        sw = Gtk.ScrolledWindow()
        sw.set_min_content_height(80)
        sw.set_max_content_height(320)
        sw.set_min_content_width(220)
        sw.set_propagate_natural_height(True)
        sw.add(self.list_box)
        sw.show_all()
        self.pop.add(sw)
        self.list_box.connect("row-activated", self._on_list_pick)
        self.pop.connect("show", lambda *_: self._fill_list())

        self.status = Gtk.Label(xalign=0)
        self.status.get_style_context().add_class("dim-label")
        self.status.set_ellipsize(Pango.EllipsizeMode.MIDDLE)

        nav.pack_start(self.prev_btn, False, False, 0)
        nav.pack_start(self.pos_label, False, False, 6)
        nav.pack_start(self.next_btn, False, False, 0)
        nav.pack_start(self.list_btn, False, False, 6)
        nav.pack_start(self.status, True, True, 10)
        nav.pack_end(icon_button("folder", "Buka folder jurnal", self.open_folder), False, False, 0)
        nav.pack_end(icon_button("trash", "Hapus halaman aktif", self.delete_page), False, False, 0)
        nav.pack_end(icon_button("pencil", "Ubah nama halaman aktif", self.rename_page), False, False, 0)
        nav.pack_end(icon_button("plus", "Halaman baru", self.add_page), False, False, 0)
        self.pack_start(nav, False, False, 0)

        self.refresh_sections(select=storage.get_config("journal_last_section"))

    # ---------- util
    @property
    def win(self):
        top = self.get_toplevel()
        return top if top.is_toplevel() else None

    def sec_dir(self, sec):
        return os.path.join(self.root, sec)

    def page_path(self, sec, name):
        return os.path.join(self.root, sec, name + ".txt")

    def set_active(self, page):
        self.active = page
        for p in (self.left, self.right):
            ctx = p.number_label.get_style_context()
            (ctx.add_class if p is page else ctx.remove_class)("page-no-active")

    def flush(self):
        self.left.flush()
        self.right.flush()

    # ---------- urutan halaman
    def _load_order(self, sec):
        d = self.sec_dir(sec)
        try:
            files = [f[:-4] for f in os.listdir(d) if f.lower().endswith(".txt") and not f.startswith(".")]
        except OSError:
            files = []
        try:
            with open(os.path.join(d, ORDER_FILE), encoding="utf-8") as f:
                saved = [n for n in json.load(f) if n in files]
        except (OSError, ValueError):
            saved = []
        rest = sorted((n for n in files if n not in saved),
                      key=lambda n: (os.path.getctime(self.page_path(sec, n)), n.casefold()))
        return saved + rest

    def _save_order(self):
        if not self.section:
            return
        try:
            with open(os.path.join(self.sec_dir(self.section), ORDER_FILE), "w", encoding="utf-8") as f:
                json.dump(self.pages, f, ensure_ascii=False)
        except OSError:
            pass

    # ---------- bagian (tab)
    def refresh_sections(self, select=None):
        self.flush()
        for c in self.tabbox.get_children():
            self.tabbox.remove(c)
        self._tabs = {}
        try:
            names = sorted((n for n in os.listdir(self.root)
                            if not n.startswith(".") and os.path.isdir(os.path.join(self.root, n))),
                           key=str.casefold)
        except OSError:
            names = []
        if not names:
            os.makedirs(self.sec_dir("Umum"), exist_ok=True)
            names = ["Umum"]
        group = None
        self.loading = True
        for i, n in enumerate(names):
            b = Gtk.RadioButton.new_with_label_from_widget(group, n)
            b.set_mode(False)
            group = group or b
            ctx = b.get_style_context()
            ctx.add_class("sec-tab")
            ctx.add_class(f"sec-c{i % TAB_COLORS}")
            b.connect("toggled", self._on_tab_toggled, n)
            self.tabbox.pack_start(b, False, False, 0)
            self._tabs[n] = b
        self.tabbox.show_all()
        target = select if select in self._tabs else names[0]
        self._tabs[target].set_active(True)
        self.loading = False
        self.section = None
        self._open_section(target)

    def _on_tab_toggled(self, btn, name):
        if self.loading or not btn.get_active():
            return
        self._open_section(name)

    def _open_section(self, name):
        if name == self.section:
            return
        self.flush()
        self.section = name
        storage.set_config("journal_last_section", name)
        self.pages = self._load_order(name)
        self._save_order()
        self.spread = 0
        self.render()

    # ---------- tampilan dua halaman
    def total_spreads(self):
        return max(1, (len(self.pages) + 1) // 2)

    def render(self):
        self.flush()
        n = len(self.pages)
        self.spread = max(0, min(self.spread, self.total_spreads() - 1))
        i = self.spread * 2
        for k, page in enumerate((self.left, self.right)):
            idx = i + k
            if idx < n:
                page.show_page(self.section, self.pages[idx], idx + 1)
            else:
                page.show_empty()
        self.prev_btn.set_sensitive(self.spread > 0)
        self.next_btn.set_sensitive(self.spread < self.total_spreads() - 1)
        if n == 0:
            self.pos_label.set_text("Belum ada halaman")
        else:
            last = min(i + 2, n)
            span = f"{i + 1}" if last == i + 1 else f"{i + 1}-{last}"
            self.pos_label.set_text(f"Halaman {span} dari {n}")
        self.status.set_text(f"Folder jurnal: {self.root}/{self.section}")
        self.set_active(self.left if self.left.path else None)

    def prev_spread(self):
        self.spread -= 1
        self.render()

    def next_spread(self):
        self.spread += 1
        self.render()

    def goto_page(self, idx):
        self.spread = idx // 2
        self.render()
        (self.left if idx % 2 == 0 else self.right).text.grab_focus()

    def _on_list_pick(self, _lb, row):
        self.pop.popdown()
        self.goto_page(row.idx)

    def _fill_list(self):
        for c in self.list_box.get_children():
            self.list_box.remove(c)
        for idx, name in enumerate(self.pages):
            row = Gtk.ListBoxRow()
            row.idx = idx
            lb = Gtk.Label(label=f"{idx + 1}.  {name}", xalign=0)
            lb.set_margin_top(4)
            lb.set_margin_bottom(4)
            lb.set_margin_start(8)
            lb.set_margin_end(8)
            row.add(lb)
            self.list_box.add(row)
        self.list_box.show_all()

    # ---------- aksi bagian
    def add_section(self):
        name = ask_text(self.win, "Bagian baru", "Nama bagian:")
        name = storage.safe_name(name) if name else None
        if not name:
            return
        os.makedirs(self.sec_dir(name), exist_ok=True)
        self.refresh_sections(select=name)

    def rename_section(self):
        sec = self.section
        new = ask_text(self.win, "Ubah nama bagian", "Nama baru:", sec or "")
        new = storage.safe_name(new) if new else None
        if not sec or not new or new == sec:
            return
        if os.path.exists(self.sec_dir(new)):
            info(self.win, "Nama itu sudah dipakai.")
            return
        self.flush()
        os.rename(self.sec_dir(sec), self.sec_dir(new))
        self.refresh_sections(select=new)

    def delete_section(self):
        sec = self.section
        if not sec:
            return
        if not confirm(self.win, f"Hapus bagian \"{sec}\"?",
                       f"{len(self.pages)} halaman di dalamnya akan ikut terhapus permanen."):
            return
        self.flush()
        self.left.path = self.right.path = None
        shutil.rmtree(self.sec_dir(sec), ignore_errors=True)
        self.refresh_sections()

    # ---------- aksi halaman
    def _target(self):
        p = self.active if self.active and self.active.path else (self.left if self.left.path else None)
        return p

    def add_page(self):
        if not self.section:
            return
        name = ask_text(self.win, "Halaman baru", "Judul halaman:", datetime.date.today().isoformat())
        name = storage.safe_name(name) if name else None
        if not name:
            return
        base, n = name, 2
        while os.path.exists(self.page_path(self.section, name)):
            name = f"{base} ({n})"
            n += 1
        self.flush()
        open(self.page_path(self.section, name), "a", encoding="utf-8").close()
        self.pages.append(name)
        self._save_order()
        self.goto_page(len(self.pages) - 1)

    def rename_page(self):
        p = self._target()
        if not p:
            return
        new = ask_text(self.win, "Ubah nama halaman", "Judul baru:", p.name)
        new = storage.safe_name(new) if new else None
        if not new or new == p.name:
            return
        if os.path.exists(self.page_path(self.section, new)):
            info(self.win, "Nama itu sudah dipakai.")
            return
        self.flush()
        idx = self.pages.index(p.name)
        os.rename(self.page_path(self.section, p.name), self.page_path(self.section, new))
        self.pages[idx] = new
        self._save_order()
        self.render()

    def delete_page(self):
        p = self._target()
        if not p:
            return
        if not confirm(self.win, f"Hapus halaman \"{p.name}\"?", "File .txt-nya akan dihapus permanen."):
            return
        self.flush()
        idx = self.pages.index(p.name)
        self.left.path = self.right.path = None
        try:
            os.remove(self.page_path(self.section, p.name))
        except OSError:
            pass
        del self.pages[idx]
        self._save_order()
        self.render()

    # ---------- folder
    def set_root(self, path):
        self.flush()
        self.root = path
        os.makedirs(path, exist_ok=True)
        self.refresh_sections()

    def open_folder(self):
        Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(self.root).get_uri(), None)
