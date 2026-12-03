"""Renderer vektor Cairo untuk Coolby (floating chibi companion robot — eye-only, tanpa mulut & tanpa kaki).

Koordinat lokal: robot di kotak 200 x 260, garis lantai di y=252.
Desain: cangkang keramik putih mengilap, visor obsidian dengan status bar mint,
ekspresi penuh lewat mata LED, inti dada cincin neon mint, aksen amber di telinga/antena/bawah,
dan cincin hover neon mint melayang di bawah badan.
"""
import math
import textwrap

import cairo

# Palet Design System Coolby
WHITE = (0.98, 0.99, 1.0)
SHELL_TOP = (1.0, 1.0, 1.0)
SHELL_MID = (0.93, 0.95, 0.98)
SHELL_SHADE = (0.76, 0.81, 0.88)
SHELL_DEEP = (0.58, 0.64, 0.74)
RIM = (0.44, 0.50, 0.60)
JOINT = (0.16, 0.20, 0.27)
JOINT_HI = (0.28, 0.34, 0.44)
DARKG = (0.38, 0.43, 0.51)
DEEP = (0.18, 0.22, 0.29)

VISOR_TOP = (0.08, 0.12, 0.18)
VISOR_BOT = (0.02, 0.04, 0.07)
LED = (0.16, 0.96, 0.62)        # Luminous Emerald Mint
LED_BRIGHT = (0.65, 1.0, 0.84)
CYAN = (0.13, 0.83, 0.93)
AMBER = (0.98, 0.60, 0.12)      # Warm Glossy Amber-Orange
AMBER_LIGHT = (1.0, 0.90, 0.48)
AMBER_DEEP = (0.86, 0.42, 0.06)
SAND = (0.91, 0.80, 0.62)
SAND_D = (0.80, 0.68, 0.49)


def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def vgrad(y0, y1, a, b, al=1.0):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, *a, al)
    g.add_color_stop_rgba(1, *b, al)
    return g


def fill_stroke(cr, fill, stroke, w=1.5):
    if isinstance(fill, tuple):
        if len(fill) == 4:
            cr.set_source_rgba(*fill)
        else:
            cr.set_source_rgb(*fill)
    else:
        cr.set_source(fill)
    cr.fill_preserve()
    if len(stroke) == 4:
        cr.set_source_rgba(*stroke)
    else:
        cr.set_source_rgb(*stroke)
    cr.set_line_width(w)
    cr.stroke()


def _ceramic(cx, cy, r):
    g = cairo.RadialGradient(cx - r * 0.30, cy - r * 0.42, r * 0.08, cx, cy, r * 1.18)
    g.add_color_stop_rgb(0.0, *SHELL_TOP)
    g.add_color_stop_rgb(0.45, *SHELL_MID)
    g.add_color_stop_rgb(0.80, *SHELL_SHADE)
    g.add_color_stop_rgb(1.0, *SHELL_DEEP)
    return g


def _spec(cr, x, y, w, h, a=0.85, rot=-0.45):
    cr.save()
    cr.translate(x, y)
    cr.rotate(rot)
    cr.scale(w, h)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    g.add_color_stop_rgba(0, 1, 1, 1, a)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    cr.set_source(g)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.fill()
    cr.restore()


def note(cr, x, y, s=1.0, al=1.0):
    """Not balok vektor minimalis warna mint."""
    cr.save()
    cr.translate(x, y)
    cr.scale(s, s)
    cr.set_source_rgba(*LED, al)
    cr.save()
    cr.rotate(-0.35)
    cr.scale(1.25, 0.88)
    cr.arc(0, 0, 4.5, 0, 2 * math.pi)
    cr.restore()
    cr.fill()
    cr.set_line_width(2.0)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(4.6, -1)
    cr.line_to(4.6, -18)
    cr.curve_to(8.5, -16, 12, -13, 10, -8)
    cr.stroke()
    cr.restore()


def shadow(cr, cx=100, y=252, rx=40, alpha=0.22):
    cr.save()
    cr.translate(cx, y)
    cr.scale(1, 0.22)
    g = cairo.RadialGradient(0, 0, 2, 0, 0, rx)
    g.add_color_stop_rgba(0, 0.02, 0.04, 0.08, alpha)
    g.add_color_stop_rgba(0.65, 0.02, 0.04, 0.08, alpha * 0.45)
    g.add_color_stop_rgba(1, 0.02, 0.04, 0.08, 0)
    cr.set_source(g)
    cr.arc(0, 0, rx, 0, 2 * math.pi)
    cr.fill()
    cr.restore()


def _hover_ring(cr, t, cy=232):
    """Cincin hover neon mint bercahaya melayang di bawah badan Coolby."""
    pulse = 0.78 + 0.22 * math.sin(t * 4.2)
    rx = 26 + math.sin(t * 2.6) * 1.5

    cr.save()
    cr.translate(100, cy)
    cr.scale(1.0, 0.24)

    # Aura cahaya emerald melebar lembut
    g = cairo.RadialGradient(0, 0, 4, 0, 0, rx * 1.75)
    g.add_color_stop_rgba(0, *LED, 0.42 * pulse)
    g.add_color_stop_rgba(0.55, *LED, 0.22 * pulse)
    g.add_color_stop_rgba(1, *LED, 0.0)
    cr.set_source(g)
    cr.arc(0, 0, rx * 1.75, 0, 2 * math.pi)
    cr.fill()

    # Halo luar cincin
    cr.new_sub_path()
    cr.set_source_rgba(*LED, 0.35 * pulse)
    cr.set_line_width(9.0)
    cr.arc(0, 0, rx, 0, 2 * math.pi)
    cr.stroke()

    # Cincin neon utama yang tajam
    cr.new_sub_path()
    cr.set_source_rgba(*LED_BRIGHT, 0.95 * pulse)
    cr.set_line_width(3.4)
    cr.arc(0, 0, rx, 0, 2 * math.pi)
    cr.stroke()

    cr.restore()


def _torso_path(cr):
    """Bentuk badan pod bulat halus tanpa kaki (meruncing lembut ke dasar oval)."""
    cr.new_path()
    cr.move_to(71, 156)
    cr.curve_to(65, 162, 64, 178, 67, 193)
    cr.curve_to(71, 209, 84, 217, 100, 217)
    cr.curve_to(116, 217, 129, 209, 133, 193)
    cr.curve_to(136, 178, 135, 162, 129, 156)
    cr.curve_to(119, 152, 81, 152, 71, 156)
    cr.close_path()


