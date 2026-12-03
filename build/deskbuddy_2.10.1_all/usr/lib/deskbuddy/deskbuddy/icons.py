"""Sistem ikon vektor kustom (stroke 1.8px, gaya geometris terpadu) tanpa emoji/emotikon.

Warna dapat mengikuti teks tema atau diberi aksen warna design-system secara eksplisit.
"""
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk  # noqa: E402

# Token warna design system Coolby
TOKENS = {
    "mint": "#34d399",
    "cyan": "#22d3ee",
    "violet": "#a78bfa",
    "amber": "#fbbf24",
    "rose": "#fb7185",
    "sky": "#38bdf8",
    "text": "#f1f5f9",
    "muted": "#94a3b8",
}

ICONS = {
    # Navigasi & Aksi Dasar
    "book": '<path d="M12 6.5C10 5 7 4.5 3.5 5v13.5C7 18 10 18.5 12 20c2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5Z"/><path d="M12 6.5V20"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4M9 15l2 2 4-4"/>',
    "sticky": '<path d="M5 4h14a1 1 0 0 1 1 1v9l-6 6H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1Z"/><path d="M14 20v-5a1 1 0 0 1 1-1h5M12 7.5v5M9.5 10h5"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "pencil": '<path d="M4 20v-3.5L16 4.5a1.8 1.8 0 0 1 2.5 0l1 1a1.8 1.8 0 0 1 0 2.5L7.5 20Z"/><path d="M14 7l3 3"/>',
    "trash": '<path d="M4 7h16M9 7V4.5h6V7M6 7l1 13h10l1-13M10 11v5M14 11v5"/>',
    "drop": '<path d="M12 3.5S5.5 10.5 5.5 14.5a6.5 6.5 0 0 0 13 0C18.5 10.5 12 3.5 12 3.5Z"/>',
    "pin": '<path d="M9 4h6l-1 6 3 3H7l3-3-1-6ZM12 13v7"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    "prev": '<path d="M14.5 5.5L8 12l6.5 6.5"/>',
    "next": '<path d="M9.5 5.5L16 12l-6.5 6.5"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "folder": '<path d="M3.5 7A1.5 1.5 0 0 1 5 5.5h4.5l2 2.5H19A1.5 1.5 0 0 1 20.5 9.5v8A1.5 1.5 0 0 1 19 19H5a1.5 1.5 0 0 1-1.5-1.5Z"/>',
    "list": '<path d="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01"/>',
    "bookmark": '<path d="M7 4h10v16l-5-4-5 4Z"/>',
    # Ikon Widget Overlay Sistem
    "activity": '<path d="M3 12h4l2.5-7 5 14 2.5-7h4"/>',
    "cpu": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx="0.8"/><path d="M9 2.5V6M15 2.5V6M9 18v3.5M15 18v3.5M2.5 9H6M2.5 15H6M18 9h3.5M18 15h3.5"/>',
    "timer": '<circle cx="12" cy="13" r="7.5"/><path d="M12 9v4l2.8 1.8M9.5 3h5M12 3v2.5"/>',
    "stopwatch": '<circle cx="12" cy="13.5" r="7.5"/><path d="M12 13.5l3-3M9.5 3h5M12 3v3M18.5 7.5l1.5-1.5"/>',
    "map_pin": '<path d="M12 21s-6.5-5.8-6.5-11a6.5 6.5 0 0 1 13 0c0 5.2-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.2"/>',
    "sun_cloud": '<path d="M12 3.5V5M6.3 5.8l1 1M17.7 5.8l-1 1M4.5 11H6"/><path d="M8.5 11a3.5 3.5 0 0 1 6.6-1.5"/><path d="M8 19h9a3.5 3.5 0 0 0 .5-6.95A4.8 4.8 0 0 0 8.2 11a3.5 3.5 0 0 0-.2 8Z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 3v2.5M12 18.5V21M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M3 12h2.5M18.5 12H21M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/>',
    "rain": '<path d="M7 15h10a3.5 3.5 0 0 0 .5-6.95A4.8 4.8 0 0 0 8.2 7a3.5 3.5 0 0 0-1.2 8Z"/><path d="M8.5 18.5l-1 2.5M12.5 18.5l-1 2.5M16.5 18.5l-1 2.5"/>',
    "chevron_right": '<path d="M9.5 6.5L15 12l-5.5 5.5"/>',
    "chevron_left": '<path d="M14.5 6.5L9 12l5.5 5.5"/>',
    # Ikon Quick App Launcher
    "app_antigravity": '<path d="M12 3L4.5 20h3.6l1.7-4h4.4l1.7 4h3.6L12 3Z"/><path d="M10.7 13l1.3-3.5 1.3 3.5h-2.6Z"/>',
    "app_vscode": '<path d="M8 7l-4.5 5L8 17M16 7l4.5 5L16 17M13.5 5.5l-3 13"/>',
    "app_chrome": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.2"/><path d="M12 8.8h7.8M9.2 13.6L5.3 6.8M14.8 13.6L11 20.3"/>',
    "app_calc": '<rect x="5" y="3.5" width="14" height="17" rx="2.5"/><rect x="8" y="6.5" width="8" height="3.2" rx="0.8"/><path d="M8.5 13h.01M12 13h.01M15.5 13h.01M8.5 16.5h.01M12 16.5h.01M15.5 16.5h.01"/>',
    "app_wps": '<rect x="4.5" y="3.5" width="15" height="17" rx="2.5"/><path d="M7.5 9l1.8 6.5L12 11l2.7 4.5L16.5 9"/>',
    "apps": '<rect x="3.5" y="3.5" width="4.5" height="4.5" rx="1"/><rect x="9.75" y="3.5" width="4.5" height="4.5" rx="1"/><rect x="16" y="3.5" width="4.5" height="4.5" rx="1"/><rect x="3.5" y="9.75" width="4.5" height="4.5" rx="1"/><rect x="9.75" y="9.75" width="4.5" height="4.5" rx="1"/><rect x="16" y="9.75" width="4.5" height="4.5" rx="1"/><rect x="3.5" y="16" width="4.5" height="4.5" rx="1"/><rect x="9.75" y="16" width="4.5" height="4.5" rx="1"/><rect x="16" y="16" width="4.5" height="4.5" rx="1"/>',
    # Ikon Claude Chat & Lampiran
    "chat": '<path d="M20 11.5a7.5 7.5 0 0 1-11.2 6.5L4 19.5l1.5-4.3A7.5 7.5 0 1 1 20 11.5Z"/><path d="M9 11.5h.01M12 11.5h.01M15 11.5h.01"/>',
    "paperclip": '<path d="M20.5 11.2l-8.4 8.4a5 5 0 0 1-7.1-7.1l9.2-9.2a3.3 3.3 0 0 1 4.7 4.7l-9.2 9.2a1.7 1.7 0 0 1-2.4-2.4l8.4-8.4"/>',
    "send": '<path d="M21 3L10 14"/><path d="M21 3l-6.5 18-4.5-7-7-4.5L21 3Z"/>',
    "file": '<path d="M14 3.5H7A1.5 1.5 0 0 0 5.5 5v14A1.5 1.5 0 0 0 7 20.5h10a1.5 1.5 0 0 0 1.5-1.5V8L14 3.5Z"/><path d="M14 3.5V8h4.5"/>',
    "image": '<rect x="3.5" y="4.5" width="17" height="15" rx="2.2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="M20.5 15.5l-4.5-4.5-6 6-2.5-2.5-4 4"/>',
    "gamepad": '<path d="M6.5 8h11a4 4 0 0 1 3.9 4.8l-.8 3.6a2.3 2.3 0 0 1-3.8 1.2L14.8 16H9.2l-2 1.6a2.3 2.3 0 0 1-3.8-1.2l-.8-3.6A4 4 0 0 1 6.5 8Z"/><path d="M7 12h3M8.5 10.5v3M15.5 11.2h.01M17.2 12.8h.01"/>',
    "music": '<path d="M9 18V6.5l11-2V16"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
    "disc": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="2.5"/><path d="M12 3.5a8.5 8.5 0 0 1 6 2.5"/>',
    "play": '<polygon points="7,5 19,12 7,19" fill="currentColor" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/>',
    "pause": '<rect x="6.5" y="5" width="3.8" height="14" rx="1" fill="currentColor" stroke="none"/><rect x="13.7" y="5" width="3.8" height="14" rx="1" fill="currentColor" stroke="none"/>',
    "reset": '<path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3L4.5 9"/><path d="M4.5 4.5V9H9"/>',
    "skip_prev": '<polygon points="18,6 10,12 18,18" fill="currentColor" stroke="currentColor" stroke-width="1.2"/><path d="M6.5 6v12"/>',
    "skip_next": '<polygon points="6,6 14,12 6,18" fill="currentColor" stroke="currentColor" stroke-width="1.2"/><path d="M17.5 6v12"/>',
    "grid": '<rect x="3.5" y="3.5" width="7" height="7" rx="1.8"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.8"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.8"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.8"/>',
    "bot": '<rect x="4.5" y="7" width="15" height="12" rx="4"/><path d="M12 3.5V7M9 12.5v1M15 12.5v1M9.5 16c.8.8 4.2.8 5 0"/><circle cx="12" cy="3" r="1"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M12 3v2.2M12 18.8V21M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M3 12h2.2M18.8 12H21M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6"/>',
    "layers": '<path d="M12 3.5L3.5 8 12 12.5 20.5 8 12 3.5Z"/><path d="M3.5 12.5L12 17l8.5-4.5"/><path d="M3.5 17L12 21.5 20.5 17"/>',
}

