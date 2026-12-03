"""Panel Claude Chat untuk Coolby:
- Mendukung Anthropic API (streaming + gambar/PDF/file) & Claude Code CLI
- Riwayat percakapan tersimpan permanen (claude_history.json) & bisa dibuka kembali
- Persona Coolby aktif di mode API maupun CLI
- Integrasi langsung ke balon dialog (speech bubble) & ekspresi robot Coolby
"""
import base64
import datetime
import glob
import json
import mimetypes
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango  # noqa: E402

from . import storage, widget_context
from .icons import Icon, icon_button
from .widgets import focus_on_click

HISTORY_FILE = "claude_history.json"

MODELS = [
    ("claude-sonnet-4-20250514", "Claude Sonnet 4"),
    ("claude-haiku-4-5-20251001", "Claude Haiku 4.5"),
    ("claude-opus-4-20250514", "Claude Opus 4"),
]

DEFAULT_PERSONA = (
    "Kamu adalah Coolby, robot kecil pendamping desktop yang ramah, cerdas, dan ceria. "
    "Posisikan dirimu sebagai Coolby (sebut dirimu 'aku' atau 'Coolby'). "
    "Jawab dengan gaya bahasa santai, ringkas, membantu, dan jangan gunakan emoji."
)

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
MAX_TEXT_BYTES = 120_000
MAX_BIN_BYTES = 15_000_000
MAX_PREVIEW_PIXELS = 50_000_000
PASTE_DIR = os.path.join(storage.DATA_DIR, "tempelan")   # gambar hasil Ctrl+V
MAX_PASTED = 50

# Nama file rahasia yang ditolak di mana pun letaknya
_SECRET_NAME = re.compile(
    r"(^id_(rsa|dsa|ecdsa|ed25519)$|\.(pem|key|p12|pfx|kdbx|keystore|jks|ovpn|gpg|asc)$"
    r"|^(credentials|secrets?)(\.(json|ya?ml|toml|ini|txt))?$)",
    re.IGNORECASE,
)


def _is_safe_user_path(path):
    """Hanya file biasa di dalam home, di luar folder tersembunyi, data aplikasi, dan file rahasia."""
    try:
        real = os.path.realpath(path)
    except (OSError, ValueError):
        return False
    # gambar yang ditempel pengguna sendiri, disimpan oleh aplikasi
    if os.path.dirname(real) == os.path.realpath(PASTE_DIR):
        return os.path.isfile(real)
    home = os.path.realpath(os.path.expanduser("~"))
    if not real.startswith(home + os.sep):
        return False
    parts = os.path.relpath(real, home).split(os.sep)
    # semua file/folder tersembunyi: .ssh, .env, .claude, .config, .git-credentials, dst.
    if any(p.startswith(".") for p in parts) or parts[0] == "snap":
        return False
    data_dir = os.path.realpath(storage.DATA_DIR)
    if real.startswith(data_dir + os.sep) or _SECRET_NAME.search(parts[-1]):
        return False
    return os.path.isfile(real)


def _save_pasted_image(pixbuf):
    """Simpan gambar dari clipboard (0600), buang yang paling lama."""
    os.makedirs(PASTE_DIR, mode=0o700, exist_ok=True)
    path = os.path.join(PASTE_DIR, f"tempel-{datetime.datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}.png")
    os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    pixbuf.savev(path, "png", [], [])
    for old in sorted(os.listdir(PASTE_DIR))[:-MAX_PASTED]:
        os.remove(os.path.join(PASTE_DIR, old))
    return path


def _can_preview(path):
    return os.path.isabs(path) and _is_safe_user_path(path) and os.path.getsize(path) <= MAX_BIN_BYTES


def _load_thumb(path, max_w, max_h):
    """Pixbuf yang diperkecil, atau None bila bukan gambar yang aman ditampilkan."""
    if os.path.splitext(path)[1].lower() not in IMAGE_EXTS or not _can_preview(path):
        return None
    try:
        fmt, w, h = GdkPixbuf.Pixbuf.get_file_info(path)
        if not fmt or w * h > MAX_PREVIEW_PIXELS:
            return None
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, min(w, max_w), min(h, max_h), True)
        return pb.apply_embedded_orientation()
    except GLib.Error:
        return None


def _sandbox_cwd():
    """Folder kerja terisolasi untuk Claude CLI agar tidak pernah berjalan di / atau $HOME."""
    d = os.path.join(storage.DATA_DIR, "sandbox")
    os.makedirs(d, mode=0o700, exist_ok=True)
    return d


