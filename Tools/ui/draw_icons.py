"""Draws every icon, glow and the logo of the user interface as white-on-transparent PNGs into SourceArt/UI.
usage: $PY Tools/ui/draw_icons.py        (then Tools/ue.sh pygpu Tools/ui/import_ui.py)
Icons live on a 24 x 24 grid with the origin top left; round caps, 2 units line width."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "SourceArt", "UI"); os.makedirs(OUT, exist_ok=True)
SIZE, SS = 128, 8


class Pen:
    def __init__(s, size=SIZE, units=24.0):
        s.k = size * SS / units; s.n = size; s.im = Image.new("L", (size * SS, size * SS), 0); s.d = ImageDraw.Draw(s.im)
    def p(s, pts): return [(x * s.k, y * s.k) for x, y in pts]
    def fill(s, pts, v=255): s.d.polygon(s.p(pts), fill=v); return s
    def disc(s, x, y, r, v=255): k = s.k; s.d.ellipse((x * k - r * k, y * k - r * k, x * k + r * k, y * k + r * k), fill=v); return s
    def ring(s, x, y, r, w=2.0, v=255): return s.line(arc(x, y, r, 0, 360), w, v)
    def line(s, pts, w=2.0, v=255):
        q = s.p(pts); s.d.line(q, fill=v, width=max(1, round(w * s.k)))
        for x, y in pts: s.disc(x, y, w / 2, v)
        return s
    def rect(s, x, y, w, h, r=0.0, v=255): k = s.k; s.d.rounded_rectangle((x * k, y * k, (x + w) * k, (y + h) * k), r * k, fill=v); return s
    def box(s, x, y, w, h, r, t=2.0): s.rect(x, y, w, h, r); return s.rect(x + t, y + t, w - 2 * t, h - 2 * t, max(0, r - t), 0)
    def rot(s, deg): s.im = s.im.rotate(-deg, Image.BICUBIC); s.d = ImageDraw.Draw(s.im); return s
    def mask(s): return s.im.resize((s.n, s.n), Image.LANCZOS)


def arc(x, y, r, a0, a1, n=72):
    """Degrees, 0 is up, clockwise."""
    return [(x + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), y - r * math.cos(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def bez(*c, n=24):
    out = []
    for i in range(n + 1):
        t = i / n; p = [np.array(q, float) for q in c]
        while len(p) > 1: p = [a * (1 - t) + b * t for a, b in zip(p, p[1:])]
        out.append(tuple(p[0]))
    return out


def soft(pts, r=0.8, n=8):
    """Polygon with rounded corners."""
    out = []; m = len(pts)
    for i in range(m):
        a, b, c = (np.array(pts[(i + j) % m], float) for j in (-1, 0, 1)); u, v = a - b, c - b
        q = min(r, np.linalg.norm(u) / 2, np.linalg.norm(v) / 2); out += bez(b + u / np.linalg.norm(u) * q, b, b + v / np.linalg.norm(v) * q, n=n)
    return out


def star(cx, cy, r, inner=0.46, turn=0):
    return [p for i in range(5) for p in (arc(cx, cy, r, i * 72 + turn, 0, 1)[0], arc(cx, cy, r * inner, i * 72 + 36 + turn, 0, 1)[0])]


I = {}
def icon(f): I[f.__name__] = f; return f

# --- places
@icon
def home(p): p.line([(3.2, 11.2), (12, 3.6), (20.8, 11.2)], 2.3); p.fill(soft([(5.6, 11.6), (12, 6.2), (18.4, 11.6), (18.4, 20.6), (5.6, 20.6)], 1)); p.rect(9.9, 14, 4.2, 7, .6, 0)
@icon
def garage(p):
    p.line([(8.2, 15.8), (17.2, 6.8)], 4.2); p.disc(17, 7, 5.0); p.fill([(16.4, 7.6), (19.6, .6), (23.6, 4.6)], 0); p.disc(17.4, 6.6, 1.9, 0)
    p.disc(7, 17, 4.2); p.disc(7, 17, 1.7, 0)
@icon
def dealer(p):
    p.fill(soft([(3.6, 11), (5.8, 5.4), (18.2, 5.4), (20.4, 11)], 1.6)); p.rect(2.4, 10, 19.2, 7.6, 2); p.fill(soft([(6.1, 10.2), (7.3, 7.2), (16.7, 7.2), (17.9, 10.2)], .7), 0)
    p.rect(4, 15.6, 4, 4.6, 1.2); p.rect(16, 15.6, 4, 4.6, 1.2); p.disc(6.2, 13.6, 1.35, 0); p.disc(17.8, 13.6, 1.35, 0)
@icon
def clothes(p):
    p.fill(soft([(8.4, 3.6), (2.2, 7.2), (4.4, 12), (6.9, 10.9), (6.9, 20.4), (17.1, 20.4), (17.1, 10.9), (19.6, 12), (21.8, 7.2), (15.6, 3.6)], .9)); p.disc(12, 3.2, 3.0, 0)
@icon
def market(p):
    p.fill(soft([(4.6, 8.2), (19.4, 8.2), (20.6, 20.8), (3.4, 20.8)], 1.6)); p.line([(8.4, 11), (8.4, 6.8)] + arc(12, 6.8, 3.6, -90, 90, 30) + [(15.6, 11)], 1.9)
    p.line([(8.4, 9.4), (8.4, 11.6)], 1.9, 0); p.line([(15.6, 9.4), (15.6, 11.6)], 1.9, 0)
@icon
def food(p):
    for x in (5.2, 7.6, 10): p.line([(x, 3.6), (x, 8.4)], 1.5)
    p.line([(5.2, 8.6)] + arc(7.6, 8.4, 2.4, -90, -270, 20) + [(10, 8.6)], 1.5); p.line([(7.6, 9.6), (7.6, 20.4)], 2.2)
    p.fill(soft([(14.6, 13.4), (14.6, 8), (17.6, 3), (17.9, 3), (17.9, 13.4)], 1)); p.line([(17, 12), (17, 20.4)], 2.2)
@icon
def club(p): p.line([(8.8, 17.6), (8.8, 5.6), (19, 3.6), (19, 15.6)], 2.2); p.fill([(8.8, 5), (19, 3), (19, 7.4), (8.8, 9.4)]); p.disc(6.4, 17.8, 3.4); p.disc(16.6, 15.8, 3.4)
@icon
def police(p):
    p.fill(bez((12, 2), (9.4, 4.6), (6, 5.2), (3.8, 5)) + bez((3.8, 5), (3.4, 13.4), (6, 19.4), (12, 22.2)) + bez((12, 22.2), (18, 19.4), (20.6, 13.4), (20.2, 5)) + bez((20.2, 5), (18, 5.2), (14.6, 4.6), (12, 2)))
    p.fill(star(12, 11.8, 5.3), 0)
@icon
def hospital(p): p.rect(8.7, 3, 6.6, 18, 1.3); p.rect(3, 8.7, 18, 6.6, 1.3)
@icon
def fuel(p):
    p.rect(4, 3, 10.6, 18, 1.6); p.rect(6.2, 5.4, 6.2, 5, .6, 0); p.line([(3, 21), (15.6, 21)], 1.8)
    p.line([(15, 12.2), (16.4, 12.2), (17.6, 13.4), (17.6, 17)] + arc(19, 17, 1.4, -90, -270, 16) + [(20.4, 9), (17.4, 5.4)], 1.6); p.rect(18, 8, 3.2, 3.6, .8)
@icon
def landmark(p): p.fill(soft([(12, 2.6), (21.4, 12), (12, 21.4), (2.6, 12)], 1.6)); p.fill(soft([(12, 7.4), (16.6, 12), (12, 16.6), (7.4, 12)], .8), 0)
@icon
def boat(p): p.line([(11.4, 2.8), (11.4, 15)], 1.6); p.fill(bez((12.8, 3.4), (18.4, 7), (19.2, 11), (18.8, 13.8)) + [(12.8, 13.8)]); p.fill(bez((10, 5.6), (6.4, 9), (5.4, 12), (5.4, 13.8)) + [(10, 13.8)]); p.fill(soft([(2.6, 15.8), (21.4, 15.8), (18.4, 20.8), (6, 20.8)], 1.4))
@icon
def lighthouse(p):
    p.fill(soft([(9.4, 9), (14.6, 9), (16.6, 21), (7.4, 21)], .5)); p.rect(9, 4.6, 6, 4.8, .8); p.fill(soft([(8.4, 4.8), (12, 1.8), (15.6, 4.8)], .4)); p.rect(8, 13.6, 8.4, 2.2, 0, 0)
    p.line([(6.6, 6.6), (2.8, 5.2)], 1.5); p.line([(17.4, 6.6), (21.2, 5.2)], 1.5); p.line([(6.4, 8.6), (2.8, 9.4)], 1.5); p.line([(17.6, 8.6), (21.2, 9.4)], 1.5)
@icon
def tree(p):
    p.line(bez((12.6, 21.4), (11, 16), (11.6, 12), (12.6, 9)), 2.2)
    for a in ((3, 11.4, 6, 4.6), (5.2, 4, 9.6, 3.4), (12.6, 1.6, 14.4, 5), (20.6, 4.6, 16, 3.6), (21.6, 12, 18.6, 5)): p.fill(bez((12.6, 9), (a[2], a[3]), (a[0], a[1])) + bez((a[0], a[1]), ((a[2] + 12.6) / 2, (a[3] + 11) / 2 + 1.4), (12.6, 9)))
@icon
def mission(p): p.fill(soft([(12, 1.8), (22.2, 12), (12, 22.2), (1.8, 12)], 1.8)); p.rect(10.7, 6.6, 2.6, 7, 1.3, 0); p.disc(12, 16.8, 1.6, 0)
@icon
def waypoint(p): p.fill(arc(12, 9.4, 7.4, -118, 118) + [(12, 22.4)]); p.disc(12, 9.4, 3.1, 0)
@icon
def target(p): p.fill(soft([(12, 3), (21, 12), (12, 21), (3, 12)], 1.4))
@icon
def arrow(p): p.fill(soft([(12, 1.8), (20.6, 21.4), (12, 16.6), (3.4, 21.4)], 1.1))
@icon
def chevron(p): p.line([(8.6, 4.6), (16, 12), (8.6, 19.4)], 2.4)
@icon
def camera(p): p.fill(soft([(2.4, 6.4), (7.4, 6.4), (9, 4), (15, 4), (16.6, 6.4), (21.6, 6.4), (21.6, 20), (2.4, 20)], 1.4)); p.disc(12, 13, 4.6, 0); p.disc(12, 13, 2.6)

# --- state
@icon
def star_full(p): p.fill(soft(star(12, 12.8, 10.6, .47), 1.1))
@icon
def star_line(p): p.fill(soft(star(12, 12.8, 10.6, .47), 1.1)); p.fill(soft(star(12, 12.8, 7.9, .47), .8), 0)
@icon
def heart(p): p.fill(bez((12, 21), (2, 13.6), (1, 8), (3.6, 5)) + bez((3.6, 5), (6.4, 2.2), (10.6, 3.2), (12, 7)) + bez((12, 7), (13.4, 3.2), (17.6, 2.2), (20.4, 5)) + bez((20.4, 5), (23, 8), (22, 13.6), (12, 21)))
@icon
def bolt(p): p.fill(soft([(13.6, 1.8), (4.6, 13.6), (11, 13.6), (9.8, 22.2), (19.4, 9.8), (12.8, 9.8)], .7))
@icon
def eye(p): p.fill(bez((1.6, 12), (6, 4.6), (18, 4.6), (22.4, 12)) + bez((22.4, 12), (18, 19.4), (6, 19.4), (1.6, 12))); p.disc(12, 12, 4.3, 0); p.disc(12, 12, 2.3)
@icon
def clock(p): p.ring(12, 12, 9, 2.1); p.line([(12, 6.8), (12, 12.2), (15.6, 14.2)], 2)
@icon
def money(p): p.rect(1.8, 5.4, 20.4, 13.2, 2.2); p.disc(12, 12, 3.7, 0); p.disc(12, 12, 1.7); p.disc(5.4, 12, 1.1, 0); p.disc(18.6, 12, 1.1, 0)
@icon
def info(p): p.disc(12, 12, 10); p.disc(12, 7.4, 1.5, 0); p.rect(10.8, 10.4, 2.4, 7.4, 1.2, 0)
@icon
def check(p): p.line([(4.6, 12.6), (9.8, 17.8), (19.4, 6.8)], 2.8)
@icon
def warning(p): p.fill(soft([(12, 2.4), (22.4, 20.8), (1.6, 20.8)], 2)); p.rect(10.8, 8.4, 2.4, 6.6, 1.2, 0); p.disc(12, 17.6, 1.4, 0)
@icon
def cross(p): p.line([(5.6, 5.6), (18.4, 18.4)], 2.5); p.line([(18.4, 5.6), (5.6, 18.4)], 2.5)
@icon
def lock(p): p.rect(4.4, 10.4, 15.2, 11, 2); p.line([(7.8, 11), (7.8, 7.6)] + arc(12, 7.4, 4.2, -90, 90, 30) + [(16.2, 11)], 2.1); p.disc(12, 15.2, 1.6, 0); p.rect(11.2, 15.4, 1.6, 3.2, .6, 0)
@icon
def flag(p): p.line([(5.4, 3), (5.4, 21.4)], 2.1); p.fill([(6, 4)] + bez((6, 4), (10, 1.8), (14, 6.4), (20, 4)) + bez((20, 14), (14, 16.4), (10, 11.8), (6, 14)))
@icon
def car_side(p):
    p.fill(soft([(1.6, 17), (1.6, 12.6), (5, 11.4), (8.6, 6.8), (15.6, 6.8), (19, 11.4), (22.4, 12.6), (22.4, 17)], 1.3)); p.fill(soft([(7.2, 11.2), (9.4, 8.4), (11.4, 8.4), (11.4, 11.2)], .4), 0); p.fill(soft([(12.8, 11.2), (12.8, 8.4), (15, 8.4), (17, 11.2)], .4), 0)
    for x in (6.6, 17.4): p.disc(x, 17, 3.1, 0); p.disc(x, 17, 2.2)
@icon
def paint(p): p.rect(3, 3.4, 15, 6.4, 1.4); p.line([(18, 6.6), (21, 6.6), (21, 12), (11.6, 13.2), (11.6, 15.6)], 1.7); p.rect(9.8, 15, 3.6, 7, 1)
@icon
def person(p): p.disc(12, 7, 4.4); p.fill([(3.6, 21.4)] + bez((3.6, 21.4), (3.8, 13.4), (20.2, 13.4), (20.4, 21.4)))
@icon
def speech(p): p.rect(2.4, 3.6, 19.2, 13.4, 3); p.fill([(6.4, 16), (6.4, 21.6), (12.6, 16)])

# --- menu
@icon
def play(p): p.fill(soft([(6.4, 3.4), (20.2, 12), (6.4, 20.6)], 1.5))
@icon
def map(p):
    p.fill(soft([(2.4, 6), (8.4, 3.4), (8.4, 18.4), (2.4, 21)], .8)); p.fill(soft([(9.6, 3.4), (14.4, 5.8), (14.4, 20.8), (9.6, 18.4)], .5)); p.fill(soft([(15.6, 5.8), (21.6, 3.2), (21.6, 18.2), (15.6, 20.8)], .8))
@icon
def list(p):
    for y in (5.6, 12, 18.4): p.disc(4.4, y, 1.7); p.line([(9, y), (20.6, y)], 2.4)
@icon
def save(p): p.line([(12, 3.4), (12, 14)], 2.3); p.line([(7.2, 9.6), (12, 14.4), (16.8, 9.6)], 2.3); p.line([(3.8, 14.8), (3.8, 20.2), (20.2, 20.2), (20.2, 14.8)], 2.3)
@icon
def settings(p):
    for y, x in ((5.6, 15.6), (12, 8), (18.4, 13.4)): p.line([(3.2, y), (20.8, y)], 1.9); p.disc(x, y, 3.4, 0); p.disc(x, y, 2.6)
@icon
def keyboard(p):
    p.box(1.6, 5, 20.8, 14, 2.6, 1.8)
    for x in (5.6, 9.2, 12.8, 16.4): p.rect(x, 8.6, 2, 2, .4)
    p.rect(5.6, 12, 2, 2, .4); p.rect(16.4, 12, 2, 2, .4); p.rect(9.2, 12, 5.6, 2, .4); p.rect(7.6, 15, 8.8, 1.5, .4)
@icon
def exit(p): p.line([(13.4, 3.4), (4.4, 3.4), (4.4, 20.6), (13.4, 20.6)], 2.2); p.line([(10, 12), (20.6, 12)], 2.2); p.line([(16.4, 7.6), (20.8, 12), (16.4, 16.4)], 2.2)
@icon
def back(p): p.line([(20, 12), (4.4, 12)], 2.3); p.line([(10.4, 5.8), (4.2, 12), (10.4, 18.2)], 2.3)
@icon
def screen(p): p.box(1.8, 3.4, 20.4, 14, 2.2, 1.9); p.line([(8, 20.8), (16, 20.8)], 2); p.line([(12, 17.4), (12, 20.6)], 2)
@icon
def sound(p): p.fill(soft([(2.6, 8.6), (6.8, 8.6), (12.4, 3.8), (12.4, 20.2), (6.8, 15.4), (2.6, 15.4)], 1)); p.line(arc(12.4, 12, 4.6, 48, 132, 20), 1.9); p.line(arc(12.4, 12, 8.6, 48, 132, 24), 1.9)
@icon
def mouse(p): p.box(5.6, 2, 12.8, 20, 6.4, 1.9); p.line([(12, 6.4), (12, 9.6)], 2)
@icon
def game(p):
    p.fill(bez((6, 6.2), (1.6, 6.6), (.4, 19.6), (3.8, 19.6)) + bez((3.8, 19.6), (6.4, 19.6), (6.6, 15.8), (9, 15.8)) + bez((15, 15.8), (17.4, 15.8), (17.6, 19.6), (20.2, 19.6)) + bez((20.2, 19.6), (23.6, 19.6), (22.4, 6.6), (18, 6.2)))
    p.line([(7.6, 8.8), (7.6, 12.6)], 1.5, 0); p.line([(5.7, 10.7), (9.5, 10.7)], 1.5, 0); p.disc(15.2, 12, 1.15, 0); p.disc(17.6, 9.6, 1.15, 0)
@icon
def plus(p): p.line([(12, 4), (12, 20)], 2.5); p.line([(4, 12), (20, 12)], 2.5)
@icon
def minus(p): p.line([(4, 12), (20, 12)], 2.5)

# --- sky, for the clock line
@icon
def sky_clear(p):
    p.disc(12, 12, 4.6)
    for a in range(0, 360, 45): p.line([arc(12, 12, 7.6, a, a, 1)[0], arc(12, 12, 9.8, a, a, 1)[0]], 1.8)
def cloud(p, y=0.0, v=255): p.disc(7.4, 14 + y, 4.2, v); p.disc(12.6, 10.6 + y, 5.4, v); p.disc(17.6, 14.4 + y, 3.8, v); p.rect(7.4, 12 + y, 10.2, 6.2, 0, v)
@icon
def sky_cloud(p): cloud(p, .6)
@icon
def sky_part(p):
    p.disc(16.6, 7.6, 3.6)
    for a in (-45, 0, 45, 90, 135): p.line([arc(16.6, 7.6, 5.4, a, a, 1)[0], arc(16.6, 7.6, 6.8, a, a, 1)[0]], 1.4)
    p.disc(7.2, 15.4, 5.0, 0); p.disc(11.4, 12.4, 5.8, 0); p.disc(15.4, 15.8, 4.6, 0); p.disc(7.2, 15.4, 3.8); p.disc(11.4, 12.4, 4.6); p.disc(15.4, 15.8, 3.4); p.rect(7.2, 14, 8.2, 5.2)
@icon
def sky_rain(p):
    cloud(p, -3)
    for x in (7.6, 12.2, 16.8): p.line([(x + .5, 17.8), (x - .7, 21.4)], 1.7)
@icon
def sky_storm(p): cloud(p, -3); p.fill([(12.6, 12.4), (8.8, 18.4), (11.6, 18.4), (10.4, 23), (15.4, 16.6), (12.6, 16.6), (14.4, 12.4)], 0); p.fill([(12.8, 13.4), (9.9, 17.8), (12.4, 17.8), (11.4, 21.8), (14.6, 17.2), (12.2, 17.2), (13.6, 13.4)])
@icon
def sky_moon(p): p.disc(12, 12, 8.8); p.disc(16.2, 8.6, 7.4, 0)


def save(name, mask, rgb=(255, 255, 255)):
    im = Image.new("RGBA", mask.size, rgb + (0,)); im.putalpha(mask); im.save(os.path.join(OUT, name + ".png"))


def logo_mark(size=512):
    """The mark: the sun going down behind a sail (Vela means sail). Bands of the sea cut the lower half."""
    p = Pen(size, 100.0); p.disc(50, 50, 44)
    for y, h in ((61, 1.8), (68.5, 2.6), (84.5, 3.8)): p.rect(0, y, 100, h, 0, 0)
    main = bez((57, 12), (48, 34), (45.5, 54), (46.5, 73)) + bez((46.5, 73), (60, 75), (72, 74.6), (83, 71)) + bez((83, 71), (79, 48), (70, 27), (57, 12))
    jib = bez((44.4, 27), (35, 44), (28, 58), (24, 69)) + bez((24, 69), (31, 71.6), (37, 72.4), (43, 72.8)) + bez((43, 72.8), (41.4, 56), (42.4, 42), (44.4, 27))
    for q in (main, jib): p.fill(q, 0); p.line(q, 5.2, 0)
    for q in (main, jib): p.fill(q)
    p.rect(0, 74.8, 100, 3.2, 0, 0); return p.mask()


GLYPH = {  # monoline capitals, height 1, y down; each: width, strokes
    "P": (.62, [[(0, 1), (0, 0), (.36, 0)] + arc(.36, .27, .27, 0, 180, 30) + [(0, .54)]]),
    "R": (.64, [[(0, 1), (0, 0), (.36, 0)] + arc(.36, .27, .27, 0, 180, 30) + [(0, .54)], [(.34, .54), (.64, 1)]]),
    "O": (.92, [arc(.46, .5, .5, 0, 360, 80)]),
    "J": (.46, [[(.46, 0), (.46, .74)] + arc(.23, .74, .26, 90, 235, 30)]),
    "E": (.56, [[(.56, 0), (0, 0), (0, 1), (.56, 1)], [(0, .5), (.46, .5)]]),
    "C": (.82, [arc(.5, .5, .5, 44, -224, 70)]),
    "T": (.68, [[(0, 0), (.68, 0)], [(.34, 0), (.34, 1)]]),
    "S": (.6, [arc(.31, .255, .255, 58, -180, 40) + arc(.31, .755, .245, 0, 238, 40)]),
    "U": (.74, [[(0, 0), (0, .63)] + arc(.37, .63, .37, -90, -270, 40) + [(.74, 0)]]),
    "N": (.74, [[(0, 1), (0, 0), (.74, 1), (.74, 0)]]),
}


def word(text, h, weight, gap, slit=0.0):
    """A line of the wordmark: h pixels high, weight and gap relative to the height. slit: the horizon that cuts the letters."""
    k = 8; w = sum(GLYPH[c][0] + gap for c in text) - gap; pad = .06; W, H = round((w + 2 * pad) * h), round((1 + 2 * pad) * h); S = h * k
    im = Image.new("L", (W * k, H * k), 0); x = pad; e = weight / 2
    for c in text:
        gw, strokes = GLYPH[c]; cell = Image.new("L", (round(gw * S), round(S)), 0); d = ImageDraw.Draw(cell)
        for s in strokes:
            q = [np.array((e + a / gw * (gw - weight), e + b * (1 - weight))) for a, b in s]; curved = len(s) > 12
            q = [z for i, z in enumerate(q) if not i or np.linalg.norm(z - q[i - 1]) > 1e-6]; n = len(q) - 1
            for i in range(n):
                u = (q[i + 1] - q[i]) / np.linalg.norm(q[i + 1] - q[i]); v = np.array((-u[1], u[0])) * e
                def reach(j, k_):    # corners and straight ends go on by half the line width, curves end flat
                    if not 0 <= k_ < n: return 0 if curved and np.linalg.norm(q[j] - q[j - 1 if j else 1]) < .12 else e
                    t = (q[k_ + 1] - q[k_]) / np.linalg.norm(q[k_ + 1] - q[k_]); return e if abs(t @ u) < .9 else 0
                A, B = q[i] - u * reach(i, i - 1), q[i + 1] + u * reach(i + 1, i + 1); d.polygon([tuple(z * S) for z in (A + v, B + v, B - v, A - v)], fill=255)
                if i and reach(i, i - 1) == 0:
                    for g in (1, -1): d.polygon([tuple(z * S) for z in (q[i] - u * e * .02, q[i] + old * g, q[i] + v * g)], fill=255)
                old = v
        cell = cell.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7)); im.paste(cell, (round(x * S), round(pad * S))); x += gw + gap
    if slit: ImageDraw.Draw(im).rectangle((0, (pad + .64) * S, W * k, (pad + .64 + slit) * S), fill=0)
    return im.resize((W, H), Image.LANCZOS)


def main():
    masks = {}
    for name, f in I.items(): p = Pen(); f(p); masks[name] = p.mask(); save("T_UI_" + name, masks[name])
    save("T_UI_logo_mark", logo_mark())
    big = word("SUNSET", 220, .125, .34, .045); small = word("PROJECT", 56, .1, .95)
    for n, m in (("logo_sunset", big), ("logo_project", small)): save("T_UI_" + n, m); print(n, m.size)
    n = 256; y, x = np.mgrid[0:n, 0:n]; r = np.hypot(x - n / 2 + .5, y - n / 2 + .5) / (n / 2)
    save("T_UI_glow", Image.fromarray((255 * np.clip(1 - r, 0, 1) ** 2.2).astype("uint8")))
    v = np.hypot((x - n / 2 + .5) / (n / 2), (y - n / 2 + .5) / (n / 2)); save("T_UI_vignette", Image.fromarray((255 * np.clip((v - .55) / .86, 0, 1) ** 1.7).astype("uint8")))
    u, w = np.abs((x - n / 2 + .5) / (n / 2)), np.abs((y - n / 2 + .5) / (n / 2)); fx = np.clip((1 - u) / .75, 0, 1); save("T_UI_band", Image.fromarray((255 * fx * fx * (3 - 2 * fx) * np.clip(1 - w * w, 0, 1) ** 1.6).astype("uint8")))   # soft dark band behind words
    ring = np.clip(1 - np.abs(r - .8) / .2, 0, 1) ** 2; save("T_UI_ring", Image.fromarray((255 * ring).astype("uint8")))
    cell = 150; cols = 12; names = [*masks]; rows = (len(names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * cell + 420), (14, 20, 42)); d = ImageDraw.Draw(sheet)
    for i, k in enumerate(names): sheet.paste((255, 244, 230), (i % cols * cell + 11, i // cols * cell + 4), masks[k]); d.text((i % cols * cell + 11, i // cols * cell + 134), k, fill=(255, 150, 110)); sheet.paste((255, 200, 110), (i % cols * cell + 122, i // cols * cell + 4), masks[k].resize((24, 24), Image.LANCZOS))
    m = logo_mark().resize((360, 360), Image.LANCZOS); y0 = rows * cell + 30; sheet.paste((255, 107, 74), (40, y0), m); sheet.paste((255, 244, 230), (440, y0 + 40), small); sheet.paste((255, 244, 230), (424, y0 + 110), big)
    os.makedirs(os.path.join(OUT, "_tmp"), exist_ok=True); sheet.save(os.path.join(OUT, "_tmp", "sheet.png"))


if __name__ == "__main__": main()
