"""Geser / ubah ukuran jendela tanpa bantuan window manager.

Di X11, GNOME menolak begin_move_drag untuk jendela bertipe DOCK/DESKTOP, jadi jendelanya
dipindahkan sendiri mengikuti kursor selama tombol kiri ditahan.
"""
import gi

gi.require_version("Gdk", "3.0")
from gi.repository import Gdk  # noqa: E402


class Drag:
    def __init__(self, window, handle, resize=False):
        self.window, self.resize, self.origin = window, resize, None
        handle.add_events(Gdk.EventMask.BUTTON1_MOTION_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK)
        handle.connect("motion-notify-event", self._motion)
        handle.connect("button-release-event", self._release)

    def start(self, e):
        a, b = self.window.get_size() if self.resize else self.window.get_position()
        self.origin = (e.x_root, e.y_root, a, b)

    def _motion(self, _w, e):
        if not self.origin:
            return False
        if not e.state & Gdk.ModifierType.BUTTON1_MASK:
            self.origin = None
            return False
        px, py, a, b = self.origin
        a, b = int(a + e.x_root - px), int(b + e.y_root - py)
        if self.resize:
            self.window.resize(max(1, a), max(1, b))   # batas minimum dijaga size_request
        else:
            self.window.move(a, b)
        return True

    def _release(self, *_):
        self.origin = None
        return False