# ------------------------------------------------------------------ Coolby
def sumbot(cr, t=0.0, dy=0, sit=0, eyes="normal", mouth="none", headphones=False,
           glasses=False, tilt=0.0, arm_l=0.06, arm_r=-0.06, antenna="up", look=(0, 0),
           cup=None, blanket=False, breathe=True, walk=None, flash=False, arms=1.0,
           lean=0.0, pad=False, sx=1.0, sy=1.0, wave=0.0, blush=False, umbrella=False,
           cool=0.0, talking=False, visor_cb=None):
    """Gambar Coolby versi floating pod (tanpa mulut, tanpa kaki, ekspresi murni dari mata)."""
    lx, ly = look
    bob = math.sin(t * 2.5) * 3.0 if breathe else 0.0

    # Cincin hover tetap melayang sedikit independen di bawah badan
    if pad:
        _hover_ring(cr, t, cy=234 + dy - bob * 0.25)

    cr.save()
    cr.translate(100, 205 + dy + bob)
    if lean:
        cr.rotate(lean)
    if sx != 1.0 or sy != 1.0:
        cr.scale(sx, sy)
    cr.translate(-100, -205)

    # ---------- Lengan chibi bulat pendek (digambar di atas body agar natural saat mengetik/pegang barang)
    def draw_arm(px, ang, side):
        cr.save()
        cr.translate(px, 170)
        cr.rotate(ang)
        # Bentuk lengan teardrop/oval bulat padat
        cr.new_path()
        cr.move_to(0, -4)
        cr.curve_to(side * 10, -4, side * 12, 14, side * 9, 27)
        cr.curve_to(side * 6, 36, side * -5, 36, side * -7, 25)
        cr.curve_to(side * -9, 13, side * -7, -4, 0, -4)
        cr.close_path()

        g = cairo.LinearGradient(side * -8, 0, side * 11, 18)
        g.add_color_stop_rgb(0.0, *SHELL_TOP)
        g.add_color_stop_rgb(0.55, *SHELL_MID)
        g.add_color_stop_rgb(1.0, *SHELL_DEEP)
        cr.set_source(g)
        cr.fill_preserve()
        cr.set_source_rgba(*RIM, 0.45)
        cr.set_line_width(1.1)
        cr.stroke()

        # Garis LED mint kecil menyala di pergelangan lengan
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_source_rgba(*LED, 0.40)
        cr.set_line_width(4.5)
        cr.move_to(side * -2, 21)
        cr.line_to(side * 6.5, 22.5)
        cr.stroke()
        cr.set_source_rgb(*LED_BRIGHT)
        cr.set_line_width(2.0)
        cr.move_to(side * -2, 21)
        cr.line_to(side * 6.5, 22.5)
        cr.stroke()

        cr.restore()
        return (px - math.sin(ang) * 26, 170 + math.cos(ang) * 26)

    idle_swing = math.sin(t * 2.5 + 0.6) * 0.06
    al = arm_l + idle_swing + (math.sin(t * 5.8) * 0.14 if headphones else 0)
    ar = arm_r - idle_swing - (math.sin(t * 5.8) * 0.14 if headphones else 0)
    if wave > 0.01:
        ar = -2.15 + math.sin(t * 14.0) * 0.34 * wave

    # Soket bahu gelap di belakang sisi badan
    for sx_p, side in ((61, -1), (139, 1)):
        cr.set_source_rgb(*JOINT)
        cr.arc(sx_p + side * -2, 172, 8.5, 0, 2 * math.pi)
        cr.fill()

    # ---------- Badan Floating Pod (bulat mulus tanpa kaki)
    _torso_path(cr)
    cr.set_source(_ceramic(100, 180, 42))
    cr.fill_preserve()
    cr.set_source_rgba(*RIM, 0.48)
    cr.set_line_width(1.2)
    cr.stroke()

    cr.save()
    _torso_path(cr)
    cr.clip()

    # Bayangan leher jatuh dari kepala ke atas dada
    ng = cairo.LinearGradient(0, 152, 0, 168)
    ng.add_color_stop_rgba(0, 0.10, 0.14, 0.22, 0.50)
    ng.add_color_stop_rgba(1, 0.10, 0.14, 0.22, 0.0)
    cr.set_source(ng)
    cr.rectangle(62, 150, 76, 18)
    cr.fill()

    # Pantulan cahaya mint lembut dari cincin hover di bawah
    if pad:
        bg = cairo.LinearGradient(0, 196, 0, 218)
        bg.add_color_stop_rgba(0, *LED, 0.0)
        bg.add_color_stop_rgba(1, *LED, 0.24)
        cr.set_source(bg)
        cr.rectangle(62, 196, 76, 22)
        cr.fill()

    # Garis LED mint melengkung di sisi kiri & kanan bawah badan
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for side in (-1, 1):
        cr.set_source_rgba(*LED, 0.35)
        cr.set_line_width(4.4)
        cr.move_to(100 + side * 34, 193)
        cr.curve_to(100 + side * 24, 195, 100 + side * 19, 201, 100 + side * 16, 210)
        cr.stroke()
        cr.set_source_rgb(*LED_BRIGHT)
        cr.set_line_width(1.9)
        cr.move_to(100 + side * 34, 193)
        cr.curve_to(100 + side * 24, 195, 100 + side * 19, 201, 100 + side * 16, 210)
        cr.stroke()

    # Pelat/cap bawah warna amber-oranye (seperti pada referensi!)
    rrect(cr, 88, 211, 24, 9, 4.5)
    cr.set_source_rgb(*JOINT)
    cr.fill()
    rrect(cr, 90, 212.5, 20, 6.5, 3.2)
    ag = cairo.LinearGradient(0, 212, 0, 219)
    ag.add_color_stop_rgb(0, *AMBER_LIGHT)
    ag.add_color_stop_rgb(0.45, *AMBER)
    ag.add_color_stop_rgb(1, *AMBER_DEEP)
    cr.set_source(ag)
    cr.fill()

    cr.restore()

    _spec(cr, 83, 168, 10, 5, 0.78)

    # Inti dada: cincin neon mint di dalam bezel gelap
    pulse = 0.72 + 0.28 * math.sin(t * 3.4)
    core_col = AMBER if flash else LED
    # Bezel luar metalik
    cr.set_source_rgba(*RIM, 0.38)
    cr.arc(100, 183, 13.5, 0, 2 * math.pi)
    cr.fill()
    cr.set_source_rgb(*JOINT)
    cr.arc(100, 183, 11.2, 0, 2 * math.pi)
    cr.fill()
    # Halo pendaran di dalam inti
    g = cairo.RadialGradient(100, 183, 2, 100, 183, 15)
    g.add_color_stop_rgba(0, *core_col, 0.55 * pulse)
    g.add_color_stop_rgba(1, *core_col, 0.0)
    cr.set_source(g)
    cr.arc(100, 183, 15, 0, 2 * math.pi)
    cr.fill()
    # Cincin neon mint berongga ('O')
    cr.new_sub_path()
    cr.set_source_rgba(*core_col, 0.45 * pulse)
    cr.set_line_width(5.6)
    cr.arc(100, 183, 6.4, 0, 2 * math.pi)
    cr.stroke()
    cr.new_sub_path()
    cr.set_source_rgb(*LED_BRIGHT if not flash else AMBER_LIGHT)
    cr.set_line_width(2.8)
    cr.arc(100, 183, 6.4, 0, 2 * math.pi)
    cr.stroke()

    # Kerah leher gelap
    rrect(cr, 82, 149, 36, 11, 5.5)
    cr.set_source_rgb(*JOINT)
    cr.fill()

    # Lengan digambar di atas body
    draw_arm(61, al, -1)
    hand = draw_arm(139, ar, 1)

    # Aksesori mug / selimut (untuk adegan duduk/tidur)
    if cup == "mug":
        hx, hy = hand
        rrect(cr, hx - 9, hy - 12, 18, 17, 4)
        fill_stroke(cr, WHITE, RIM, 1.3)
        cr.set_source_rgb(*RIM)
        cr.set_line_width(2.0)
        cr.arc(hx + 9, hy - 3.5, 4.2, -1.35, 1.35)
        cr.stroke()
        cr.set_source_rgb(*AMBER)
        cr.set_line_width(2.0)
        cr.arc(hx, hy - 3.5, 3.6, 0, 2 * math.pi)
        cr.stroke()

    if blanket:
        rrect(cr, 56, 178, 88, 42, 18)
        fill_stroke(cr, vgrad(178, 220, (0.26, 0.34, 0.50), (0.15, 0.21, 0.34)), (0.45, 0.55, 0.72, 0.45), 1.4)

    # ---------- Kepala Squircle Keramik Lebar
    head_tilt = tilt + lx * 0.06 + math.sin(t * 1.5) * 0.016
    cr.save()
    cr.translate(100, 150)
    cr.rotate(head_tilt)
    cr.translate(-100, -150)

    # Ear-pods samping: cincin metalik + bantalan amber-oranye mengilap
    for ex, side in ((43, -1), (157, 1)):
        rrect(cr, ex - 6, 100, 12, 28, 6)
        cr.set_source_rgb(*JOINT)
        cr.fill()
        rrect(cr, ex - 4.5 + side * 3.5, 103, 9, 22, 4.5)
        eg = cairo.LinearGradient(0, 103, 0, 125)
        eg.add_color_stop_rgb(0, *AMBER_LIGHT)
        eg.add_color_stop_rgb(0.45, *AMBER)
        eg.add_color_stop_rgb(1, *AMBER_DEEP)
        cr.set_source(eg)
        cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.55)
        cr.arc(ex + side * 3.5, 108, 1.8, 0, 2 * math.pi)
        cr.fill()

    # Dudukan pedestal antena di puncak kepala
    cr.save()
    cr.translate(100, 72)
    cr.scale(1.0, 0.34)
    cr.set_source_rgb(*JOINT)
    cr.arc(0, 0, 12, 0, 2 * math.pi)
    cr.fill()
    cr.set_source_rgb(*JOINT_HI)
    cr.arc(0, -3, 8, 0, 2 * math.pi)
    cr.fill()
    cr.restore()

    # Batang antena (mekar menjadi payung saat hujan!)
    cr.set_source_rgb(*JOINT)
    cr.set_line_width(3.4)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    if umbrella:
        sway = math.sin(t * 2.2 - 0.5) * 2.5 + lx * 2.5
        ax, ay = 100 + sway, 42
        cr.move_to(100, 70)
        cr.curve_to(100, 58, 100 + sway * 0.5, 50, ax, ay + 4)
        cr.stroke()
        # Kanopi payung transparan cyan-mint dari puncak antena
        cr.save()
        cr.move_to(ax - 70, ay + 22)
        cr.curve_to(ax - 60, ay - 16, ax + 60, ay - 16, ax + 70, ay + 22)
        cr.curve_to(ax + 44, ay + 13, ax + 22, ay + 13, ax, ay + 21)
        cr.curve_to(ax - 22, ay + 13, ax - 44, ay + 13, ax - 70, ay + 22)
        cr.close_path()
        ug = cairo.LinearGradient(ax, ay - 10, ax, ay + 24)
        ug.add_color_stop_rgba(0, 0.20, 0.85, 0.78, 0.76)
        ug.add_color_stop_rgba(1, 0.10, 0.48, 0.68, 0.58)
        cr.set_source(ug)
        cr.fill_preserve()
        cr.set_source_rgba(0.72, 0.96, 0.92, 0.82)
        cr.set_line_width(1.3)
        cr.stroke()
        cr.set_source_rgba(0.75, 0.98, 0.94, 0.30)
        cr.set_line_width(1.0)
        for rx_off in (-27, 27):
            cr.move_to(ax, ay - 3)
            cr.curve_to(ax + rx_off * 0.6, ay + 4, ax + rx_off * 0.9, ay + 10, ax + rx_off, ay + 16)
            cr.stroke()
        cr.restore()
    elif antenna == "up":
        sway = math.sin(t * 3.0 - 0.5) * 3.5 + lx * 4.5 - head_tilt * 22.0
        ax, ay = 100 + sway, 48
        cr.move_to(100, 70)
        cr.curve_to(100, 60, 100 + sway * 0.5, 55, ax, ay + 6)
        cr.stroke()
    else:
        ax, ay = 122, 66
        cr.move_to(100, 70)
        cr.curve_to(106, 55, 118, 55, ax - 2, ay - 3)
        cr.stroke()

    # Bola ujung antena amber-emas mengilap
    orb_c = LED if flash else AMBER
    orb_y = ay - 5 if umbrella else ay
    g = cairo.RadialGradient(ax, orb_y, 1, ax, orb_y, 15)
    g.add_color_stop_rgba(0, *orb_c, 0.55)
    g.add_color_stop_rgba(1, *orb_c, 0)
    cr.set_source(g)
    cr.arc(ax, orb_y, 15, 0, 2 * math.pi)
    cr.fill()
    g = cairo.RadialGradient(ax - 2.4, orb_y - 3.0, 1, ax, orb_y, 8.5)
    g.add_color_stop_rgb(0, *AMBER_LIGHT)
    g.add_color_stop_rgb(0.45, *orb_c)
    g.add_color_stop_rgb(1, *AMBER_DEEP if not flash else (0.10, 0.65, 0.42))
    cr.set_source(g)
    cr.arc(ax, orb_y, 6.0 if umbrella else 7.8, 0, 2 * math.pi)
    cr.fill()

    # Cangkang kepala keramik putih lebar
    rrect(cr, 43, 70, 114, 84, 34)
    cr.set_source(_ceramic(100, 112, 64))
    cr.fill_preserve()
    cr.set_source_rgba(*RIM, 0.50)
    cr.set_line_width(1.2)
    cr.stroke()
    _spec(cr, 78, 82, 22, 6.5, 0.9, -0.22)

    # Visor kaca obsidian lebar
    rrect(cr, 54, 83, 92, 58, 24)
    vg = cairo.LinearGradient(0, 83, 0, 141)
    vg.add_color_stop_rgb(0, *VISOR_TOP)
    vg.add_color_stop_rgb(1, *VISOR_BOT)
    cr.set_source(vg)
    cr.fill_preserve()
    cr.set_source_rgba(0.62, 0.72, 0.84, 0.48)
    cr.set_line_width(1.5)
    cr.stroke()

    # Pantulan kaca halus pada visor + status bar LED mint di bagian atas visor
    cr.save()
    rrect(cr, 54, 83, 92, 58, 24)
    cr.clip()
    cr.move_to(54, 83)
    cr.line_to(122, 83)
    cr.curve_to(98, 104, 80, 120, 66, 141)
    cr.line_to(54, 141)
    cr.close_path()
    rg = cairo.LinearGradient(54, 83, 108, 130)
    rg.add_color_stop_rgba(0, 1, 1, 1, 0.10)
    rg.add_color_stop_rgba(1, 1, 1, 1, 0.0)
    cr.set_source(rg)
    cr.fill()

    # Garis status LED mint bercahaya di atas tengah visor (khas desain referensi!)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_source_rgba(*LED, 0.40)
    cr.set_line_width(5.2)
    cr.move_to(89, 88.5)
    cr.line_to(111, 88.5)
    cr.stroke()
    cr.set_source_rgb(*LED_BRIGHT)
    cr.set_line_width(2.2)
    cr.move_to(89, 88.5)
    cr.line_to(111, 88.5)
    cr.stroke()
    cr.restore()

    # ---------- Ekspresi Murni Lewat Mata LED (atau konten visor kustom seperti game Pong)
    ox, oy = lx * 6.5, ly * 3.8
    EY = 114
    talk_pulse = (math.sin(t * 14.0) * 1.8) if talking else 0.0

    if visor_cb is not None:
        cr.save()
        rrect(cr, 54, 83, 92, 58, 24)
        cr.clip()
        visor_cb(cr)
        cr.restore()
    elif not glasses:
        for idx, ecx in enumerate((80, 120)):
            ex = ecx + ox
            ey = EY + oy + (talk_pulse if idx == 0 else -talk_pulse * 0.5)

            if eyes == "happy":
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                cr.set_source_rgba(*LED, 0.40)
                cr.set_line_width(10.5)
                cr.arc(ex * 0.5 + ecx * 0.5, EY + 5, 10.2, math.pi * 1.12, math.pi * 1.88)
                cr.stroke()
                cr.set_source_rgb(*LED_BRIGHT)
                cr.set_line_width(4.8)
                cr.arc(ex * 0.5 + ecx * 0.5, EY + 5, 10.2, math.pi * 1.12, math.pi * 1.88)
                cr.stroke()
                continue

            if eyes == "sleep":
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                cr.set_source_rgba(*LED, 0.28)
                cr.set_line_width(7.8)
                cr.arc(ecx, EY - 1, 9.2, math.pi * 0.14, math.pi * 0.86)
                cr.stroke()
                cr.set_source_rgba(*LED_BRIGHT, 0.88)
                cr.set_line_width(3.6)
                cr.arc(ecx, EY - 1, 9.2, math.pi * 0.14, math.pi * 0.86)
                cr.stroke()
                continue

            if eyes == "excited":
                sc = 1.0 + 0.12 * math.sin(t * 14 + idx)
                cr.save()
                cr.translate(ex, ey)
                cr.scale(sc, sc)
                g = cairo.RadialGradient(0, 0, 1, 0, 0, 20)
                g.add_color_stop_rgba(0, *LED, 0.60)
                g.add_color_stop_rgba(1, *LED, 0)
                cr.set_source(g)
                cr.arc(0, 0, 20, 0, 2 * math.pi)
                cr.fill()
                cr.move_to(0, -12)
                cr.curve_to(2.0, -3.5, 3.5, -2.0, 12, 0)
                cr.curve_to(3.5, 2.0, 2.0, 3.5, 0, 12)
                cr.curve_to(-2.0, 3.5, -3.5, 2.0, -12, 0)
                cr.curve_to(-3.5, -2.0, -2.0, -3.5, 0, -12)
                cr.close_path()
                cr.set_source_rgb(*LED_BRIGHT)
                cr.fill()
                cr.restore()
                continue

            if eyes == "blink":
                w, h = 17, 3.2
            elif eyes == "surprised":
                w, h = 18, 26
            elif eyes == "curious":
                w, h = (15, 14) if idx == 0 else (17, 25)
            elif talking:
                w, h = 17, 17
            else:
                w, h = 16.5, 24.0

            x, y = ex - w / 2, ey - h / 2
            # Bloom emerald lembut di sekitar mata
            g = cairo.RadialGradient(ex, ey, 2, ex, ey, 23)
            g.add_color_stop_rgba(0, *LED, 0.55)
            g.add_color_stop_rgba(1, *LED, 0)
            cr.set_source(g)
            cr.arc(ex, ey, 23, 0, 2 * math.pi)
            cr.fill()

            # Kapsul mata mint tebal
            rrect(cr, x, y, w, h, min(8.2, h / 2))
            eg = cairo.LinearGradient(0, y, 0, y + h)
            eg.add_color_stop_rgb(0, *LED_BRIGHT)
            eg.add_color_stop_rgb(1, *LED)
            cr.set_source(eg)
            cr.fill()

            # Saat berbicara, potong lengkungan halus di bawah mata agar terlihat ekspresif
            if talking and eyes == "normal":
                cr.set_source_rgb(*VISOR_BOT)
                cr.arc(ex, ey + 14.5, 11.5, math.pi * 1.15, math.pi * 1.85)
                cr.fill()

    # ---------- Kacamata hitam cool saat Coolby disorot (hover)
    if cool > 0.02 or glasses:
        c = 1.0 if glasses else min(1.0, max(0.0, cool))
        ease = 1.0 - (1.0 - c) ** 3
        slide_y = (1.0 - ease) * -28.0
        al = min(1.0, c * 1.35)
        cr.save()
        cr.translate(ox * 0.35, slide_y + oy * 0.25)

        cr.set_source_rgba(0.10, 0.14, 0.22, 0.95 * al)
        cr.set_line_width(3.0)
        cr.move_to(52, 110)
        cr.line_to(64, 110)
        cr.move_to(136, 110)
        cr.line_to(148, 110)
        cr.stroke()

        cr.set_source_rgba(*LED, 0.88 * al)
        cr.set_line_width(2.4)
        cr.move_to(96, 110)
        cr.curve_to(98, 107.5, 102, 107.5, 104, 110)
        cr.stroke()

        sweep = ((t * 1.4) % 2.4) - 0.6
        for gx in (63, 104):
            rrect(cr, gx, 102, 33, 22, 7.5)
            lg = cairo.LinearGradient(gx, 102, gx, 124)
            lg.add_color_stop_rgba(0, 0.08, 0.12, 0.20, 0.96 * al)
            lg.add_color_stop_rgba(1, 0.02, 0.04, 0.08, 0.98 * al)
            cr.set_source(lg)
            cr.fill_preserve()

            cr.set_source_rgba(0.75, 0.98, 0.90, 0.88 * al)
            cr.set_line_width(1.6)
            cr.stroke()

            cr.save()
            rrect(cr, gx, 102, 33, 22, 7.5)
            cr.clip()
            sx_l = gx + sweep * 34
            cr.move_to(sx_l - 6, 102)
            cr.line_to(sx_l + 2, 102)
            cr.line_to(sx_l - 9, 124)
            cr.line_to(sx_l - 17, 124)
            cr.close_path()
            cr.set_source_rgba(1, 1, 1, 0.38 * al)
            cr.fill()
            cr.restore()

        cr.restore()

    # Headphone saat mendengarkan musik
    if headphones:
        cr.set_source_rgb(*JOINT)
        cr.set_line_width(6.0)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.arc(100, 118, 59, math.pi * 1.04, math.pi * 1.96)
        cr.stroke()
        cr.set_source_rgba(*LED, 0.82)
        cr.set_line_width(1.8)
        cr.arc(100, 118, 59, math.pi * 1.15, math.pi * 1.85)
        cr.stroke()
        for ex in (41, 159):
            rrect(cr, ex - 9, 98, 18, 32, 9)
            fill_stroke(cr, JOINT, (0.35, 0.42, 0.52), 1.4)
            rrect(cr, ex - 3.5, 105, 7, 18, 3.5)
            cr.set_source_rgb(*LED)
            cr.fill()

    cr.restore()
    cr.restore()


