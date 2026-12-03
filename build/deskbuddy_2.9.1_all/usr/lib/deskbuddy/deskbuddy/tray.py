"""System tray icon native (DBus StatusNotifierItem) untuk Ubuntu AppIndicator / KDE SNI.

Mendaftarkan bus name org.kde.StatusNotifierItem-<pid>-1 lengkap dengan properti SNI standar
sehingga ikon Coolby muncul tajam di panel atas (tanpa ikon di dock).
"""
import os

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib, Gtk  # noqa: E402

try:
    gi.require_version("Dbusmenu", "0.4")
    from gi.repository import Dbusmenu  # noqa: E402
except (ValueError, ImportError):
    Dbusmenu = None

MENU_PATH = "/MenuBar"

SNI_XML = """
<node>
  <interface name="org.kde.StatusNotifierItem">
    <method name="ContextMenu">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="Activate">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="SecondaryActivate">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="Scroll">
      <arg name="delta" type="i" direction="in"/>
      <arg name="orientation" type="s" direction="in"/>
    </method>
    <signal name="NewTitle"/>
    <signal name="NewIcon"/>
    <signal name="NewAttentionIcon"/>
    <signal name="NewOverlayIcon"/>
    <signal name="NewToolTip"/>
    <signal name="NewStatus">
      <arg name="status" type="s"/>
    </signal>
    <property name="Category" type="s" access="read"/>
    <property name="Id" type="s" access="read"/>
    <property name="Title" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="WindowId" type="u" access="read"/>
    <property name="IconName" type="s" access="read"/>
    <property name="IconThemePath" type="s" access="read"/>
    <property name="IconPixmap" type="a(iiay)" access="read"/>
    <property name="OverlayIconName" type="s" access="read"/>
    <property name="OverlayIconPixmap" type="a(iiay)" access="read"/>
    <property name="AttentionIconName" type="s" access="read"/>
    <property name="AttentionIconPixmap" type="a(iiay)" access="read"/>
    <property name="ItemIsMenu" type="b" access="read"/>
    <property name="Menu" type="o" access="read"/>
    <property name="ToolTip" type="(sa(iiay)ss)" access="read"/>
  </interface>
</node>
"""


def _find_svg_path():
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "deskbuddy.svg"),
        os.path.join(os.path.dirname(here), "deskbuddy.svg"),
        "/usr/share/icons/hicolor/scalable/apps/deskbuddy.svg",
    ]
    return next((p for p in candidates if os.path.exists(p)), None)


def _load_icon_argb(size=24):
    """Render deskbuddy.svg menjadi piksel ARGB32 big-endian untuk StatusNotifierItem."""
    svg_path = _find_svg_path()
    if not svg_path:
        return []
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(svg_path, size, size, True)
        if not pb.get_has_alpha():
            pb = pb.add_alpha(False, 0, 0, 0)
        w, h = pb.get_width(), pb.get_height()
        rowstride = pb.get_rowstride()
        raw = pb.get_pixels()
        out = bytearray(w * h * 4)
        idx = 0
        for y in range(h):
            off = y * rowstride
            for _x in range(w):
                r, g, b, a = raw[off], raw[off + 1], raw[off + 2], raw[off + 3]
                out[idx] = a
                out[idx + 1] = r
                out[idx + 2] = g
                out[idx + 3] = b
                off += 4
                idx += 4
        return [(w, h, bytes(out))]
    except Exception:
        return []