_cache = {}


def _hex(rgba):
    return "#%02x%02x%02x" % (round(rgba.red * 255), round(rgba.green * 255), round(rgba.blue * 255))


def make_surface(name, size, color, scale=1):
    key = (name, size, color, scale)
    if key in _cache:
        return _cache[key]
    px = size * scale
    body = ICONS[name].replace("currentColor", color)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        f"{body}</svg>"
    )
    surf = None
    try:
        loader = GdkPixbuf.PixbufLoader.new_with_mime_type("image/svg+xml")
        loader.write(svg.encode())
        loader.close()
        surf = Gdk.cairo_surface_create_from_pixbuf(loader.get_pixbuf(), scale, None)
    except GLib.Error:
        surf = None
    _cache[key] = surf
    return surf


class Icon(Gtk.Image):
    """Gambar ikon vektor kustom yang mengikuti warna teks widget atau warna aksen token."""

    def __init__(self, name, size=18, color=None):
        super().__init__()
        self.name = name
        self.size = size
        self.fixed_color = TOKENS.get(color, color) if color else None
        self._color = None
        self.set_size_request(size, size)
        self.connect("style-updated", lambda *_: self._refresh())
        self.connect("realize", lambda *_: self._refresh())

    def set_icon(self, name, color=None):
        self.name = name
        if color is not None:
            self.fixed_color = TOKENS.get(color, color)
        self._color = None
        self._refresh()

    def _refresh(self):
        if self.fixed_color:
            color = self.fixed_color
        else:
            ctx = self.get_style_context()
            color = _hex(ctx.get_color(Gtk.StateFlags.NORMAL))
        if color == self._color:
            return
        self._color = color
        surf = make_surface(self.name, self.size, color, self.get_scale_factor())
        if surf is not None:
            self.set_from_surface(surf)


def icon_button(name, tooltip, cb, size=18, flat=True, color=None):
    b = Gtk.Button()
    b.add(Icon(name, size, color=color))
    b.set_tooltip_text(tooltip)
    b.set_can_focus(False)
    if flat:
        b.set_relief(Gtk.ReliefStyle.NONE)
    b.connect("clicked", lambda _b: cb())
    return b


def icon_label(name, text, size=16, spacing=6, color=None):
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing)
    box.pack_start(Icon(name, size, color=color), False, False, 0)
    box.pack_start(Gtk.Label(label=text), False, False, 0)
    box.show_all()
    return box