# ------------------------------------------------------------------ Props & Adegan
def armchair(cr, stripes=False, low=False):
    y0 = 152 if low else 136
    rrect(cr, 40, y0, 120, 96 - (y0 - 136), 18)
    fill_stroke(cr, vgrad(y0, 240, (0.24, 0.30, 0.40), (0.14, 0.18, 0.26)), (0.45, 0.55, 0.68, 0.4), 1.4)
    if stripes:
        cr.save()
        rrect(cr, 40, y0, 120, 96 - (y0 - 136), 18)
        cr.clip()
        cr.set_source_rgba(1, 1, 1, 0.12)
        for sx in range(48, 158, 18):
            cr.rectangle(sx, y0, 8, 100)
        cr.fill()
        cr.restore()
    rrect(cr, 34, 212, 132, 30, 12)
    fill_stroke(cr, vgrad(212, 242, (0.28, 0.35, 0.46), (0.16, 0.20, 0.28)), (0.45, 0.55, 0.68, 0.4), 1.4)
    cr.set_source_rgb(0.48, 0.36, 0.24)
    for lx in (48, 144):
        rrect(cr, lx, 238, 8, 16, 3)
        cr.fill()


def zzz(cr, t, x, y):
    cr.select_font_face("Sans", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
    for i, (dx, dyy, s) in enumerate(((0, 0, 14), (13, -20, 19), (28, -42, 24))):
        ph = (t * 0.55 - i * 0.25) % 1.5
        a = max(0.0, min(1.0, 1.0 - abs(ph - 0.6) / 0.9))
        cr.set_font_size(s)
        cr.set_source_rgba(*LED_BRIGHT, 0.2 + 0.7 * a)
        cr.move_to(x + dx, y + dyy - ph * 6)
        cr.show_text("Z")


def _notes(cr, t):
    for i, (x, y0, s) in enumerate(((16, 118, 1.05), (176, 94, 1.2), (164, 158, 0.85), (10, 78, 0.85))):
        ph = (t * 0.38 + i * 0.27) % 1.0
        note(cr, x + math.sin(t * 2.2 + i) * 4, y0 - ph * 34, s, math.sin(ph * math.pi) * 0.9)


def draw_weather_bg(cr, t, weather):
    if weather == "clear":
        pulse = 0.8 + 0.2 * math.sin(t * 1.6)
        g = cairo.RadialGradient(38, 42, 4, 38, 42, 58)
        g.add_color_stop_rgba(0, 1.0, 0.84, 0.35, 0.36 * pulse)
        g.add_color_stop_rgba(0.6, 1.0, 0.72, 0.24, 0.14 * pulse)
        g.add_color_stop_rgba(1, 1.0, 0.72, 0.24, 0.0)
        cr.set_source(g)
        cr.arc(38, 42, 58, 0, 2 * math.pi)
        cr.fill()
    elif weather == "cloudy":
        for i, (x0, y0, sc) in enumerate(((42, 56, 0.85), (156, 74, 0.72))):
            dx = math.sin(t * 0.45 + i * 2.1) * 10
            cr.save()
            cr.translate(x0 + dx, y0)
            cr.scale(sc, sc)
            cr.set_source_rgba(0.82, 0.88, 0.96, 0.20)
            cr.arc(-14, 4, 12, 0, 2 * math.pi)
            cr.arc(0, -2, 16, 0, 2 * math.pi)
            cr.arc(16, 4, 11, 0, 2 * math.pi)
            cr.fill()
            cr.restore()
    elif weather == "rain":
        g = cairo.RadialGradient(100, 140, 20, 100, 140, 110)
        g.add_color_stop_rgba(0, 0.22, 0.65, 0.92, 0.14)
        g.add_color_stop_rgba(1, 0.22, 0.65, 0.92, 0.0)
        cr.set_source(g)
        cr.arc(100, 140, 110, 0, 2 * math.pi)
        cr.fill()


def draw_rain_fg(cr, t, y_off=0.0):
    ux, uy = 100, 42 + y_off
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(18):
        seed = i * 37.3
        ph = (t * (1.35 + (i % 4) * 0.22) + (seed % 1.0)) % 1.0
        rx = 16 + ((i * 29) % 172) - ph * 18
        ry = 14 + ph * 234
        if ux - 64 < rx < ux + 64 and uy + 14 < ry < 228:
            continue
        a = math.sin(ph * math.pi) * 0.62
        cr.set_source_rgba(0.55, 0.85, 1.0, a)
        cr.set_line_width(1.4)
        cr.move_to(rx, ry)
        cr.line_to(rx - 3.5, ry + 11.5)
        cr.stroke()

    for i, sx in enumerate((34, 72, 134, 168)):
        ph = (t * 1.6 + i * 0.27) % 1.0
        r = 3 + ph * 11
        a = (1.0 - ph) * 0.45
        cr.save()
        cr.translate(sx, 252)
        cr.scale(1, 0.28)
        cr.set_source_rgba(0.55, 0.86, 1.0, a)
        cr.set_line_width(1.3)
        cr.new_sub_path()
        cr.arc(0, 0, r, 0, 2 * math.pi)
        cr.stroke()
        cr.restore()


def scene_stand(cr, t, look=(0, 0), eyes="normal", walk=None, headphones=False, talking=False,
                arms=0.0, lean=0.0, sx=1.0, sy=1.0, wave=0.0, blush=False, weather="cloudy", cool=0.0):
    draw_weather_bg(cr, t, weather)
    h = 18 + math.sin(t * 2.4) * 5.0 + (4 if walk is not None else 0)
    cr.save()
    if headphones and walk is None:
        cr.translate(100, 250)
        cr.rotate(math.sin(t * 3.8) * 0.04)
        cr.translate(-100, -250)
    happy = eyes in ("happy", "excited")
    e = "happy" if headphones and eyes == "normal" else eyes
    cr.translate(0, -h)
    sumbot(cr, t, eyes=e, look=look, headphones=headphones,
           arm_l=0.06, arm_r=-0.06, arms=1.0 if happy else arms, lean=lean, pad=True,
           tilt=(math.sin(t * 3.8) * 0.07 if headphones else (-0.04 * cool)),
           flash=happy and int(t * 6) % 2 == 0, sx=sx, sy=sy, wave=wave,
           umbrella=(weather == "rain"), cool=cool, talking=talking)
    cr.restore()
    if weather == "rain":
        draw_rain_fg(cr, t, y_off=-h)
    if headphones:
        _notes(cr, t)


def scene_sleep(cr, t, look=(0, 0), **_):
    cr.save()
    cr.arc(34, 52, 13, 0, 2 * math.pi)
    cr.clip()
    cr.rectangle(-50, -50, 300, 300)
    cr.new_sub_path()
    cr.arc(41, 47, 11.5, 0, 2 * math.pi)
    cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    cr.set_source_rgba(1, 0.94, 0.72, 0.9)
    cr.fill()
    cr.restore()
    shadow(cr, rx=46, y=252)
    sumbot(cr, t * 0.75, dy=26, sit=2, eyes="sleep", tilt=0.16, antenna="droop",
           blanket=True, arm_l=0.12, arm_r=-0.12)
    zzz(cr, t, 140, 88)


def scene_chair(cr, t, look=(0, 0), eyes="normal", headphones=False, sx=1.0, sy=1.0, wave=0.0, cool=0.0, **_):
    shadow(cr, rx=62, y=254, alpha=0.30)
    armchair(cr)
    sumbot(cr, t, dy=18, sit=1, eyes="happy" if headphones else eyes, look=look,
           arm_r=-1.05, arm_l=0.14, cup="mug", headphones=headphones, sx=sx, sy=sy, wave=wave, cool=cool)
    if headphones:
        _notes(cr, t)


def scene_beach(cr, t, look=(0, 0), headphones=False, sx=1.0, sy=1.0, wave=0.0, cool=0.0, **_):
    cr.save()
    cr.translate(100, 254)
    cr.scale(1, 0.16)
    g = cairo.RadialGradient(0, 0, 12, 0, 0, 115)
    g.add_color_stop_rgba(0, *SAND, 0.92)
    g.add_color_stop_rgba(0.75, *SAND_D, 0.78)
    g.add_color_stop_rgba(1, *SAND_D, 0.0)
    cr.set_source(g)
    cr.arc(0, 0, 115, 0, 2 * math.pi)
    cr.fill()
    cr.restore()

    armchair(cr, stripes=True, low=True)
    sumbot(cr, t, dy=18, sit=1, eyes="happy", tilt=-0.04 + math.sin(t * 1.4) * 0.025,
           arm_r=-1.05, arm_l=0.14, cup="mug", headphones=headphones, sx=sx, sy=sy, wave=wave, cool=cool)
    if headphones:
        _notes(cr, t)


def scene_pool(cr, t, look=(0, 0), headphones=False, sx=1.0, sy=1.0, wave=0.0, cool=0.0, **_):
    cr.save()
    cr.translate(100, 248)
    cr.scale(1, 0.22)
    g = cairo.RadialGradient(0, 0, 10, 0, 0, 108)
    g.add_color_stop_rgba(0, *CYAN, 0.65)
    g.add_color_stop_rgba(0.8, 0.08, 0.55, 0.78, 0.45)
    g.add_color_stop_rgba(1, 0.08, 0.55, 0.78, 0.0)
    cr.set_source(g)
    cr.arc(0, 0, 108, 0, 2 * math.pi)
    cr.fill()
    cr.restore()

    bob = math.sin(t * 2.2) * 3.5
    sumbot(cr, t, dy=20 + bob, sit=2, eyes="happy", tilt=0.05 + math.sin(t * 1.5) * 0.03,
           arm_l=0.35, arm_r=-0.35, headphones=headphones, sx=sx, sy=sy, wave=wave, cool=cool)
    if headphones:
        _notes(cr, t)


def _holo_panel(cr, x, y, w, h, alpha=1.0):
    """Panel hologram kaca mint-cyan transparan khas design system Coolby."""
    rrect(cr, x, y, w, h, 8)
    g = cairo.LinearGradient(x, y, x + w, y + h)
    g.add_color_stop_rgba(0, 0.08, 0.35, 0.32, 0.58 * alpha)
    g.add_color_stop_rgba(1, 0.04, 0.16, 0.22, 0.72 * alpha)
    cr.set_source(g)
    cr.fill_preserve()
    cr.set_source_rgba(*LED, 0.85 * alpha)
    cr.set_line_width(1.3)
    cr.stroke()


def scene_work(cr, t, look=(0, 0), eyes="normal", headphones=False, sx=1.0, sy=1.0, wave=0.0, cool=0.0, **_):
    """Bekerja: Coolby melayang sambil mengetik di laptop mini hologram."""
    h = 16 + math.sin(t * 2.4) * 3.5
    cr.save()
    cr.translate(0, -h)
    typing = math.sin(t * 16.0) * 0.16
    sumbot(cr, t, eyes=eyes, look=(look[0] * 0.4, 0.45), headphones=headphones,
           arm_l=-0.55 + typing, arm_r=0.55 - typing, pad=True, sx=sx, sy=sy, wave=wave, cool=cool)
    # Laptop mini modern di depan Coolby
    ly = 198 + math.sin(t * 2.5) * 2.8
    # Cahaya layar memantul ke atas
    g = cairo.RadialGradient(100, ly - 4, 2, 100, ly - 10, 38)
    g.add_color_stop_rgba(0, *LED, 0.32)
    g.add_color_stop_rgba(1, *LED, 0.0)
    cr.set_source(g)
    cr.arc(100, ly - 8, 38, 0, 2 * math.pi)
    cr.fill()
    # Alas keyboard
    rrect(cr, 68, ly + 8, 64, 7, 3)
    fill_stroke(cr, JOINT_HI, (0.55, 0.65, 0.76, 0.6), 1.0)
    # Tutup layar laptop miring sedikit
    cr.move_to(72, ly + 8)
    cr.line_to(78, ly - 22)
    cr.line_to(122, ly - 22)
    cr.line_to(128, ly + 8)
    cr.close_path()
    fill_stroke(cr, vgrad(ly - 22, ly + 8, (0.20, 0.27, 0.38), (0.12, 0.17, 0.25)), (0.45, 0.58, 0.72, 0.7), 1.2)
    # Logo mint kecil di punggung laptop
    cr.set_source_rgba(*LED_BRIGHT, 0.9)
    cr.arc(100, ly - 7, 3.2, 0, 2 * math.pi)
    cr.fill()
    cr.restore()
    if headphones:
        _notes(cr, t)


def scene_analyze(cr, t, look=(0, 0), eyes="happy", headphones=False, sx=1.0, sy=1.0, wave=0.0, cool=0.0, **_):
    """Menganalisis: Coolby menunjuk layar hologram grafik batang animasi."""
    h = 16 + math.sin(t * 2.4) * 4.0
    cr.save()
    cr.translate(-16, -h)
    sumbot(cr, t, eyes="happy" if eyes == "normal" else eyes, look=(0.65, -0.1), headphones=headphones,
           arm_l=0.08, arm_r=-1.15 + math.sin(t * 2.6) * 0.08, pad=True, sx=sx, sy=sy, wave=wave, cool=cool)
    # Panel hologram grafik melayang di kanan
    hy = 104 + math.sin(t * 2.8 + 0.8) * 4.0
    hx = 152
    _holo_panel(cr, hx, hy, 56, 48)
    # 4 batang grafik bergerak dinamis
    bars = [0.35, 0.62, 0.48, 0.85]
    for i, bh in enumerate(bars):
        v = max(0.18, min(0.95, bh + math.sin(t * 3.0 + i * 1.1) * 0.14))
        px = hx + 8 + i * 11
        ph = v * 26
        rrect(cr, px, hy + 38 - ph, 7, ph, 2.5)
        cr.set_source_rgba(*LED_BRIGHT, 0.90)
        cr.fill()
    # Garis tren tipis di atas grafik
    cr.set_source_rgba(*CYAN, 0.90)
    cr.set_line_width(1.6)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(hx + 8, hy + 20)
    cr.line_to(hx + 22, hy + 14)
    cr.line_to(hx + 34, hy + 17)
    cr.line_to(hx + 48, hy + 9)
    cr.stroke()
    cr.restore()
    if headphones:
        _notes(cr, t)


def scene_coffee(cr, t, look=(0, 0), eyes="happy", headphones=False, sx=1.0, sy=1.0, wave=0.0, cool=0.0, **_):
    """Istirahat Kopi: Coolby santai memegang cangkir kopi amber beruap hangat."""
    h = 16 + math.sin(t * 2.0) * 4.0
    cr.save()
    cr.translate(0, -h)
    sumbot(cr, t, eyes="happy" if eyes == "normal" else eyes, look=look, headphones=headphones,
           tilt=-0.04 + math.sin(t * 1.4) * 0.025, arm_l=0.10, arm_r=-1.05, pad=True,
           sx=sx, sy=sy, wave=wave, cool=cool)
    # Mug kopi amber modern di tangan kanan
    mx, my = 154, 174 + math.sin(t * 2.5) * 2.6
    rrect(cr, mx - 10, my - 10, 20, 20, 5)
    ag = cairo.LinearGradient(mx, my - 10, mx, my + 10)
    ag.add_color_stop_rgb(0, *AMBER_LIGHT)
    ag.add_color_stop_rgb(0.45, *AMBER)
    ag.add_color_stop_rgb(1, *AMBER_DEEP)
    fill_stroke(cr, ag, (0.65, 0.34, 0.08), 1.2)
    cr.set_source_rgb(*AMBER)
    cr.set_line_width(2.4)
    cr.arc(mx + 10, my, 4.5, -1.35, 1.35)
    cr.stroke()
    # Uap kopi melengkung halus
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for k, ph in ((-4, 0.0), (4, 1.8)):
        a = 0.40 + 0.30 * math.sin(t * 2.4 + ph)
        w = math.sin(t * 3.0 + ph) * 2.8
        cr.set_source_rgba(1, 1, 1, a)
        cr.set_line_width(1.7)
        cr.move_to(mx + k, my - 14)
        cr.curve_to(mx + k - 3 + w, my - 21, mx + k + 3 + w, my - 27, mx + k, my - 33)
        cr.stroke()
    cr.restore()
    if headphones:
        _notes(cr, t)


def scene_read(cr, t, look=(0, 0), eyes="normal", headphones=False, sx=1.0, sy=1.0, wave=0.0, cool=0.0, **_):
    """Membaca: Coolby melayang memegang buku terbuka, mata menyapu halaman kiri-kanan."""
    h = 16 + math.sin(t * 2.0) * 3.5
    scan_x = math.sin(t * 1.8) * 0.55
    cr.save()
    cr.translate(0, -h)
    sumbot(cr, t, eyes=eyes, look=(scan_x, 0.55), headphones=headphones,
           arm_l=-0.45, arm_r=0.45, pad=True, sx=sx, sy=sy, wave=wave, cool=cool)
    # Buku terbuka modern di depan badan
    by = 192 + math.sin(t * 2.5) * 2.6
    # Sampul kiri & kanan
    cr.move_to(100, by + 16)
    cr.line_to(64, by + 10)
    cr.line_to(68, by - 14)
    cr.line_to(100, by - 8)
    cr.close_path()
    fill_stroke(cr, (0.20, 0.45, 0.72), (0.55, 0.78, 0.96, 0.7), 1.2)
    cr.move_to(100, by + 16)
    cr.line_to(136, by + 10)
    cr.line_to(132, by - 14)
    cr.line_to(100, by - 8)
    cr.close_path()
    fill_stroke(cr, (0.16, 0.38, 0.64), (0.55, 0.78, 0.96, 0.7), 1.2)
    # Halaman putih tipis di atas sampul
    cr.set_source_rgba(0.95, 0.98, 1.0, 0.92)
    cr.set_line_width(2.0)
    cr.move_to(70, by - 11)
    cr.line_to(100, by - 6)
    cr.line_to(130, by - 11)
    cr.stroke()
    cr.restore()
    if headphones:
        _notes(cr, t)


def _draw_ps_controller(cr, cx, cy):
    """Tampak BELAKANG stik PS yang dipegang Coolby (tombol menghadap Coolby, kita melihat punggung stik + L1/R1 + lightbar)."""
    cr.save()
    cr.translate(cx, cy)

    # Tombol bahu L1/L2 & R1/R2 di sisi atas punggung stik
    for sx in (-19, 9):
        rrect(cr, sx, -13.5, 10, 5.5, 2.5)
        fill_stroke(cr, (0.12, 0.16, 0.23), (0.48, 0.58, 0.70, 0.65), 1.0)

    # Siluet punggung stik PS (ergonomis dengan 2 pegangan bawah kiri & kanan)
    cr.new_path()
    cr.move_to(-18, -10)
    cr.line_to(18, -10)
    cr.curve_to(25, -10, 29, -3, 30, 8)
    cr.curve_to(31, 15, 25, 19, 20, 16)
    cr.curve_to(15, 13, 12, 7, 9, 6)
    cr.line_to(-9, 6)
    cr.curve_to(-12, 7, -15, 13, -20, 16)
    cr.curve_to(-25, 19, -31, 15, -30, 8)
    cr.curve_to(-29, -3, -25, -10, -18, -10)
    cr.close_path()

    cg = cairo.LinearGradient(0, -10, 0, 18)
    cg.add_color_stop_rgb(0.0, 0.26, 0.32, 0.42)
    cg.add_color_stop_rgb(0.55, 0.17, 0.22, 0.30)
    cg.add_color_stop_rgb(1.0, 0.10, 0.13, 0.20)
    fill_stroke(cr, cg, (0.60, 0.70, 0.82, 0.65), 1.2)

    # Lightbar LED mint khas punggung stik PS (menyala di bagian tengah atas!)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_source_rgba(*LED, 0.45)
    cr.set_line_width(6.5)
    cr.move_to(-8.5, -5.5)
    cr.line_to(8.5, -5.5)
    cr.stroke()
    cr.set_source_rgb(*LED_BRIGHT)
    cr.set_line_width(2.6)
    cr.move_to(-8.5, -5.5)
    cr.line_to(8.5, -5.5)
    cr.stroke()

    # Garis kontur sambungan cangkang belakang yang rapi (tanpa tombol depan)
    cr.set_source_rgba(1, 1, 1, 0.10)
    cr.set_line_width(1.0)
    cr.move_to(-14, 1.5)
    cr.curve_to(-6, 3.5, 6, 3.5, 14, 1.5)
    cr.stroke()

    # Port USB-C kecil di tengah atas
    rrect(cr, -3.0, -10.8, 6.0, 2.2, 1.0)
    cr.set_source_rgb(0.06, 0.08, 0.12)
    cr.fill()

    cr.restore()


def _draw_confetti(cr, t, prog):
    """Confetti warna-warni meledak melayang di sekitar Coolby saat mencetak GOAL!"""
    colors = (
        LED,
        CYAN,
        AMBER,
        (0.98, 0.44, 0.56),
        (0.65, 0.55, 0.98),
    )
    for i in range(20):
        ang = (i / 20.0) * 2 * math.pi + 0.15
        dist = 36 + (i % 4) * 16 + prog * 34
        cx = 100 + math.cos(ang) * dist
        cy = 108 + math.sin(ang) * dist * 0.72 - 14 + prog * prog * 28
        col = colors[i % len(colors)]
        al = max(0.0, min(1.0, (1.0 - prog) * 1.45))
        cr.save()
        cr.translate(cx, cy)
        cr.rotate(t * 5.0 + i * 0.9)
        cr.set_source_rgba(*col, al)
        if i % 3 == 0:
            cr.arc(0, 0, 2.6, 0, 2 * math.pi)
            cr.fill()
        else:
            rrect(cr, -4.0, -1.7, 8.0, 3.4, 1.1)
            cr.fill()
        cr.restore()


def scene_game(cr, t, look=(0, 0), eyes="happy", headphones=False, sx=1.0, sy=1.0, wave=0.0, cool=0.0, **_):
    """Bermain Game: Visor jadi arena Air Hockey / Pong + flash GOAL! + Confetti + Stik PS."""
    # Siklus 5.2 detik: 0..3.6s rally bola kiri-kanan, 3.6..4.5s GOAL! + confetti, 4.5..5.2s selebrasi mata happy + confetti
    cycle = t % 5.2
    round_idx = int(t // 5.2)
    score_l = (round_idx % 5) + 1
    score_r = (round_idx // 2) % 4
    in_goal = 3.6 <= cycle < 4.5
    in_celebrate = cycle >= 4.5

    def draw_pong(vcr):
        if in_goal:
            vcr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            vcr.set_font_size(14.5)
            txt = "GOAL!"
            e = vcr.text_extents(txt)
            g = cairo.RadialGradient(100, 114, 2, 100, 114, 34)
            g.add_color_stop_rgba(0, *LED, 0.45)
            g.add_color_stop_rgba(1, *LED, 0.0)
            vcr.set_source(g)
            vcr.arc(100, 114, 34, 0, 2 * math.pi)
            vcr.fill()
            vcr.set_source_rgb(*LED_BRIGHT)
            vcr.move_to(100 - e.x_advance / 2, 118)
            vcr.show_text(txt)
            vcr.set_font_size(8.5)
            sc = f"{score_l} - {score_r}"
            es = vcr.text_extents(sc)
            vcr.set_source_rgba(*AMBER_LIGHT, 0.92)
            vcr.move_to(100 - es.x_advance / 2, 131)
            vcr.show_text(sc)
            return

        # Garis tengah putus-putus
        vcr.set_source_rgba(1, 1, 1, 0.16)
        vcr.set_line_width(1.2)
        for dy in range(92, 136, 7):
            vcr.move_to(100, dy)
            vcr.line_to(100, dy + 3.5)
        vcr.stroke()

        # Skor mini di atas
        vcr.select_font_face("Monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        vcr.set_font_size(8.5)
        vcr.set_source_rgba(*LED_BRIGHT, 0.80)
        vcr.move_to(87, 96)
        vcr.show_text(str(score_l))
        vcr.set_source_rgba(*CYAN, 0.80)
        vcr.move_to(107, 96)
        vcr.show_text(str(score_r))

        # Pantulan bola bolak-balik (3 kali pantul lalu gol ke kanan!)
        u = cycle / 3.6
        # Segitiga pantulan: 0->1->0->1
        tri = abs(((u * 3.0) % 2.0) - 1.0)
        bx = 71 + tri * 58
        by = 114 + math.sin(u * math.pi * 4.5) * 14
        ly = max(96, min(124, by - 7))
        # Saat mendekati gol, paddle kanan telat mengejar sedikit
        ry_target = by - 7 if u < 0.85 else (124 if by < 114 else 96)
        ry = max(96, min(124, ry_target))

        # Paddle kiri (Mint) & kanan (Cyan)
        rrect(vcr, 63, ly, 4.0, 16, 2.0)
        vcr.set_source_rgb(*LED_BRIGHT)
        vcr.fill()
        rrect(vcr, 133, ry, 4.0, 16, 2.0)
        vcr.set_source_rgb(*CYAN)
        vcr.fill()

        # Jejak gerak bola
        dir_x = 1.0 if ((u * 3.0) % 2.0) < 1.0 else -1.0
        for k in range(3, 0, -1):
            vcr.set_source_rgba(*AMBER, 0.24 * (4 - k) / 3)
            vcr.arc(bx - dir_x * k * 4.2, by, 3.0 - k * 0.4, 0, 2 * math.pi)
            vcr.fill()

        # Bola energi amber bercahaya
        g = cairo.RadialGradient(bx, by, 1, bx, by, 10)
        g.add_color_stop_rgba(0, *AMBER_LIGHT, 0.85)
        g.add_color_stop_rgba(1, *AMBER, 0.0)
        vcr.set_source(g)
        vcr.arc(bx, by, 10, 0, 2 * math.pi)
        vcr.fill()
        vcr.set_source_rgb(1, 0.96, 0.80)
        vcr.arc(bx, by, 3.3, 0, 2 * math.pi)
        vcr.fill()

    h = 16 + math.sin(t * 3.8) * 4.5
    sway = math.sin(t * 4.5) * 0.055
    cr.save()
    cr.translate(0, -h)
    sumbot(cr, t, eyes="happy", look=(0, 0), headphones=headphones,
           tilt=sway, arm_l=-0.46, arm_r=0.46, pad=True,
           sx=sx, sy=sy, wave=wave, cool=cool,
           visor_cb=None if in_celebrate else draw_pong)
    # Stik PlayStation di depan tangan Coolby
    gy = 196 + math.sin(t * 3.8) * 2.5
    _draw_ps_controller(cr, 100, gy)
    # Confetti saat GOAL! & Selebrasi
    if in_goal or in_celebrate:
        _draw_confetti(cr, t, (cycle - 3.6) / 1.6)
    cr.restore()
    if headphones:
        _notes(cr, t)


def scene_drone(cr, t, look=(0, 0), eyes="normal", headphones=False, sx=1.0, sy=1.0, wave=0.0, cool=0.0, **_):
    """Dengan Drone: Mini drone 4 baling-baling mengorbit di dekat Coolby, Coolby memperhatikannya."""
    h = 16 + math.sin(t * 2.4) * 4.0
    dx = 164 + math.sin(t * 1.9) * 12
    dy = 82 + math.cos(t * 2.7) * 9
    cr.save()
    cr.translate(-12, -h)
    sumbot(cr, t, eyes=eyes, look=(0.75, -0.45 + math.cos(t * 2.7) * 0.15), headphones=headphones,
           arm_l=0.08, arm_r=-1.35 + math.sin(t * 2.5) * 0.10, pad=True, sx=sx, sy=sy, wave=wave, cool=cool)
    # Mini Drone putih-mint
    cr.save()
    cr.translate(dx, dy)
    cr.rotate(math.sin(t * 2.2) * 0.08)
    # Lengan baling-baling
    cr.set_source_rgb(*JOINT)
    cr.set_line_width(2.4)
    cr.move_to(-18, -4); cr.line_to(18, -4)
    cr.stroke()
    # Baling-baling berputar cepat (blur line)
    spin = 6 + abs(math.sin(t * 28.0)) * 6
    cr.set_source_rgba(*LED_BRIGHT, 0.75)
    cr.set_line_width(2.0)
    cr.move_to(-18 - spin, -7); cr.line_to(-18 + spin, -7)
    cr.move_to(18 - spin, -7); cr.line_to(18 + spin, -7)
    cr.stroke()
    # Badan drone
    rrect(cr, -11, -6, 22, 11, 5.5)
    fill_stroke(cr, _ceramic(0, 0, 14), RIM, 1.0)
    # Lensa kamera mint
    cr.set_source_rgb(*LED)
    cr.arc(0, 0, 3.0, 0, 2 * math.pi)
    cr.fill()
    cr.restore()
    cr.restore()
    if headphones:
        _notes(cr, t)


SCENES = {
    "stand": scene_stand,
    "work": scene_work,
    "analyze": scene_analyze,
    "coffee": scene_coffee,
    "read": scene_read,
    "game": scene_game,
    "drone": scene_drone,
    "sleep": scene_sleep,
    "chair": scene_chair,
    "beach": scene_beach,
    "pool": scene_pool,
}


ARCH_BUTTONS = (
    ("chat", "Ngobrol", 16.0, 26.0, LED),
    ("game", "Game", 68.0, -14.0, CYAN),
    ("tools", "Tools", 132.0, -14.0, (0.65, 0.55, 0.98)),
    ("apps", "Aplikasi", 184.0, 26.0, AMBER),
)


def hover_arch(cr, alpha, hovered_key=None):
    """3 tombol aksi melengkung (arch) di atas kepala Coolby: Ngobrol, Game, Aplikasi."""
    if alpha <= 0.02:
        return
    a = min(1.0, max(0.0, alpha))
    ease = 1.0 - (1.0 - a) ** 3

    # Busur garis tipis penghubung di belakang tombol
    cr.save()
    cr.set_source_rgba(*LED, 0.24 * ease)
    cr.set_line_width(1.4)
    cr.new_sub_path()
    cr.arc(100, 96, 114 * (0.72 + 0.28 * ease), -math.pi * 0.74, -math.pi * 0.26)
    cr.stroke()
    cr.restore()

    for key, label, tx, ty, col in ARCH_BUTTONS:
        # Animasi mekar keluar dari pusat kepala (100, 82)
        bx = 100.0 + (tx - 100.0) * ease
        by = 82.0 + (ty - 82.0) * ease
        is_hov = (hovered_key == key)
        rad = 19.5 if is_hov else 17.5

        cr.save()
        cr.translate(bx, by)

        # Halo cahaya halus saat disorot
        if is_hov:
            g = cairo.RadialGradient(0, 0, 4, 0, 0, 28)
            g.add_color_stop_rgba(0, *col, 0.42 * ease)
            g.add_color_stop_rgba(1, *col, 0.0)
            cr.set_source(g)
            cr.arc(0, 0, 28, 0, 2 * math.pi)
            cr.fill()

        # Lingkaran kaca gelap
        cr.new_sub_path()
        cr.arc(0, 0, rad, 0, 2 * math.pi)
        cr.set_source_rgba(0.06, 0.10, 0.17, (0.94 if is_hov else 0.84) * ease)
        cr.fill_preserve()
        cr.set_source_rgba(*col, (0.95 if is_hov else 0.55) * ease)
        cr.set_line_width(1.8 if is_hov else 1.2)
        cr.stroke()

        # Ikon vektor kustom di dalam lingkaran
        cr.set_source_rgba(*col, 0.96 * ease)
        cr.set_line_width(1.7)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        if key == "chat":
            # Balon chat vektor
            rrect(cr, -7.5, -6.0, 15.0, 10.5, 4.0)
            cr.stroke()
            cr.move_to(-2.5, 4.5)
            cr.line_to(-5.5, 7.5)
            cr.line_to(1.0, 4.5)
            cr.stroke()
            for dx in (-3.2, 0.0, 3.2):
                cr.arc(dx, -0.8, 1.0, 0, 2 * math.pi)
                cr.fill()
        elif key == "game":
            # Ikon gamepad vektor
            rrect(cr, -8.5, -5.0, 17.0, 10.0, 4.5)
            cr.stroke()
            cr.move_to(-5.5, 0.0); cr.line_to(-1.5, 0.0)
            cr.move_to(-3.5, -2.0); cr.line_to(-3.5, 2.0)
            cr.stroke()
            cr.arc(3.5, -1.3, 1.1, 0, 2 * math.pi); cr.fill()
            cr.arc(5.5, 1.3, 1.1, 0, 2 * math.pi); cr.fill()
        elif key == "tools":
            # Ikon stopwatch/tools vektor
            cr.new_sub_path()
            cr.arc(0.0, 1.5, 6.2, 0, 2 * math.pi)
            cr.stroke()
            cr.move_to(0.0, 1.5); cr.line_to(2.8, -1.5)
            cr.move_to(-2.5, -7.0); cr.line_to(2.5, -7.0)
            cr.move_to(0.0, -7.0); cr.line_to(0.0, -4.8)
            cr.stroke()
        elif key == "apps":
            # Grid 3x3 aplikasi vektor
            for r_i in range(3):
                for c_i in range(3):
                    rrect(cr, -6.5 + c_i * 5.0, -6.5 + r_i * 5.0, 3.0, 3.0, 0.8)
                    cr.fill()

        # Label mini rapi di bawah lingkaran (selalu jelas terbaca)
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(8.8 if is_hov else 8.2)
        e = cr.text_extents(label)
        pw = e.x_advance + 10
        rrect(cr, -pw / 2, rad + 3.5, pw, 14, 6)
        cr.set_source_rgba(0.05, 0.08, 0.14, (0.92 if is_hov else 0.78) * ease)
        cr.fill()
        cr.set_source_rgba(0.95, 0.98, 1.0, (1.0 if is_hov else 0.88) * ease)
        cr.move_to(-e.x_advance / 2, rad + 13.5)
        cr.show_text(label)

        cr.restore()


def controls(cr, playing, alpha):
    if alpha <= 0.02:
        return
    x, y, w, h = 48, 272, 104, 30
    rrect(cr, x, y, w, h, 15)
    cr.set_source_rgba(0.06, 0.09, 0.16, 0.78 * alpha)
    cr.fill_preserve()
    cr.set_source_rgba(1, 1, 1, 0.16 * alpha)
    cr.set_line_width(1.2)
    cr.stroke()

    cr.set_source_rgba(0.95, 0.98, 1.0, 0.92 * alpha)
    cr.move_to(71, 282)
    cr.line_to(64, 287)
    cr.line_to(71, 292)
    cr.close_path()
    cr.fill()
    cr.rectangle(61.5, 282, 2.2, 10)
    cr.fill()

    cr.set_source_rgba(*LED, 0.95 * alpha)
    if playing:
        cr.rectangle(95.5, 281.5, 3.2, 11)
        cr.rectangle(101.3, 281.5, 3.2, 11)
        cr.fill()
    else:
        cr.move_to(96.5, 281.5)
        cr.line_to(106, 287)
        cr.line_to(96.5, 292.5)
        cr.close_path()
        cr.fill()

    cr.set_source_rgba(0.95, 0.98, 1.0, 0.92 * alpha)
    cr.move_to(129, 282)
    cr.line_to(136, 287)
    cr.line_to(129, 292)
    cr.close_path()
    cr.fill()
    cr.rectangle(136.3, 282, 2.2, 10)
    cr.fill()


def bubble(cr, text, cx=100, y=2, width=200, alpha=1.0):
    """Balon dialog modern bergaya frosted glass HUD dengan badge coolby & aksen mint."""
    wrapped = textwrap.wrap(text, 24)
    if len(wrapped) > 3:
        lines = wrapped[:3]
        lines[2] = lines[2][:21].rstrip() + "..."
    else:
        lines = wrapped or [""]
    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(11.5)
    lw = max(cr.text_extents(ln).x_advance for ln in lines)
    bw = max(lw + 28, 124)
    bw = min(bw, width - 8)
    bh = 22 + len(lines) * 16 + 10
    bx = cx - bw / 2

    rrect(cr, bx, y, bw, bh, 14)
    bg = cairo.LinearGradient(bx, y, bx, y + bh)
    bg.add_color_stop_rgba(0, 0.06, 0.10, 0.18, 0.84 * alpha)
    bg.add_color_stop_rgba(1, 0.03, 0.06, 0.12, 0.92 * alpha)
    cr.set_source(bg)
    cr.fill_preserve()

    cr.set_source_rgba(*LED, 0.65 * alpha)
    cr.set_line_width(1.3)
    cr.stroke()

    cr.move_to(cx - 6.5, y + bh - 0.5)
    cr.line_to(cx, y + bh + 6.5)
    cr.line_to(cx + 6.5, y + bh - 0.5)
    cr.set_source_rgba(0.03, 0.06, 0.12, 0.92 * alpha)
    cr.fill_preserve()
    cr.set_source_rgba(*LED, 0.65 * alpha)
    cr.set_line_width(1.3)
    cr.stroke()

    cr.move_to(cx - 5.5, y + bh - 1.2)
    cr.line_to(cx + 5.5, y + bh - 1.2)
    cr.set_source_rgba(0.03, 0.06, 0.12, 0.94 * alpha)
    cr.set_line_width(2.4)
    cr.stroke()

    cr.set_source_rgba(*LED, 0.95 * alpha)
    cr.arc(bx + 14, y + 13.5, 2.8, 0, 2 * math.pi)
    cr.fill()

    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(9.5)
    cr.set_source_rgba(*LED_BRIGHT, 0.95 * alpha)
    cr.move_to(bx + 21, y + 16.5)
    cr.show_text("coolby")

    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(11.5)
    cr.set_source_rgba(0.95, 0.97, 1.0, 0.95 * alpha)
    for i, ln in enumerate(lines):
        e = cr.text_extents(ln)
        cr.move_to(cx - e.x_advance / 2, y + 33 + i * 16)
        cr.show_text(ln)