class TrayIcon:
    """Ikon system tray Coolby berbasis org.kde.StatusNotifierItem."""

    def __init__(self, app):
        self.app = app
        self.bus = None
        self.reg_id = 0
        self.name_owner_id = 0
        self.bus_name = f"org.kde.StatusNotifierItem-{os.getpid()}-1"
        svg = _find_svg_path()
        self.icon_dir = os.path.dirname(svg) if svg else ""
        self.pixmaps = _load_icon_argb(24)
        self.menu_server = None
        self._menu_sig = None
        if Dbusmenu:
            self.menu_server = Dbusmenu.Server.new(MENU_PATH)
            self._refresh_menu()
            GLib.timeout_add_seconds(2, self._refresh_menu)   # samakan tanda centang
        self._register()

    def _register(self):
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            node = Gio.DBusNodeInfo.new_for_xml(SNI_XML)
            self.reg_id = self.bus.register_object(
                "/StatusNotifierItem",
                node.interfaces[0],
                self._on_method,
                self._on_get_prop,
                None,
            )
            self.name_owner_id = Gio.bus_own_name_on_connection(
                self.bus,
                self.bus_name,
                Gio.BusNameOwnerFlags.NONE,
                self._on_name_acquired,
                None,
            )
        except Exception:
            self.bus = None

    def _on_name_acquired(self, conn, name):
        try:
            conn.call(
                "org.kde.StatusNotifierWatcher",
                "/StatusNotifierWatcher",
                "org.kde.StatusNotifierWatcher",
                "RegisterStatusNotifierItem",
                GLib.Variant("(s)", (name,)),
                None,
                Gio.DBusCallFlags.NONE,
                -1,
                None,
                None,
            )
        except Exception:
            pass

    def _on_get_prop(self, _conn, _sender, _path, _iface, prop):
        if prop == "Category":
            return GLib.Variant("s", "ApplicationStatus")
        if prop == "Id":
            return GLib.Variant("s", "coolby")
        if prop == "Title":
            return GLib.Variant("s", "Coolby")
        if prop == "Status":
            return GLib.Variant("s", "Active")
        if prop == "WindowId":
            return GLib.Variant("u", 0)
        if prop == "IconName":
            return GLib.Variant("s", "deskbuddy")
        if prop == "IconThemePath":
            return GLib.Variant("s", self.icon_dir)
        if prop == "IconPixmap":
            return GLib.Variant("a(iiay)", self.pixmaps)
        if prop in ("OverlayIconName", "AttentionIconName"):
            return GLib.Variant("s", "")
        if prop in ("OverlayIconPixmap", "AttentionIconPixmap"):
            return GLib.Variant("a(iiay)", [])
        if prop == "ItemIsMenu":
            return GLib.Variant("b", self.menu_server is not None)
        if prop == "Menu":
            return GLib.Variant("o", MENU_PATH if self.menu_server else "/NO_DBUSMENU")
        if prop == "ToolTip":
            return GLib.Variant("(sa(iiay)ss)", ("deskbuddy", [], "Coolby", "Desktop Companion & Overlay"))
        return None

    def _on_method(self, _conn, _sender, _path, _iface, method, _params, invocation):
        invocation.return_value(None)
        if self.menu_server:
            # menu dibuka oleh panel lewat dbusmenu; klik tengah / dobel klik memanggil coolby
            if method in ("Activate", "SecondaryActivate"):
                GLib.idle_add(lambda: self.app.summon_coolby() and False)
        elif method in ("Activate", "ContextMenu", "SecondaryActivate"):
            GLib.idle_add(self._popup_menu)

    def _menu_spec(self):
        """Daftar (label, callback, centang, anak); label None = garis pemisah."""
        menu = []

        def item(label, cb, check=None, parent=None, children=None):
            (menu if parent is None else parent).append((label, cb, check, children))

        def sep(parent=None):
            item(None, None, parent=parent)

        # Akses cepat Coolby Chat & Game
        item("Coolby Chat", self.app.open_claude_chat)
        item("Main Tic-Tac-Toe", self.app.open_tictactoe)

        # Buka Aplikasi cepat
        from .launcher import QUICK_APPS, launch_app
        appm = []
        for key, label, _ic, _col, _cmds in QUICK_APPS:
            item(label, lambda k=key: launch_app(k, pet=self.app.pet), parent=appm)
        sep(parent=appm)
        item("Panggil Coolby (Ctrl+Shift+Q)", self.app.summon_coolby, parent=appm)
        item("Buka Aplikasi", None, children=appm)

        item("Widget ke depan", self.app.toggle_front, check=self.app.widgets_front)

        # Widget Desktop
        wm = []
        for key, label in self.app.WIDGET_LABELS:
            item(label, lambda k=key: self.app.toggle_widget(k),
                 check=self.app.widget_visible(key), parent=wm)
        sep(parent=wm)
        item("Sticky note baru", self.app.stickies.new, parent=wm)
        item("Mode Transparan Penuh (Pure Overlay)", self.app.toggle_pure_overlay,
             check=self.app.pure_overlay, parent=wm)
        item("Atur ulang posisi widget", self.app.reset_widget_positions, parent=wm)
        item("Widget Desktop", None, children=wm)

        # Ukuran Coolby
        from .pet import LAYER_LABELS, SCENE_NAMES, SIZE_LABELS, WEATHER_LABELS
        szm = []
        for key, label in SIZE_LABELS:
            item(label, lambda k=key: self.app.pet.set_pet_size(k),
                 check=(self.app.pet.size_key == key), parent=szm)
        item("Ukuran coolby", None, children=szm)

        # Tampilan Layer Coolby
        lym = []
        for key, label in LAYER_LABELS:
            item(label, lambda k=key: self.app.pet.set_layer_mode(k),
                 check=(self.app.pet.layer_mode == key), parent=lym)
        item("Tampilan Layer", None, children=lym)

        # Cuaca & Lokasi
        wtm = []
        for key, label in WEATHER_LABELS:
            item(label, lambda k=key: self.app.set_weather(k),
                 check=(self.app.weather_state == key), parent=wtm)
        sep(parent=wtm)
        item("Ganti Lokasi Kota...", self.app.choose_weather_city, parent=wtm)
        item("Deteksi Lokasi Otomatis", self.app.auto_detect_weather, parent=wtm)
        item("Cuaca", None, children=wtm)

        # Aktivitas Coolby
        acm = []
        for key, label in SCENE_NAMES.items():
            item(label, lambda k=key: self.app.pet.pick_scene(k),
                 check=(self.app.pet.scene == key), parent=acm)
        item("Aktivitas coolby", None, children=acm)

        sep()
        item("Tampilkan / Sembunyikan Coolby",
             lambda: self.app.pet.hide() if self.app.pet.get_visible() else self.app.pet.show_all(),
             check=self.app.pet.get_visible())
        item("Jalankan otomatis saat login", self.app.toggle_autostart, check=self.app.autostart_on())
        item("Keluar", self.app.quit_app)

        return menu

    # ---------- jalur dbusmenu (GNOME AppIndicator, KDE)
    def _refresh_menu(self):
        spec = self._menu_spec()

        def signature(items):
            return tuple((label, check, signature(kids or [])) for label, _cb, check, kids in items)

        sig = signature(spec)
        if sig != self._menu_sig:
            self._menu_sig = sig
            root = Dbusmenu.Menuitem.new()
            self._fill_dbusmenu(root, spec)
            self.menu_server.set_root(root)
        return True

    def _fill_dbusmenu(self, parent, spec):
        for label, cb, check, kids in spec:
            mi = Dbusmenu.Menuitem.new()
            if label is None:
                mi.property_set("type", "separator")
            else:
                mi.property_set("label", label.replace("_", "__"))
            if check is not None:
                mi.property_set("toggle-type", "checkmark")
                mi.property_set_int("toggle-state", int(bool(check)))
            if cb:
                mi.connect("item-activated", lambda _i, _t, f=cb: GLib.idle_add(self._run_item, f))
            if kids:
                mi.property_set("children-display", "submenu")
                self._fill_dbusmenu(mi, kids)
            parent.child_append(mi)

    def _run_item(self, cb):
        cb()
        self._refresh_menu()
        return False

    # ---------- cadangan: popup GTK bila dbusmenu tidak tersedia
    def _popup_menu(self):
        def build(spec):
            menu = Gtk.Menu()
            for label, cb, check, kids in spec:
                if label is None:
                    mi = Gtk.SeparatorMenuItem()
                elif check is None:
                    mi = Gtk.MenuItem(label=label)
                else:
                    mi = Gtk.CheckMenuItem(label=label)
                    mi.set_active(check)
                if cb:
                    mi.connect("activate", lambda _i, f=cb: f())
                if kids:
                    mi.set_submenu(build(kids))
                menu.append(mi)
            return menu

        self._menu = build(self._menu_spec())
        self._menu.show_all()
        self._menu.popup_at_pointer(None)
        return False
