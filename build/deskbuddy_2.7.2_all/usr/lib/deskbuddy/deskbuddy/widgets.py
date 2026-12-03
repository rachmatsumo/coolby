"""Dialog kecil yang dipakai bersama."""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402


def focus_on_click(widget):
    """Jendela DOCK tidak otomatis mendapat fokus keyboard di X11: minta saat kotak ketik diklik."""
    def on_press(w, e):
        top = w.get_toplevel()
        if not top.is_active():
            top.present_with_time(e.time)
            w.grab_focus()
        return False

    widget.connect("button-press-event", on_press)


def ask_text(parent, title, label, default=""):
    d = Gtk.Dialog(title=title, transient_for=parent, modal=True)
    d.set_skip_taskbar_hint(True)
    d.add_buttons("Batal", Gtk.ResponseType.CANCEL, "OK", Gtk.ResponseType.OK)
    d.set_default_response(Gtk.ResponseType.OK)
    box = d.get_content_area()
    box.set_spacing(8)
    box.set_border_width(12)
    box.add(Gtk.Label(label=label, xalign=0))
    entry = Gtk.Entry(text=default, activates_default=True)
    entry.set_width_chars(32)
    box.add(entry)
    box.show_all()
    resp = d.run()
    text = entry.get_text().strip()
    d.destroy()
    return text if resp == Gtk.ResponseType.OK and text else None


def confirm(parent, message, detail=None):
    d = Gtk.MessageDialog(
        transient_for=parent,
        modal=True,
        message_type=Gtk.MessageType.QUESTION,
        buttons=Gtk.ButtonsType.NONE,
        text=message,
    )
    if detail:
        d.format_secondary_text(detail)
    d.set_skip_taskbar_hint(True)
    d.add_buttons("Batal", Gtk.ResponseType.CANCEL, "Ya, hapus", Gtk.ResponseType.OK)
    resp = d.run()
    d.destroy()
    return resp == Gtk.ResponseType.OK


def info(parent, message):
    d = Gtk.MessageDialog(
        transient_for=parent,
        modal=True,
        message_type=Gtk.MessageType.INFO,
        buttons=Gtk.ButtonsType.OK,
        text=message,
    )
    d.set_skip_taskbar_hint(True)
    d.run()
    d.destroy()
