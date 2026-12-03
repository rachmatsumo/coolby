"""Penyimpanan data: config, sticky, todo, dan lokasi folder jurnal."""
import datetime
import json
import os
import re
import tempfile
import threading

APP = "deskbuddy"
_LOCK = threading.RLock()
DATA_DIR = os.path.join(
    os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), APP
)


def _path(name):
    os.makedirs(DATA_DIR, mode=0o700, exist_ok=True)
    try:
        os.chmod(DATA_DIR, 0o700)
    except OSError:
        pass
    return os.path.join(DATA_DIR, name)


def exists(name):
    return os.path.exists(_path(name))


def load_json(name, default):
    try:
        with open(_path(name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(name, data):
    p = _path(name)
    with _LOCK:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), suffix=".tmp")   # mode 0600
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, p)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)


def get_config(key, default=None):
    return load_json("config.json", {}).get(key, default)


def set_config(key, value):
    with _LOCK:
        cfg = load_json("config.json", {})
        cfg[key] = value
        save_json("config.json", cfg)


def journal_root():
    path = get_config("journal_dir") or os.path.expanduser("~/Jurnal")
    os.makedirs(path, exist_ok=True)
    return path


def safe_name(s):
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "-", s).strip().strip(".")
    return s[:80]


HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
    "Agustus", "September", "Oktober", "November", "Desember",
]


def format_date(d):
    return f"{HARI[d.weekday()]}, {d.day} {BULAN[d.month - 1]} {d.year}"


class TodoStore:
    """To-do per tanggal. Struktur: {"2026-11-28": [{"text": ..., "done": bool}]}"""

    def __init__(self):
        self.data = load_json("todos.json", {})
        self.listeners = []

    @staticmethod
    def key(d):
        return d.isoformat()

    def items(self, d):
        return self.data.get(self.key(d), [])

    def _commit(self):
        self.data = {k: v for k, v in self.data.items() if v}
        save_json("todos.json", self.data)
        for cb in list(self.listeners):
            cb()

    def add(self, d, text):
        self.data.setdefault(self.key(d), []).append({"text": text, "done": False})
        self._commit()

    def toggle(self, d, idx):
        items = self.items(d)
        if 0 <= idx < len(items):
            items[idx]["done"] = not items[idx]["done"]
            self._commit()

    def remove(self, d, idx):
        items = self.items(d)
        if 0 <= idx < len(items):
            del items[idx]
            self._commit()

    def pending(self, d):
        return sum(1 for t in self.items(d) if not t["done"])

    def days_with_items(self, year, month):
        out = []
        for k in self.data:
            try:
                d = datetime.date.fromisoformat(k)
            except ValueError:
                continue
            if d.year == year and d.month == month:
                out.append(d)
        return out