def _find_claude_cli():
    """Cari binary 'claude' termasuk di NVM, ~/.local/bin, npm-global, dan Claude Desktop (saat autostart tanpa .bashrc)."""
    found = shutil.which("claude")
    if found:
        return found
    home = os.path.expanduser("~")
    candidates = [
        os.path.join(home, ".local", "bin", "claude"),
        os.path.join(home, ".npm-global", "bin", "claude"),
        os.path.join(home, ".claude", "local", "claude"),
        "/usr/local/bin/claude",
    ]
    # NVM node versions (ambil versi terbaru dulu)
    candidates.extend(sorted(glob.glob(os.path.join(home, ".nvm", "versions", "node", "*", "bin", "claude")), reverse=True))
    # Claude Desktop claude-code binary
    candidates.extend(sorted(glob.glob(os.path.join(home, ".config", "Claude", "claude-code", "*", "claude")), reverse=True))
    for p in candidates:
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def _md_to_pango(text):
    """Ubah markdown dasar (**tebal** dan `kode`) menjadi Pango markup yang aman."""
    esc = GLib.markup_escape_text(text)
    esc = re.sub(r"`([^`\n]+)`", r"<tt><span foreground='#6ee7b7'>\1</span></tt>", esc)
    esc = re.sub(r"\*\*([^\*\n]+)\*\*", r"<b>\1</b>", esc)
    return esc


def _bubble_snippet(text, limit=76):
    """Ambil ringkasan singkat satu kalimat yang bersih untuk balon teks Coolby."""
    clean = re.sub(r"```[\s\S]*?```", "", text)
    clean = re.sub(r"[`*_#>]", "", clean)
    clean = " ".join(clean.split()).strip()
    if not clean:
        return "Sudah aku jawab di jendela chat."
    # Ambil kalimat pertama bila cukup pendek
    m = re.match(r"^(.{12,76}?[.!?])(?:\s|$)", clean)
    if m:
        return m.group(1)
    return clean if len(clean) <= limit else (clean[: limit - 3].rstrip() + "...")


def _build_api_content(text, attachments):
    """Susun array content multimodal untuk Anthropic Messages API (hanya file aman)."""
    blocks = []
    for path in attachments:
        if not _is_safe_user_path(path):
            blocks.append({"type": "text", "text": f"[Diblokir demi keamanan: {os.path.basename(path)}]"})
            continue
        name = os.path.basename(path)
        ext = os.path.splitext(name)[1].lower()
        size = os.path.getsize(path)
        if ext in IMAGE_EXTS:
            if size > MAX_BIN_BYTES:
                blocks.append({"type": "text", "text": f"[Lampiran gambar terlalu besar: {name}]"})
                continue
            mime = mimetypes.guess_type(path)[0] or "image/png"
            if mime == "image/jpg":
                mime = "image/jpeg"
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            blocks.append({
                "type": "image",
                "source": {"type": "base64", "media_type": mime, "data": b64},
            })
        elif ext == ".pdf":
            if size > MAX_BIN_BYTES:
                blocks.append({"type": "text", "text": f"[Lampiran PDF terlalu besar: {name}]"})
                continue
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            blocks.append({
                "type": "document",
                "source": {"type": "base64", "media_type": "application/pdf", "data": b64},
            })
        else:
            try:
                with open(path, "rb") as f:
                    raw = f.read(MAX_TEXT_BYTES)
                content_str = raw.decode("utf-8", errors="replace")
                trunc = "\n...(dipotong)" if size > MAX_TEXT_BYTES else ""
                blocks.append({
                    "type": "text",
                    "text": f"--- File: {name} ---\n{content_str}{trunc}\n--- Akhir File ---",
                })
            except OSError:
                blocks.append({"type": "text", "text": f"[Gagal membaca file: {name}]"})
    if text:
        blocks.append({"type": "text", "text": text})
    return blocks


class ClaudeChatView(Gtk.Box):
    """Antarmuka chat Coolby (Claude API/CLI) dengan riwayat tersimpan & balon robot interaktif."""

    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.app = app
        self.set_border_width(12)

        self.backend = storage.get_config("claude_backend", "api")
        self.model = storage.get_config("claude_model", MODELS[0][0])
        self.persona = storage.get_config("claude_persona", DEFAULT_PERSONA)
        self.bubble_sync = bool(storage.get_config("claude_bubble_sync", True))
        self.see_widgets = bool(storage.get_config("claude_see_widgets", True))

        self.sessions = storage.load_json(HISTORY_FILE, [])
        if not isinstance(self.sessions, list):
            self.sessions = []
        self.current_session = None
        self.history = []          # riwayat messages API untuk sesi aktif
        self.cli_started = False
        self.attachments = []
        self.busy = False
        self.history_open = False

        # ---------- Bar status atas
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        self.btn_hist = icon_button("list", "Riwayat percakapan", self.toggle_history_panel,
                                    size=15, flat=False, color="cyan")
        self.btn_hist.get_style_context().add_class("ov-pill-btn")
        top.pack_start(self.btn_hist, False, False, 0)

        self.mode_lbl = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.mode_lbl.get_style_context().add_class("ov-meta")
        top.pack_start(self.mode_lbl, True, True, 0)

        btn_new = icon_button("plus", "Percakapan baru", self.new_session, size=15, flat=False, color="mint")
        btn_new.get_style_context().add_class("ov-pill-btn")
        btn_cfg = icon_button("settings", "Pengaturan Coolby AI (API / CLI / Persona)",
                              self.open_settings, size=15, flat=False, color="text")
        btn_cfg.get_style_context().add_class("ov-pill-btn")
        top.pack_end(btn_cfg, False, False, 0)
        top.pack_end(btn_new, False, False, 0)
        self.pack_start(top, False, False, 0)

        # ---------- Panel Riwayat Percakapan (collapsible)
        self.hist_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.hist_wrap.set_no_show_all(True)
        hist_hdr = Gtk.Label(label="RIWAYAT PERCAKAPAN", xalign=0)
        hist_hdr.get_style_context().add_class("ov-kicker")
        self.hist_wrap.pack_start(hist_hdr, False, False, 0)

        self.hist_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        hsw = Gtk.ScrolledWindow()
        hsw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        hsw.set_size_request(-1, 130)
        hsw.add(self.hist_list)
        self.hist_wrap.pack_start(hsw, False, False, 0)
        self.pack_start(self.hist_wrap, False, False, 0)

        # ---------- Area pesan scrollable
        self.msg_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.msg_box.set_border_width(6)
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroll.add(self.msg_box)
        self.pack_start(self.scroll, True, True, 0)

        # ---------- Bar chip lampiran
        self.att_flow = Gtk.FlowBox()
        self.att_flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.att_flow.set_max_children_per_line(4)
        self.att_flow.set_row_spacing(4)
        self.att_flow.set_column_spacing(6)
        self.att_flow.set_no_show_all(True)
        self.pack_start(self.att_flow, False, False, 0)

        # ---------- Bar input bawah
        inp_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        self.btn_attach = icon_button("paperclip", "Lampirkan file / gambar / PDF",
                                      self.pick_files, size=16, flat=False, color="cyan")
        self.btn_attach.get_style_context().add_class("ov-pill-btn")
        inp_row.pack_start(self.btn_attach, False, False, 0)

        self.entry = Gtk.Entry(placeholder_text="Ketik, tempel (Ctrl+V), atau tarik file...")
        self.entry.connect("activate", lambda *_: self.send_message())
        self.entry.connect("paste-clipboard", self._on_paste)
        focus_on_click(self.entry)
        self.clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        inp_row.pack_start(self.entry, True, True, 0)

        self.btn_send = icon_button("send", "Kirim pesan (Enter)",
                                    self.send_message, size=16, flat=False, color="mint")
        self.btn_send.get_style_context().add_class("ov-pill-btn")
        inp_row.pack_end(self.btn_send, False, False, 0)

        self.pack_start(inp_row, False, False, 0)

        # ---------- Drag & drop file
        self.drag_dest_set(
            Gtk.DestDefaults.ALL,
            [Gtk.TargetEntry.new("text/uri-list", 0, 0)],
            Gdk.DragAction.COPY,
        )
        self.connect("drag-data-received", self._on_drop)

        self._refresh_mode_label()
        if self.sessions:
            self.load_session(self.sessions[0]["id"])
        else:
            self.new_session()

    # ---------- riwayat percakapan
    def _save_sessions(self):
        storage.save_json(HISTORY_FILE, self.sessions[:40])

    def _ensure_session(self, first_text=""):
        if self.current_session is not None:
            return
        title = (first_text or "Percakapan baru").strip().splitlines()[0][:36]
        sess = {
            "id": uuid.uuid4().hex[:10],
            "title": title,
            "updated": datetime.datetime.now().strftime("%d %b %H:%M"),
            "messages": [],
        }
        self.sessions.insert(0, sess)
        self.current_session = sess
        self._save_sessions()
        if self.history_open:
            self._rebuild_history_list()

    def _preview(self, path):
        """Klik lampiran: gambar tampil besar, PDF dibuka di penampil bawaan."""
        if not _can_preview(path):
            return
        if path.lower().endswith(".pdf"):
            Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(path).get_uri(), None)
            return
        parent = self.get_toplevel()
        wa = Gdk.Display.get_default().get_monitor(0).get_workarea()
        pb = _load_thumb(path, int(wa.width * 0.7), int(wa.height * 0.7))
        if not pb:
            return
        dlg = Gtk.Dialog(title=os.path.basename(path),
                         transient_for=parent if isinstance(parent, Gtk.Window) else None)
        dlg.set_skip_taskbar_hint(True)
        dlg.set_keep_above(True)
        dlg.get_content_area().add(Gtk.Image.new_from_pixbuf(pb))
        dlg.add_button("Tutup", Gtk.ResponseType.CLOSE)
        dlg.connect("response", lambda d, _r: d.destroy())
        dlg.show_all()
        dlg.present()

    def _attachment_widget(self, path, max_w, max_h):
        """Thumbnail untuk gambar, chip nama untuk file lain."""
        name = os.path.basename(path)
        ext = os.path.splitext(name)[1].lower()
        pb = _load_thumb(path, max_w, max_h)
        if pb:
            body = Gtk.Image.new_from_pixbuf(pb)
        else:
            body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            body.pack_start(Icon("image" if ext in IMAGE_EXTS else "file", 12, color="cyan"), False, False, 0)
            body.pack_start(Gtk.Label(label=name[:22]), False, False, 0)
        if pb or (ext == ".pdf" and _can_preview(path)):
            btn = Gtk.Button()
            btn.set_relief(Gtk.ReliefStyle.NONE)
            btn.set_can_focus(False)
            btn.set_tooltip_text(f"Lihat {name}")
            btn.connect("clicked", lambda *_: self._preview(path))
        else:
            btn = Gtk.Box()
        btn.get_style_context().add_class("chat-chip")
        btn.add(body)
        return btn

    def _record_message(self, role, text, files=None):
        self._ensure_session(text if role == "user" else "Percakapan")
        self.current_session["messages"].append({
            "role": role,
            "text": text,
            "files": [os.path.basename(p) for p in (files or [])],
            "paths": list(files or []),          # untuk preview saat riwayat dibuka lagi
        })
        self.current_session["updated"] = datetime.datetime.now().strftime("%d %b %H:%M")
        # Pindahkan sesi aktif ke paling atas
        sid = self.current_session["id"]
        self.sessions = [self.current_session] + [s for s in self.sessions if s["id"] != sid]
        self._save_sessions()
        if self.history_open:
            self._rebuild_history_list()

    def toggle_history_panel(self):
        self.history_open = not self.history_open
        if self.history_open:
            self._rebuild_history_list()
            self.hist_wrap.set_no_show_all(False)
            self.hist_wrap.show_all()
        else:
            self.hist_wrap.hide()
            self.hist_wrap.set_no_show_all(True)

    def _rebuild_history_list(self):
        for ch in self.hist_list.get_children():
            self.hist_list.remove(ch)
        if not self.sessions:
            lbl = Gtk.Label(label="Belum ada riwayat percakapan.")
            lbl.get_style_context().add_class("ov-meta")
            lbl.set_margin_top(12)
            self.hist_list.add(lbl)
            self.hist_list.show_all()
            return
        active_id = self.current_session["id"] if self.current_session else None
        for s in self.sessions:
            row = Gtk.ListBoxRow()
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            box.set_border_width(4)

            btn = Gtk.Button()
            btn.set_relief(Gtk.ReliefStyle.NONE)
            btn.set_can_focus(False)
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            ic_col = "mint" if s["id"] == active_id else "muted"
            inner.pack_start(Icon("chat", 13, color=ic_col), False, False, 0)
            tlbl = Gtk.Label(label=s.get("title", "Chat"), xalign=0, ellipsize=Pango.EllipsizeMode.END)
            if s["id"] == active_id:
                tlbl.get_style_context().add_class("ov-title")
            inner.pack_start(tlbl, True, True, 0)
            dlbl = Gtk.Label(label=s.get("updated", ""), xalign=1)
            dlbl.get_style_context().add_class("ov-meta")
            inner.pack_end(dlbl, False, False, 0)
            btn.add(inner)
            btn.connect("clicked", lambda _b, sid=s["id"]: self.load_session(sid))

            rm = icon_button("trash", "Hapus percakapan", lambda sid=s["id"]: self.delete_session(sid),
                             size=13, color="muted")
            box.pack_start(btn, True, True, 0)
            box.pack_end(rm, False, False, 0)
            row.add(box)
            self.hist_list.add(row)
        self.hist_list.show_all()

    def load_session(self, sid):
        sess = next((s for s in self.sessions if s["id"] == sid), None)
        if not sess:
            return
        self.current_session = sess
        self.cli_started = False
        self.history = []
        for ch in self.msg_box.get_children():
            self.msg_box.remove(ch)
        for m in sess.get("messages", []):
            self._append_bubble(m["role"], m["text"], files=m.get("paths") or m.get("files"))
            self.history.append({"role": m["role"], "content": m["text"]})
        if not sess.get("messages"):
            self._add_welcome()
        if self.history_open:
            self._rebuild_history_list()

    def delete_session(self, sid):
        self.sessions = [s for s in self.sessions if s["id"] != sid]
        self._save_sessions()
        if self.current_session and self.current_session["id"] == sid:
            self.current_session = None
            if self.sessions:
                self.load_session(self.sessions[0]["id"])
            else:
                self.new_session()
        if self.history_open:
            self._rebuild_history_list()

    def new_session(self):
        self.current_session = None
        self.history = []
        self.cli_started = False
        self.attachments.clear()
        self._rebuild_attachment_chips()
        for ch in self.msg_box.get_children():
            self.msg_box.remove(ch)
        self._add_welcome()
        if self.history_open:
            self._rebuild_history_list()

    # ---------- status & tampilan
    def _api_key(self):
        return (storage.get_config("claude_api_key", "") or os.environ.get("ANTHROPIC_API_KEY", "")).strip()

    def _model_label(self):
        for mid, lbl in MODELS:
            if mid == self.model:
                return lbl
        return self.model

    def _refresh_mode_label(self):
        if self.backend == "cli":
            cli_ok = bool(_find_claude_cli())
            st = "Coolby  |  Claude CLI" + ("" if cli_ok else " (Belum terpasang)")
        else:
            st = f"Coolby  |  {self._model_label()}" + ("" if self._api_key() else " (API belum diatur)")
        self.mode_lbl.set_text(st)

    def _add_welcome(self):
        self._append_bubble(
            "assistant",
            "Halo, aku **Coolby**! Tanya apa saja atau lampirkan gambar, PDF, dan file kode.\n"
            "Klik ikon daftar di kiri atas untuk melihat riwayat percakapan.",
        )

    def _scroll_bottom(self):
        adj = self.scroll.get_vadjustment()
        adj.set_value(adj.get_upper() - adj.get_page_size())
        return False

    def _append_bubble(self, role, text, files=None):
        outer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        card.get_style_context().add_class("chat-user" if role == "user" else "chat-ai")

        if files:
            frow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=2)
            for p in files:
                frow.add(self._attachment_widget(p, 220, 160))
            card.pack_start(frow, False, False, 0)

        lbl = Gtk.Label(xalign=0, wrap=True)
        lbl.set_markup(_md_to_pango(text))
        lbl.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        lbl.set_selectable(True)
        lbl.set_max_width_chars(46)
        card.pack_start(lbl, True, True, 0)

        if role == "user":
            outer.pack_end(card, False, False, 0)
        else:
            outer.pack_start(card, False, False, 0)

        self.msg_box.pack_start(outer, False, False, 0)
        outer.show_all()
        GLib.idle_add(self._scroll_bottom)
        return lbl

    # ---------- lampiran
    def _add_attachment_safe(self, path):
        if not _is_safe_user_path(path):
            self._append_bubble(
                "assistant",
                f"Demi keamanan data, file **{os.path.basename(path)}** berada di direktori sistem atau folder sensitif sehingga tidak diizinkan dilampirkan.",
            )
            return
        if path not in self.attachments:
            self.attachments.append(path)

    def pick_files(self):
        parent = self.get_toplevel()
        d = Gtk.FileChooserNative.new(
            "Pilih file / gambar / PDF",
            parent if isinstance(parent, Gtk.Window) else None,
            Gtk.FileChooserAction.OPEN,
            "Lampirkan",
            "Batal",
        )
        d.set_select_multiple(True)
        if d.run() == Gtk.ResponseType.ACCEPT:
            for p in d.get_filenames():
                if p:
                    self._add_attachment_safe(p)
            self._rebuild_attachment_chips()
        d.destroy()

    def _on_paste(self, entry):
        """Ctrl+V: file atau gambar menjadi lampiran; teks biasa ditempel seperti biasa."""
        cb = self.clipboard
        uris = cb.wait_for_uris() if cb.wait_is_uris_available() else []
        paths = [GLib.filename_from_uri(u)[0] for u in uris if u.startswith("file://")]
        if not paths:
            if cb.wait_is_text_available() or not cb.wait_is_image_available():
                return
            pb = cb.wait_for_image()
            if not pb or pb.get_width() * pb.get_height() > MAX_PREVIEW_PIXELS:
                return
            try:
                paths = [_save_pasted_image(pb)]
            except (OSError, GLib.Error) as exc:
                self._append_bubble("assistant", f"Gambar gagal ditempel: {exc}")
                return
        entry.stop_emission_by_name("paste-clipboard")
        for path in paths:
            self._add_attachment_safe(path)
        self._rebuild_attachment_chips()

    def _on_drop(self, _w, _ctx, _x, _y, sel, _info, _t):
        for uri in sel.get_uris():
            if uri.startswith("file://"):
                p = urllib.parse.unquote(urllib.parse.urlparse(uri).path)
                if p:
                    self._add_attachment_safe(p)
        self._rebuild_attachment_chips()

    def _remove_attachment(self, path):
        if path in self.attachments:
            self.attachments.remove(path)
        self._rebuild_attachment_chips()

    def _rebuild_attachment_chips(self):
        for child in self.att_flow.get_children():
            self.att_flow.remove(child)
        if not self.attachments:
            self.att_flow.hide()
            return
        for p in self.attachments:
            item = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
            item.pack_start(self._attachment_widget(p, 72, 56), False, False, 0)
            rm = icon_button("close", "Hapus lampiran", lambda pp=p: self._remove_attachment(pp), size=11, color="muted")
            rm.set_valign(Gtk.Align.START)
            item.pack_start(rm, False, False, 0)
            self.att_flow.add(item)
        self.att_flow.set_no_show_all(False)
        self.att_flow.show_all()

    # ---------- pengaturan
    def open_settings(self):
        parent = self.get_toplevel()
        dlg = Gtk.Dialog(
            title="Pengaturan Coolby AI",
            transient_for=parent if isinstance(parent, Gtk.Window) else None,
            modal=True,
        )
        dlg.add_buttons("Batal", Gtk.ResponseType.CANCEL, "Simpan", Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        box = dlg.get_content_area()
        box.set_border_width(14)
        box.set_spacing(10)

        box.pack_start(Gtk.Label(label="Metode Koneksi:", xalign=0), False, False, 0)
        cb_back = Gtk.ComboBoxText()
        cb_back.append("api", "Anthropic API Key (Streaming + Gambar/PDF/Kode)")
        cb_back.append("cli", "Claude Code CLI (Akun Claude Pro/Max)")
        cb_back.set_active_id(self.backend)
        box.pack_start(cb_back, False, False, 0)

        box.pack_start(Gtk.Label(label="Model Claude (Mode API):", xalign=0), False, False, 0)
        cb_mod = Gtk.ComboBoxText()
        for mid, lbl in MODELS:
            cb_mod.append(mid, lbl)
        cb_mod.set_active_id(self.model)
        box.pack_start(cb_mod, False, False, 0)

        box.pack_start(Gtk.Label(label="Anthropic API Key (sk-ant-...):", xalign=0), False, False, 0)
        key_entry = Gtk.Entry()
        key_entry.set_visibility(False)
        key_entry.set_placeholder_text("sk-ant-api03-...")
        key_entry.set_text(storage.get_config("claude_api_key", ""))
        key_entry.set_width_chars(40)
        box.pack_start(key_entry, False, False, 0)

        box.pack_start(Gtk.Label(label="Persona Coolby (System Prompt):", xalign=0), False, False, 0)
        p_tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD)
        p_tv.get_buffer().set_text(self.persona)
        p_sw = Gtk.ScrolledWindow()
        p_sw.set_size_request(360, 72)
        p_sw.add(p_tv)
        box.pack_start(p_sw, False, False, 0)

        chk_bubble = Gtk.CheckButton.new_with_label("Tampilkan ringkasan jawaban di balon teks robot Coolby")
        chk_bubble.set_active(self.bubble_sync)
        box.pack_start(chk_bubble, False, False, 0)

        chk_see = Gtk.CheckButton.new_with_label(
            "Coolby boleh melihat isi widget (dikirim ke Claude; jurnal tidak ikut)")
        chk_see.set_active(self.see_widgets)
        box.pack_start(chk_see, False, False, 0)

        dlg.set_skip_taskbar_hint(True)
        dlg.show_all()
        if dlg.run() == Gtk.ResponseType.OK:
            self.backend = cb_back.get_active_id() or "api"
            self.model = cb_mod.get_active_id() or MODELS[0][0]
            api_key = key_entry.get_text().strip()
            pbuf = p_tv.get_buffer()
            self.persona = pbuf.get_text(pbuf.get_start_iter(), pbuf.get_end_iter(), False).strip() or DEFAULT_PERSONA
            self.bubble_sync = chk_bubble.get_active()
            self.see_widgets = chk_see.get_active()
            storage.set_config("claude_see_widgets", self.see_widgets)
            storage.set_config("claude_backend", self.backend)
            storage.set_config("claude_model", self.model)
            storage.set_config("claude_api_key", api_key)
            storage.set_config("claude_persona", self.persona)
            storage.set_config("claude_bubble_sync", self.bubble_sync)
            try:
                cfg_path = os.path.join(storage.DATA_DIR, "config.json")
                if os.path.exists(cfg_path):
                    os.chmod(cfg_path, 0o600)
            except OSError:
                pass
            self._refresh_mode_label()
        dlg.destroy()

    # ---------- kirim & terima pesan
    def send_message(self):
        if self.busy:
            return
        text = self.entry.get_text().strip()
        files = list(self.attachments)
        if not text and not files:
            return

        if self.backend == "api" and not self._api_key():
            self._append_bubble("assistant", "API Key belum diisi. Klik ikon pengaturan di kanan atas untuk memasukkan Anthropic API Key atau pindah ke mode Claude CLI.")
            self.open_settings()
            return

        self.entry.set_text("")
        self.attachments.clear()
        self._rebuild_attachment_chips()
        user_display = text or "(Lampiran dikirim)"
        self._append_bubble("user", user_display, files=files)
        self._record_message("user", user_display, files=files)

        ai_lbl = self._append_bubble("assistant", "Sebentar ya, Coolby sedang berpikir...")
        self.busy = True
        self.btn_send.set_sensitive(False)
        if hasattr(self.app, "pet"):
            self.app.pet.set_mood("curious", 15.0)
            if self.bubble_sync:
                self.app.pet.say("Sebentar ya, aku cek dulu...", 3.5)

        # dibaca di thread utama karena menyentuh widget GTK
        snapshot = widget_context.snapshot(self.app) if self.see_widgets else ""
        run = self._run_cli if self.backend == "cli" else self._run_api
        threading.Thread(target=run, args=(text, files, ai_lbl, snapshot), daemon=True).start()

    def _apply_tasks(self, reply):
        """Simpan tugas yang diminta; konfirmasinya ditulis aplikasi, bukan model."""
        clean, tasks = widget_context.extract_tasks(reply)
        saved = []
        for date, text in tasks:
            try:
                self.app.todos.add(date, text)
                saved.append(f"Tersimpan di kalender: {storage.format_date(date)} - {text}")
            except OSError as exc:
                saved.append(f"Gagal menyimpan tugas: {exc}")
        if tasks:
            cal = self.app.calendar.cal        # tampilkan tanggal tugas pertama
            first = tasks[0][0]
            cal.select_month(first.month - 1, first.year)
            cal.select_day(first.day)
        return "\n\n".join(p for p in (clean, "\n".join(saved)) if p) or "(Tidak ada balasan)"

    def _finish(self, ai_lbl, full_text, error=None):
        self.busy = False
        self.btn_send.set_sensitive(True)
        if error:
            ai_lbl.set_text(error)
        elif full_text:
            full_text = self._apply_tasks(full_text)
            ai_lbl.set_markup(_md_to_pango(full_text))
            self._record_message("assistant", full_text)
        GLib.idle_add(self._scroll_bottom)
        if hasattr(self.app, "pet"):
            pet = self.app.pet
            if error:
                pet.set_mood("surprised", 2.5)
                if self.bubble_sync:
                    pet.say("Ada kendala saat menjawab. Cek panel chat ya.", 4.0)
            else:
                pet.set_mood("happy", 3.0)
                pet.wave_until = time.monotonic() + 1.8
                if self.bubble_sync and full_text:
                    pet.say(_bubble_snippet(full_text), 5.5)
        return False

    def _run_api(self, text, files, ai_lbl, snapshot):
        content = _build_api_content(text, files)
        self.history.append({"role": "user", "content": content})
        payload = {
            "model": self.model,
            "max_tokens": 2048,
            "system": "\n\n".join(p for p in (self.persona, widget_context.task_instruction(), snapshot) if p),
            "messages": self.history[-16:],
            "stream": True,
        }
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": self._api_key(),
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )
        chunks = []
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str or data_str == "[DONE]":
                        continue
                    try:
                        ev = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    if ev.get("type") == "content_block_delta":
                        delta = ev.get("delta", {})
                        if delta.get("type") == "text_delta":
                            chunks.append(delta.get("text", ""))
                            joined = "".join(chunks)
                            GLib.idle_add(ai_lbl.set_text, joined)
                            GLib.idle_add(self._scroll_bottom)
            reply = "".join(chunks).strip() or "(Tidak ada balasan)"
            self.history.append({"role": "assistant", "content": reply})
            GLib.idle_add(self._finish, ai_lbl, reply, None)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:300]
            self.history.pop()
            GLib.idle_add(self._finish, ai_lbl, "", f"Error API ({exc.code}): {body}")
        except Exception as exc:
            self.history.pop()
            GLib.idle_add(self._finish, ai_lbl, "", f"Gagal menghubungi Claude API: {exc}")

    def _run_cli(self, text, files, ai_lbl, snapshot):
        claude_bin = _find_claude_cli()
        if not claude_bin:
            GLib.idle_add(
                self._finish, ai_lbl, "",
                "Claude Code CLI ('claude') belum terpasang. Install dengan:\nnpm install -g @anthropic-ai/claude-code\natau ganti ke mode Anthropic API Key di pengaturan.",
            )
            return
        try:
            sandbox = _sandbox_cwd()
            # Lampiran disalin ke sandbox: CLI hanya boleh membaca di dalam folder kerjanya.
            with tempfile.TemporaryDirectory(prefix="lampiran-", dir=sandbox) as att_dir:
                copies = []
                for n, path in enumerate(p for p in files if _is_safe_user_path(p)):
                    dest = os.path.join(att_dir, f"{n}-{os.path.basename(path)}")
                    shutil.copyfile(path, dest)
                    copies.append(dest)
                parts = [snapshot] if snapshot else []
                if copies:
                    parts.append("Pengguna melampirkan file berikut (baca dengan tool Read):\n"
                                 + "\n".join(f"- {p}" for p in copies))
                if text:
                    parts.append("Pesan pengguna:\n" + text)
                cmd = [
                    claude_bin, "-p",
                    "--output-format", "text",
                    "--append-system-prompt", f"{self.persona}\n\n{widget_context.task_instruction()}",
                    "--tools", "Read" if copies else "",   # tanpa Bash/Write/Edit/Web
                    "--strict-mcp-config",                 # tanpa server MCP
                    "--setting-sources", "",               # abaikan izin & hook milik pengguna
                    "--permission-mode", "default",
                ]
                if self.cli_started:
                    cmd.append("--continue")
                env = os.environ.copy()
                bin_dir = os.path.dirname(claude_bin)
                if bin_dir and bin_dir not in env.get("PATH", "").split(os.pathsep):
                    env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
                # prompt lewat stdin: tidak terlihat di `ps` dan tidak bisa dibaca sebagai opsi
                proc = subprocess.run(cmd, input="\n\n".join(parts), cwd=sandbox, env=env,
                                      capture_output=True, text=True, timeout=120)
            if proc.returncode == 0:
                self.cli_started = True
                reply = (proc.stdout or "").strip() or "(Selesai tanpa output)"
                GLib.idle_add(self._finish, ai_lbl, reply, None)
            else:
                err = (proc.stderr or proc.stdout or "Unknown CLI error").strip()[:400]
                GLib.idle_add(self._finish, ai_lbl, "", f"Claude CLI error: {err}")
        except Exception as exc:
            GLib.idle_add(self._finish, ai_lbl, "", f"Gagal menjalankan Claude CLI: {exc}")
