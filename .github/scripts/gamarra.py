#!/usr/bin/env python3
"""A year of GitHub contributions as Jirón Gamarra (Lima), in detailed pixel art.

Twelve galerías, one per month: floors = that month's contributions (square-root
scale), lit windows = share of the month's days with code; the month is on every
shop sign. The four busiest months become La Torre de Gamarra, GAMA, Yuyi and
El Rey. Cargadores pull their carts through the crowd and Línea 1 crosses behind.

Usage: gamarra.py <calendar.json> <out.svg>   (stdlib only)
"""
import json
import math
import os
import random
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import BAYER, FONT, shade  # noqa: E402

GW, GH, PX = 450, 160, 2
STREET = 126               # building base row (sidewalk starts here)
GF = 22                    # ground floor: month sign + shop
FH = 8                     # one floor
MAXF = 10
X0 = 8
WIDTHS = {"gama": 84, "torre": 56, "yuyi": 44, "rey": 40}   # GAMA takes a whole block
NARROW = 26
VIA = 46                   # Línea 1 deck top row
MESES = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SET", "OCT", "NOV", "DIC"]
SHOP_WORDS = ["POLOS", "JEANS", "TELAS", "BLUSAS", "TEXTIL", "GALERIA", "CALZADO", "VESTIDOS"]
SKIN = ["#8d5a3b", "#a0694a", "#7a4c33", "#b07a58", "#6e4430"]
HAIR = ["#1c1a1a", "#2b211c", "#3b2a20"]
CLOTH = ["#c0392b", "#2e86c1", "#f4d03f", "#ecf0f1", "#16a085", "#e2539a", "#7d3c98",
         "#e67e22", "#2b2d33", "#5d6d7e", "#a93226"]
WARM = ["#ffe9b0", "#fff4d6", "#ffd98a", "#fff0c2"]
COOL = ["#eaf6ff", "#d8eeff"]


# ── data ────────────────────────────────────────────────────────────────
def load(path):
    cal = json.load(open(path))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(date.fromisoformat(d["date"]), d["contributionCount"])
            for w in cal["weeks"] for d in w["contributionDays"]]
    last = days[-1][0]
    keys, y, m = [], last.year, last.month
    for _ in range(12):
        keys.append((y, m))
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    keys.reverse()
    ms = []
    for y, m in keys:
        ds = [c for d, c in days if (d.year, d.month) == (y, m)]
        ms.append({"m": m, "total": sum(ds), "active": sum(1 for c in ds if c), "days": len(ds)})
    return cal["totalContributions"], ms


# ── a pixel canvas that serialises to one <path> per colour ─────────────
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.c = [[None] * w for _ in range(h)]

    def put(self, x, y, col):
        if col and 0 <= x < self.w and 0 <= y < self.h:
            self.c[y][x] = col

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.c[y][x]
        return None

    def rect(self, x, y, w, h, col):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, col)

    def text(self, s, x, y, col, scale=1):
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[" "])
            for r, row in enumerate(g):
                for c, bit in enumerate(row):
                    if bit == "1":
                        self.rect(cx + c * scale, y + r * scale, scale, scale, col)
            cx += (len(g[0]) + 1) * scale
        return cx - x - scale

    def line(self, x0, y0, x1, y1, col, thick=1):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for t in range(n + 1):
            x = round(x0 + (x1 - x0) * t / n)
            y = round(y0 + (y1 - y0) * t / n)
            for k in range(thick):
                self.put(x + k, y, col)

    def paths(self, ox=0, oy=0):
        """Horizontal runs merged vertically into rectangles, grouped by colour."""
        open_runs, boxes = {}, []
        for y in range(self.h):
            row = self.c[y]
            runs, x = [], 0
            while x < self.w:
                col = row[x]
                x2 = x
                while x2 + 1 < self.w and row[x2 + 1] == col:
                    x2 += 1
                if col is not None:
                    runs.append((x, x2 - x + 1, col))
                x = x2 + 1
            nxt = {}
            for x, w, col in runs:
                key = (x, w, col)
                if key in open_runs:
                    b = open_runs[key]
                    b[3] += 1
                else:
                    b = [x, y, w, 1, col]
                    boxes.append(b)
                nxt[key] = b
            open_runs = nxt
        by = {}
        for x, y, w, h, col in boxes:
            by.setdefault(col, []).append(f"M{x + ox} {y + oy}h{w}v{h}h-{w}z")
        return "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in by.items())


def text_width(s, scale=1):
    return sum((len(FONT.get(ch, FONT[" "])[0]) + 1) * scale for ch in s) - scale


# ── sprites ─────────────────────────────────────────────────────────────
def person(cv, x, y, rnd, step=None, shirt=None):
    """A 5x16 pedestrian; step=None stands, True/False are two walking frames."""
    skin, hair = rnd.choice(SKIN), rnd.choice(HAIR)
    shirt = shirt or rnd.choice(CLOTH)
    pants = rnd.choice(["#2b2d33", "#34495e", "#1f2a44", "#5b4a3e", "#3d5a80"])
    woman = rnd.random() < .45
    cap = (not woman) and rnd.random() < .3
    # head
    if cap:
        cc = rnd.choice(["#c0392b", "#1f4fb5", "#2b2d33", "#f2f4f5"])
        cv.rect(x + 1, y, 3, 1, cc)
        cv.put(x + 4, y + 1, cc)
    else:
        cv.rect(x + 1, y, 3, 1, hair)
    cv.rect(x + 1, y + 1, 3, 3, skin)
    cv.put(x + 1, y + 1, hair)
    cv.put(x + 3, y + 2, shade(skin, .85))
    cv.put(x + 3, y + 3, shade(skin, .85))
    if woman:
        cv.rect(x, y, 1, 5, hair)
        cv.put(x + 1, y + 4, hair)
    # torso and arms
    sl = shade(shirt, .8)
    cv.rect(x + 1, y + 4, 3, 5, shirt)
    cv.rect(x + 3, y + 4, 1, 5, sl)
    cv.put(x, y + 5, shirt)
    cv.put(x + 4, y + 5, sl)
    arm = skin if rnd.random() < .7 else shirt
    if step is None or not step:
        cv.rect(x, y + 6, 1, 3, arm)
        cv.rect(x + 4, y + 6, 1, 3, shade(arm, .85))
    else:
        cv.rect(x, y + 6, 1, 2, arm)
        cv.rect(x + 4, y + 6, 1, 3, shade(arm, .85))
    if rnd.random() < .3:  # plastic bag
        cv.rect(x + 4, y + 8, 1, 3, rnd.choice(["#f2f4f5", "#2b2d33", "#c0392b", "#e2539a"]))
    # lower body
    if woman and rnd.random() < .35:
        sk = rnd.choice(["#d8cdb5", "#e2539a", "#2b2d33", "#7d3c98"])
        cv.rect(x + 1, y + 9, 3, 3, sk)
        legs = skin
        top = y + 12
    else:
        legs = pants
        cv.rect(x + 1, y + 9, 3, 2, legs)
        top = y + 11
    if step:          # legs apart
        cv.rect(x + 1, top, 1, y + 13 - top, legs)
        cv.rect(x + 3, top, 1, y + 13 - top, shade(legs, .85))
        cv.put(x, y + 13, legs)
        cv.put(x + 4, y + 13, legs)
        cv.put(x, y + 14, legs)
        cv.put(x + 4, y + 14, legs)
        cv.put(x, y + 15, "#151619")
        cv.put(x + 4, y + 15, "#151619")
    else:
        cv.rect(x + 1, top, 1, y + 15 - top, legs)
        cv.rect(x + 3, top, 1, y + 15 - top, shade(legs, .85))
        if top == y + 11:
            cv.put(x + 2, top, legs)
        cv.rect(x + 1, y + 15, 1, 1, "#151619")
        cv.rect(x + 3, y + 15, 1, 1, "#151619")


def figure(cv, x, y, rnd, flip=False, h=16, **kw):
    """A pedestrian facing either way, 15-17 px tall, feet on row y+15."""
    tmp = Canvas(5, 16)
    person(tmp, 0, 0, rnd, **kw)
    rows = list(range(16))
    if h == 17:
        rows = rows[:12] + [11] + rows[12:]
    elif h == 15:
        rows = rows[:11] + rows[12:]
    for r_, src in enumerate(rows):
        for c in range(5):
            cv.put(x + c, y + 16 - h + r_, tmp.c[src][4 - c if flip else c])


def kid(cv, x, y, rnd):
    """A 4x10 child, feet on row y+15."""
    y += 6
    skin, hair, shirt = rnd.choice(SKIN), rnd.choice(HAIR), rnd.choice(CLOTH)
    cv.rect(x + 1, y, 2, 1, hair)
    cv.rect(x + 1, y + 1, 2, 2, skin)
    cv.rect(x + 1, y + 3, 2, 3, shirt)
    cv.put(x, y + 3, shirt)
    cv.put(x + 3, y + 3, shirt)
    cv.rect(x, y + 4, 1, 2, skin)
    cv.rect(x + 3, y + 4, 1, 2, skin)
    cv.rect(x + 1, y + 6, 2, 1, rnd.choice(["#2b2d33", "#3d5a80", "#e2539a"]))
    cv.rect(x + 1, y + 7, 1, 2, skin)
    cv.rect(x + 2, y + 7, 1, 2, shade(skin, .85))
    cv.rect(x + 1, y + 9, 2, 1, "#f2f4f5")


def cargador_sprite(step, bands, rnd):
    """32x31, walking right: the cargador in front pulls with arms down on the
    handles at hip height; behind him the tilted hand cart with a tall load of
    plastic-wrapped rolls tied with rope, rising well above his head."""
    cv = Canvas(32, 31)
    TOP, BOT = 1, 22
    shine = "#f4f8fb"
    y, k = BOT, 0
    while y >= TOP + 2:
        hk = min(rnd.choice([4, 5, 5]), y - TOP + 1)
        shift = rnd.choice([-1, 0, 0, 1])
        hi, mid, lo, end = bands[k % len(bands)]
        card, hole = "#d8c49a", "#3b2f2a"
        for rr in range(hk):
            yy = y - hk + 1 + rr
            off = round((BOT - yy) * 0.2)
            xa, xb = 2 + off + (shift if shift < 0 else 0), 20 + off + shift
            trim = 1 if rr in (0, hk - 1) else 0
            if hk == 5 and rr == 2:
                xa -= 1                      # the roll bulges a little
            for x in range(xa + trim, xb - trim):
                c = hi if rr == 0 else (lo if rr == hk - 1 else mid)
                if rr == 1 and (x + 3 * k) % 6 == 0:
                    c = shine
                elif 0 < rr < hk - 1 and (x - yy) % 9 == 0 and rnd.random() < .45:
                    c = shine               # plastic wrap
                cv.put(x, yy, c)
            if 0 < rr < hk - 1:
                cv.put(xa, yy, lo)
            # round end of the roll, facing the viewer: rim, tube, dark core
            e0 = xb - 4
            endd = shade(end, .78)
            if rr == 0:
                row = [None, end, end, None]
            elif rr == hk - 1:
                row = [None, endd, endd, None]
            elif rr == 1:
                row = [end, "#ffffff", end if hk == 5 else card, endd]
            elif rr == 2:
                row = [end, card, hole, endd]
            else:
                row = [end, end, card, endd]
            for c_, col in enumerate(row):
                if col:
                    cv.put(e0 + c_, yy, col)
        y -= hk
        k += 1
    rope = "#efe6cc"
    cv.line(7, TOP + 2, 18, BOT - 1, rope)
    cv.line(16, TOP + 2, 5, BOT - 1, rope)
    yy = (TOP + BOT) // 2
    off = round((BOT - yy) * 0.2)
    for x in range(3 + off, 16 + off):
        if cv.get(x, yy):
            cv.put(x, yy, rope)
    for y in range(8, 14):               # white bags hanging at the back
        off = round((BOT - y) * 0.2)
        cv.put(1 + off, y, "#f2f4f5" if y % 3 else "#cfd4d8")
    # cart: red base plate, frame up to the handles, wheel
    cv.rect(2, 23, 19, 1, "#c0392b")
    cv.rect(2, 24, 19, 1, "#8e2a20")
    cv.line(9, 25, 23, 20, "#c0392b")
    cv.line(9, 26, 23, 21, "#8e2a20")
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            d = math.hypot(dx, dy)
            if d <= 3.2:
                cv.put(7 + dx, 27 + dy, "#151619" if d > 1.9 else ("#9aa0a7" if d > .7 else "#2b2d33"))
    # the cargador, 17 px tall like the crowd
    skin, X = "#8d5a3b", 24
    cv.rect(X, 13, 4, 1, "#d62f3c")       # bandana
    cv.put(X - 1, 14, "#d62f3c")
    cv.put(X - 1, 15, "#b8232f")
    cv.rect(X, 14, 4, 3, skin)
    cv.put(X, 14, "#d62f3c")
    cv.put(X + 2, 14, "#1c1a1a")          # eye
    cv.put(X + 4, 15, skin)               # nose
    cv.put(X, 16, shade(skin, .8))
    cv.rect(X, 17, 4, 5, "#2747b0")       # blue polo
    cv.rect(X + 1, 17, 2, 1, "#d62f3c")   # collar
    cv.put(X + 2, 19, "#f2d04a")          # logo
    cv.rect(X - 1, 17, 1, 2, "#1f3a8f")   # sleeve
    cv.rect(X - 1, 19, 1, 2, skin)        # arm straight down
    cv.rect(X - 2, 20, 2, 2, skin)        # hand on the handle, hip height
    cv.rect(X, 22, 4, 3, "#d8cdb5")       # light shorts
    cv.put(X, 22, "#bfb399")
    if step:
        cv.rect(X, 25, 1, 3, skin)
        cv.put(X - 1, 27, skin)
        cv.rect(X + 3, 25, 1, 2, skin)
        cv.put(X + 4, 27, skin)
        cv.rect(X - 2, 28, 2, 1, "#eeeeee")
        cv.rect(X + 4, 28, 2, 1, "#eeeeee")
    else:
        cv.rect(X + 1, 25, 1, 3, skin)
        cv.rect(X + 2, 25, 1, 3, shade(skin, .85))
        cv.rect(X + 1, 28, 3, 1, "#eeeeee")
    return cv


def train_sprite(rnd):
    cars, CL = 6, 46
    W = cars * (CL + 1) + 18
    cv = Canvas(W, 16)
    for k in range(cars):
        c0 = k * (CL + 1)
        if k in (0, 3):                       # pantograph
            cv.line(c0 + 18, 3, c0 + 22, 0, "#2a2d31")
            cv.line(c0 + 26, 3, c0 + 22, 0, "#2a2d31")
            cv.rect(c0 + 19, 0, 7, 1, "#2a2d31")
        cv.rect(c0 + 1, 3, CL - 2, 1, "#b9bec4")
        cv.rect(c0, 4, CL, 1, "#dfe3e6")
        cv.rect(c0, 5, CL, 1, "#f1f3f4")
        for off in range(CL):
            x = c0 + off
            door = 6 <= off < 12 or 34 <= off < 40
            for y in range(6, 10):
                if door:
                    c = "#5cb531"
                    if off in (8, 9, 36, 37) and y < 9:
                        c = "#20303f"
                    if off in (9, 37):
                        c = "#3f8a22" if y == 9 else c
                elif off % 7 == 0 or off < 2 or off >= CL - 2:
                    c = "#f1f3f4"
                else:
                    c = "#141a22" if y < 9 else "#f1f3f4"
                    if y == 6 and rnd.random() < .12:
                        c = "#2c3a4c"
                cv.put(x, y, c)
            if not door and off % 7 and 2 <= off < CL - 2 and rnd.random() < .35:
                cv.put(x, 8, rnd.choice(SKIN))           # passengers
                cv.put(x, 7, rnd.choice(HAIR))
        cv.rect(c0, 10, CL, 1, "#f1f3f4")
        cv.rect(c0, 11, CL, 1, "#5cb531")
        cv.rect(c0, 12, CL, 1, "#3f8a22")
        cv.rect(c0 + 1, 13, CL - 2, 1, "#3a3d42")
        for wx in (c0 + 4, c0 + 9, c0 + CL - 12, c0 + CL - 7):
            cv.rect(wx, 14, 3, 2, "#1d1f23")
    cab = [
        "ssssssggggg.......",
        "wwwwwgggggggg.....",
        "wwwwggkkkkkkgg....",
        "wkkwgkkqkkkkkkg...",
        "wkkwgkkkqkkkkkkg..",
        "wkkwgkkkkkkkkkkg..",
        "wwwwgGkkkkkkkkkgg.",
        "wwwggggggggggggyg.",
        "ggggggggggggggggg.",
        "GGGGGGGGGGGGGGGGG.",
        "uuuuuuuuuuuuuuu...",
        "..bbb.bbb.........",
    ]
    pal = {"s": "#b9bec4", "g": "#5cb531", "G": "#3f8a22", "w": "#f1f3f4", "k": "#141a22",
           "q": "#3d4c5e", "y": "#fff1b0", "u": "#3a3d42", "b": "#1d1f23"}
    x0 = cars * (CL + 1)
    for r, row in enumerate(cab):
        for c, ch in enumerate(row):
            if ch != ".":
                cv.put(x0 + c, 3 + r + (1 if r == 11 else 0), pal[ch])
    return cv


# ── scene ───────────────────────────────────────────────────────────────
def main(src, out):
    total, ms = load(src)
    rnd = random.Random(20261209)
    cv = Canvas(GW, GH)
    fg = [GH] * GW                      # top of the foreground skyline per column

    def put_fg(x, y, col):
        cv.put(x, y, col)
        if col and 0 <= x < GW and 0 <= y < fg[x]:
            fg[x] = y

    # sky rows (dithered patterns)
    sky = ["#5d6577", "#6f7688", "#848a99", "#9c9ea8", "#b3afb0", "#c8bdb3", "#d6c8b9"]
    sky_rows = []
    for y in range(GH):
        t = min(1, y / 110) * (len(sky) - 1)
        k = min(len(sky) - 2, int(t))
        sky_rows.append((k, min(16, int((t - k) * 16))))

    # panza de burro: soft lighter cloud bands
    for _ in range(5):
        cx, cy, w = rnd.randint(0, GW), rnd.randint(6, 40), rnd.randint(60, 140)
        for x in range(cx - w // 2, cx + w // 2):
            hh = int(3 * math.cos((x - cx) / (w / 2) * math.pi / 2) ** 2 * 2)
            for y in range(cy - hh, cy + 1):
                if (x + y) % 2 == 0 or y > cy - hh + 1:
                    cv.put(x, y, "#a4a8b2" if y > cy - hh + 1 else "#b4b7bf")

    # far city
    x = 0
    while x < GW:
        w, h = rnd.randint(10, 26), rnd.randint(30, 70)
        top = STREET - h
        base_c = rnd.choice(["#8c909c", "#959aa5", "#878a96", "#9a9ba3"])
        for xx in range(x, min(GW, x + w)):
            for y in range(top, STREET):
                c = base_c
                if (y - top) % 5 in (2, 3) and (xx - x) % 4 in (1, 2):
                    c = shade(base_c, .86)
                    if rnd.random() < .06:
                        c = "#c9b98a"
                cv.put(xx, y, c)
        if rnd.random() < .4:
            cv.rect(x + 2, top - 4, 3, 4, "#6e727c")
        x += w

    # Línea 1 viaduct, catenary
    for xx in range(GW):
        for dy, c in enumerate(["#c4c8cd", "#d9dce0", "#b8bcc1", "#9ea3a9", "#82878d", "#6c7176"]):
            cv.put(xx, VIA + dy, c)
        if xx % 3 == 0:
            cv.put(xx, VIA - 1, "#6f747a")
            cv.put(xx, VIA - 2, "#6f747a")
        cv.put(xx, VIA - 3, "#6f747a")
        cv.put(xx, VIA - 17, "#3a3d42")
    for px_ in range(20, GW, 64):
        cv.rect(px_, VIA + 6, 5, STREET - VIA - 6, "#a6abb1")
        cv.rect(px_ + 3, VIA + 6, 2, STREET - VIA - 6, "#8a8f95")
        cv.rect(px_ - 3, VIA + 6, 11, 2, "#7f848a")
    for px_ in range(8, GW, 42):
        cv.rect(px_, VIA - 20, 1, 17, "#4a4e54")
        cv.rect(px_, VIA - 19, 6, 1, "#4a4e54")

    background = [row[:] for row in cv.c]
    protect = []            # signs that cables and poles must never cross

    # ── galerías ────────────────────────────────────────────────────────
    peak_order = sorted(range(12), key=lambda i: -ms[i]["total"])
    iconic = {peak_order[0]: "torre", peak_order[1]: "gama", peak_order[2]: "yuyi", peak_order[3]: "rey"}
    top_total = ms[peak_order[0]]["total"] or 1
    lit_frac = [m["active"] / max(1, m["days"]) for m in ms]
    ws = [WIDTHS.get(iconic.get(i), NARROW) for i in range(12)]
    xs = [X0 + sum(ws[:i]) for i in range(12)]
    floors = [max(2, round(math.sqrt(ms[i]["total"] / top_total) * MAXF)) for i in range(12)]
    base = STREET - GF
    tops = [base - floors[i] * FH for i in range(12)]

    concrete = [("#a08b74", "#8b7763"), ("#94705f", "#7f5f50"), ("#b39a7c", "#9c856a"),
                ("#c9c2b6", "#b0a99d"), ("#a5786a", "#8e675a"), ("#8f8578", "#7a7166")]
    painted = [("#2f6fd1", "#2459ab"), ("#d6457a", "#b5355f"), ("#e08a2e", "#c2731f"),
               ("#3aa06b", "#2e8657"), ("#7d5ba6", "#664a8a")]
    glass = [("#4f7fae", "#3d6a96"), ("#5b97b8", "#4a82a1"), ("#6d8fa8", "#5a7b93")]
    sign_pal = [("#d62f3c", "#ffffff"), ("#ffffff", "#d62f3c"), ("#1f4fb5", "#ffffff"),
                ("#f2c230", "#a3201f"), ("#19a974", "#ffffff"), ("#2b2d33", "#f2c230"),
                ("#e2539a", "#ffffff")]
    kinds = ["concrete", "painted", "glass", "concrete", "painted", "concrete",
             "glass", "painted", "concrete", "painted", "glass", "concrete"]
    rnd.shuffle(kinds)
    blink = []

    def window(wx, wy, on, i):
        """6x6 window: frame, 4x4 glass, sill."""
        frame = "#d9d4ca"
        for yy in range(wy, wy + 5):
            put_fg(wx, yy, frame)
            put_fg(wx + 5, yy, frame)
        for xx in range(wx, wx + 6):
            put_fg(xx, wy, frame)
        for xx in range(wx - 1, wx + 7):
            put_fg(xx, wy + 5, "#ece7dc")
        if on:
            bg = rnd.choice(WARM + COOL)
            cv.rect(wx + 1, wy + 1, 4, 4, bg)
            r = rnd.random()
            if r < .4:   # someone sewing
                cv.rect(wx + 2, wy + 1, 2, 1, rnd.choice(HAIR))
                cv.rect(wx + 2, wy + 2, 2, 1, rnd.choice(SKIN))
                cv.rect(wx + 1, wy + 3, 4, 2, rnd.choice(CLOTH))
                cv.put(wx + 4, wy + 4, "#5d6066")
            elif r < .7:   # fluorescent tube and rolls of cloth
                cv.rect(wx + 1, wy + 1, 4, 1, "#ffffff")
                cv.rect(wx + 1, wy + 4, 4, 1, rnd.choice(CLOTH))
            if rnd.random() < .5:   # curtain
                cv.rect(wx + 1, wy + 1, 1, 4, rnd.choice(["#c0392b", "#2e86c1", "#e8d9b5", "#7d3c98", "#16a085"]))
            if rnd.random() < .06:
                blink.append((wx + 1, wy + 1))
        else:
            cv.rect(wx + 1, wy + 1, 4, 4, "#2c3442")
            cv.put(wx + 1, wy + 1, "#4a5870")
            cv.put(wx + 2, wy + 2, "#3a4558")
            if rnd.random() < .3:
                cv.rect(wx + 1, wy + 1, 4, 2, rnd.choice(["#5d4b4b", "#4b5d52", "#5a5470"]))

    def showroom(x0, BW, wy):
        cv.rect(x0 + 1, wy, BW - 2, 7, "#f4efe6")
        cv.rect(x0 + 1, wy, BW - 2, 1, "#fffdf3")
        for xx in range(x0 + 3, x0 + BW - 5, 6):
            top_c = rnd.choice(CLOTH[:8])
            body = "#e9dccb" if rnd.random() < .7 else "#3a3a3a"
            cv.rect(xx + 1, wy + 1, 2, 1, body)              # head
            cv.rect(xx, wy + 2, 4, 2, top_c)                 # polo with sleeves
            cv.put(xx - 1, wy + 3, body)                     # arms
            cv.put(xx + 4, wy + 3, body)
            if rnd.random() < .5:                            # dress
                cv.rect(xx, wy + 4, 4, 1, top_c)
                cv.rect(xx + 1, wy + 5, 2, 1, shade(top_c, .85))
            else:                                            # jean
                cv.rect(xx + 1, wy + 4, 2, 1, "#3d5a80")
                cv.put(xx + 1, wy + 5, "#3d5a80")
                cv.put(xx + 2, wy + 5, "#2f4766")
            cv.put(xx + 2, wy + 6, "#7a7a7a")
        for xx in range(x0 + 1, x0 + BW - 1, 12):
            cv.rect(xx, wy, 1, 7, "#5f646b")

    def vinyl_ad(x0, BW, y0, h):
        bg = rnd.choice(["#e2539a", "#19a974", "#f2c230", "#2f6fd1", "#ffffff"])
        ink = "#ffffff" if bg != "#ffffff" else "#d62f3c"
        cv.rect(x0 + 3, y0, BW - 6, h, bg)
        cv.rect(x0 + 3, y0, BW - 6, 1, shade(bg, .8))
        mx = x0 + 6
        skin, hair = rnd.choice(SKIN), rnd.choice(HAIR)
        cv.rect(mx, y0 + 3, 3, 1, hair)
        cv.rect(mx, y0 + 4, 3, 2, skin)
        cv.rect(mx - 1, y0 + 6, 5, h - 8, rnd.choice(["#2b2d33", "#c0392b", "#1f4fb5"]))
        word = rnd.choice(["MODA", "JEANS", "OFERTA", "POLOS", "NUEVO"])
        if text_width(word) < BW - 18:
            cv.text(word, mx + 7, y0 + 3, ink)
        for k in range(2):
            cv.rect(mx + 7, y0 + 10 + k * 3, rnd.randint(6, max(7, BW - 20)), 1, ink)

    def rooftop(x0, BW, ty):
        # black water tank
        tx = x0 + 3
        cv.rect(tx + 2, ty - 9, 3, 1, "#2b2d33")
        cv.rect(tx + 1, ty - 8, 5, 1, "#1d1e22")
        for yy in range(ty - 7, ty - 2):
            cv.rect(tx, yy, 7, 1, "#141519" if (yy % 2) else "#24262b")
            cv.put(tx + 6, yy, "#0c0d10")
        cv.rect(tx + 1, ty - 2, 1, 2, "#3a3d42")
        cv.rect(tx + 5, ty - 2, 1, 2, "#3a3d42")
        r = rnd.random()
        if r < .55:      # rebar waiting for the next floor, half a brick wall
            for xx in range(x0 + 12, x0 + BW - 2, 3):
                h = rnd.randint(5, 8)
                cv.rect(xx, ty - h, 1, h, "#6b4a35")
                cv.put(xx, ty - h, "#9a7454")
            if rnd.random() < .6:
                for yy in range(ty - 3, ty):
                    for xx in range(x0 + 12, x0 + BW - 2):
                        cv.put(xx, yy, "#b5654a" if (xx + (yy % 2) * 2) % 4 else "#d8c6b0")
        elif r < .8:     # antenna and a clothes line
            cv.rect(x0 + 14, ty - 14, 1, 14, "#202228")
            for k in (0, 3, 6):
                cv.rect(x0 + 12, ty - 13 + k, 5, 1, "#202228")
            for xx in range(x0 + 16, x0 + BW - 2):
                cv.put(xx, ty - 6, "#5b5b5b")
                if xx % 3 == 0:
                    cv.rect(xx, ty - 5, 2, 2, rnd.choice(CLOTH))

    def billboard(x0, BW, ty):
        """A big ad on stilts on the roof; returns its top."""
        pw, ph = BW - 2, 15
        px0, py0 = x0 + 1, ty - 5 - ph
        for sx_ in (px0 + 3, px0 + pw - 4):
            cv.rect(sx_, py0 + ph, 1, 5, "#3a3d42")
        cv.line(px0 + 3, ty - 1, px0 + pw - 4, py0 + ph, "#3a3d42")
        bg, ink = rnd.choice([("#f2c230", "#a3201f"), ("#d62f3c", "#ffffff"), ("#1f4fb5", "#f2c230"),
                              ("#19a974", "#ffffff")])
        cv.rect(px0, py0, pw, ph, "#2b2d33")
        cv.rect(px0 + 1, py0 + 1, pw - 2, ph - 2, bg)
        skin, hair = rnd.choice(SKIN), rnd.choice(HAIR)       # model
        cv.rect(px0 + 3, py0 + 3, 3, 1, hair)
        cv.rect(px0 + 3, py0 + 4, 3, 2, skin)
        cv.rect(px0 + 2, py0 + 6, 5, ph - 7, rnd.choice(["#ffffff", "#2b2d33", "#e2539a"]))
        word = next((w for w in ("REMATE", "OFERTA", "2X1", "SALE") if text_width(w) <= pw - 11), None)
        if word:
            cv.text(word, px0 + 9, py0 + 3, ink)
        cv.rect(px0 + 9, py0 + 10, pw - 12, 1, ink)
        cv.rect(px0 + 9, py0 + 12, max(2, pw - 16), 1, shade(bg, .75))
        for x in range(px0, px0 + pw, 4):                   # lamps
            cv.put(x + 1, py0 - 1, "#9aa0a7")
        protect.append((px0, py0 - 1, pw, ph + 1))
        return py0

    def rooftop_extra(x0, BW, ty, f):
        """Short galerías keep honest floors but get a busy roof; returns the new roof line."""
        top = ty
        if f <= 2:      # next floor half-built: columns, rebar, bricks, formwork
            oy = ty - FH
            for cx in (x0 + 1, x0 + BW // 2 - 1, x0 + BW - 3):
                cv.rect(cx, oy, 2, FH, "#a7a29a")
                cv.rect(cx + 1, oy, 1, FH, "#8f8a82")
                cv.rect(cx, oy - 4, 1, 4, "#6b4a35")
                cv.rect(cx + 1, oy - 3, 1, 3, "#7d573e")
            for yy in range(ty - 4, ty):
                for xx in range(x0 + 3, x0 + BW // 2 - 1):
                    cv.put(xx, yy, "#b5654a" if (xx + (yy % 2) * 2) % 4 else "#d8c6b0")
            cv.rect(x0 + BW // 2 + 1, oy + 2, BW // 2 - 4, 1, "#8a6a45")   # formwork plank
            for xx in range(x0 + BW // 2 + 2, x0 + BW - 3, 3):
                cv.rect(xx, oy + 3, 1, FH - 3, "#b38b5a")                  # props
            top = billboard(x0, BW, oy)
        elif rnd.random() < .5:
            top = billboard(x0, BW, ty)
        else:           # rooftop shed with a blue tarp and laundry
            sx_, sw = x0 + BW - 14, 12
            cv.rect(sx_, ty - 8, sw, 8, "#d9cdb4")
            cv.rect(sx_, ty - 8, sw, 1, "#bfb39a")
            cv.rect(sx_ - 1, ty - 10, sw + 2, 2, "#2e6fc0")
            cv.rect(sx_ - 1, ty - 10, sw + 2, 1, "#4f8de0")
            cv.rect(sx_ + 2, ty - 6, 3, 6, "#6b4a35")
            cv.rect(sx_ + 7, ty - 6, 3, 2, "#2c3442")
            for xx in range(x0 + 2, sx_ - 1):
                cv.put(xx, ty - 9, "#5b5b5b")
                if xx % 3 == 1:
                    cv.rect(xx, ty - 8, 2, rnd.randint(2, 4), rnd.choice(CLOTH))
            cv.rect(x0 + 1, ty - 10, 1, 10, "#3a3d42")
            top = ty - 10
        return top

    for i, mo in enumerate(ms):
        x0, BW, ty, f = xs[i], ws[i], tops[i], floors[i]
        kind = kinds[i]
        fac, fac_d = rnd.choice({"concrete": concrete, "painted": painted, "glass": glass}[kind])
        for y in range(ty, STREET):
            for x in range(x0, x0 + BW):
                c = fac
                if kind == "concrete" and rnd.random() < .05:
                    c = shade(fac, .93)
                put_fg(x, y, c)
            put_fg(x0, y, fac_d)
            put_fg(x0 + BW - 1, y, shade(fac, .9))
        cv.rect(x0, ty, BW, 2, shade(fac, 1.18))
        cv.rect(x0, ty + 2, BW, 1, shade(fac, .78))

        nshow = 0 if f <= 2 else (1 if f <= 5 else rnd.choice([1, 1, 2]))
        show = set(rnd.sample(range(min(f, 3)), nshow))
        nwin = (BW - 4) // 8
        marg = (BW - nwin * 8) // 2
        cells = [(k, w) for k in range(f) if k not in show for w in range(nwin)]
        lit = set(rnd.sample(cells, min(len(cells), round(len(cells) * lit_frac[i]))))
        for k in range(f):
            fy = base - (k + 1) * FH
            cv.rect(x0 + 1, fy, BW - 2, 1, shade(fac, .86))      # slab
            if k in show:
                showroom(x0, BW, fy + 1)
                continue
            if kind == "glass":
                for x in range(x0 + 1, x0 + BW - 1):
                    for y in range(fy + 1, fy + FH):
                        c = shade(fac, .82)
                        if (x - x0) % 4 == 0 or y == fy + FH - 1:
                            c = shade(fac, 1.15)
                        elif (x - y) % 23 < 3:
                            c = shade(fac, 1.3)      # sky reflection
                        cv.put(x, y, c)
                for w in range(nwin):
                    if (k, w) in lit:
                        wx = x0 + marg + w * 8 + 1
                        cv.rect(wx + 1, fy + 2, 4, 4, rnd.choice(WARM))
                        if rnd.random() < .4:
                            cv.rect(wx + 2, fy + 3, 2, 1, rnd.choice(SKIN))
                            cv.rect(wx + 1, fy + 4, 4, 2, rnd.choice(CLOTH))
                        if rnd.random() < .06:
                            blink.append((wx + 1, fy + 2))
            else:
                for w in range(nwin):
                    window(x0 + marg + w * 8 + 1, fy + 1, (k, w) in lit, i)
        if kind != "concrete" and f >= 6 and rnd.random() < .7:
            k = rnd.randint(3, f - 3)
            vinyl_ad(x0, BW, base - (k + 3) * FH + 2, 3 * FH - 3)
            protect.append((x0 + 2, base - (k + 3) * FH + 1, BW - 4, 3 * FH - 1))

        # shop: big sign with the month, rolled shutter, clothes inside
        sc, tc = sign_pal[(i * 3) % len(sign_pal)]
        protect.append((x0, base, BW, 13))
        cv.rect(x0 + 1, base, BW - 2, 13, sc)
        cv.rect(x0 + 1, base, BW - 2, 1, shade(sc, .75))
        cv.rect(x0 + 1, base + 12, BW - 2, 1, shade(sc, .7))
        mes = MESES[ms[i]["m"] - 1]
        mw = text_width(mes, 2)
        cv.text(mes, x0 + (BW - mw) // 2, base + 2, tc, 2)
        cv.rect(x0 + 1, base + 13, BW - 2, 2, "#8d9196")
        cv.rect(x0 + 1, base + 14, BW - 2, 1, "#6f7378")
        cv.rect(x0 + 1, base + 15, BW - 2, 7, "#2a2427")
        cv.rect(x0 + 2, base + 15, BW - 4, 1, "#8a8a8a")
        for x in range(x0 + 3, x0 + BW - 3):
            if rnd.random() < .78:
                c = rnd.choice(CLOTH)
                cv.rect(x, base + 16, 1, rnd.randint(3, 5), c)
        if BW > 30:
            mx = x0 + BW // 2
            cv.rect(mx, base + 15, 2, 1, "#d9cfc2")
            cv.rect(mx, base + 16, 2, 3, rnd.choice(CLOTH))
            cv.put(mx, base + 19, "#8a8a8a")
        cv.rect(x0 + 1, base + 21, BW - 2, 1, "#4a4446")
        if i not in iconic and f <= 4:
            ty = rooftop_extra(x0, BW, ty, f)
        rooftop(x0, BW, ty)

    # ── landmarks ───────────────────────────────────────────────────────
    def lit_cell(i, p=1.0):
        return rnd.random() < lit_frac[i] * p

    for i, kind in iconic.items():
        x0, BW, ty = xs[i], ws[i], tops[i]
        if kind == "torre":
            sb = BW // 4
            cw = BW - 2 * sb
            cx0 = x0 + sb
            torre_lit = {}
            for x in list(range(x0, cx0)) + list(range(cx0 + cw, x0 + BW)):
                for y in range(ty + 12, base):
                    r = (y - ty) % 4
                    c = "#8fa2b6" if r in (1, 2) else ("#b8c6d3" if r == 0 else "#6a7e93")
                    if r in (1, 2) and (x - x0) % 3 and torre_lit.setdefault(("s", (x - x0) // 3, (y - ty) // 4), lit_cell(i, .6)):
                        c = "#ffe9b0"
                    put_fg(x, y, c)
            for y in range(ty + 12, base):
                put_fg(x0, y, "#55697e")
                put_fg(x0 + BW - 1, y, "#55697e")
            cv.rect(x0, ty + 11, sb, 1, "#dfe6ec")
            cv.rect(cx0 + cw, ty + 11, sb, 1, "#dfe6ec")
            cyl = ["#2f4b66", "#3e5d7a", "#56789a", "#7da3c4", "#a9cbe6", "#d6ecfa", "#c8e2f5",
                   "#b5d6ef", "#8fb5d6", "#6a8fb2", "#4e7193", "#3b5876", "#2e465f"]
            waist = ty + (base - ty) // 2
            for y in range(ty, base):
                inset = 2 if abs(y - waist) <= 2 else 0
                for kx in range(inset, cw - inset):
                    c = cyl[kx * len(cyl) // cw]
                    if (y - ty) % 4 == 0:
                        c = shade(c, .75)
                    elif kx % 4 == 0:
                        c = shade(c, .9)
                    elif torre_lit.setdefault((kx // 4, (y - ty) // 4), lit_cell(i, .45)) and 2 < kx < cw - 3:
                        c = "#ffe9b0" if kx % 4 != 3 else "#f2cf86"
                    put_fg(cx0 + kx, y, c)
            cv.rect(cx0 + 2, waist - 3, cw - 4, 1, "#24384d")
            cv.rect(cx0 + 2, waist + 3, cw - 4, 1, "#24384d")
            ads = [("#1f4fb5", "#ffffff"), ("#e2539a", "#ffffff"), ("#19a974", "#ffffff"), ("#f2c230", "#2b2d33")]
            for k in range(4):                           # ads on the lower floors
                ay = base - 20 + (k // 2) * 10
                ax = cx0 + (k % 2) * (cw // 2)
                bg, ink = ads[k]
                cv.rect(ax, ay, cw // 2, 9, bg)
                cv.rect(ax + 2, ay + 2, 3, 5, rnd.choice(SKIN))
                cv.rect(ax + 6, ay + 3, cw // 2 - 8, 1, ink)
                cv.rect(ax + 6, ay + 5, cw // 2 - 10, 1, ink)
            protect.append((cx0, ty - 6, cw, 6))
            protect.append((cx0, base - 21, cw, 21))
            cv.rect(cx0, ty - 6, cw, 6, "#d4a63a")       # gold band with the name
            cv.rect(cx0, ty - 6, cw, 1, "#f0c95a")
            cv.rect(cx0, ty - 1, cw, 1, "#9c7420")
            name = "LA TORRE" if text_width("LA TORRE") <= cw - 2 else "TORRE"
            cv.text(name, cx0 + (cw - text_width(name)) // 2, ty - 6, "#5a3b10")
            mid = cx0 + cw // 2
            ch = 16
            for r_ in range(ch):                         # green cone
                half = round((cw / 2) * (1 - r_ / ch))
                for x in range(mid - half, mid + half):
                    c = "#2f7a3a" if x < mid - half // 3 else ("#47a355" if x < mid + half // 2 else "#5cbd68")
                    put_fg(x, ty - 7 - r_, c)
            for dx, dy in [(0, 0), (-1, 0), (0, -1), (-1, -1), (0, -2)]:
                put_fg(mid + dx, ty - 7 - ch + dy, "#e8c23a")
        elif kind == "gama":
            wing = BW // 6
            pl, pr = x0 + wing, x0 + BW - 1 - wing
            gama_lit = {}
            for y in range(ty, base):
                for x in list(range(x0, pl - 1)) + list(range(pr + 2, x0 + BW)):
                    c = "#cfcfcc" if (x - y // 2) % 9 > 1 else "#a7a7a3"
                    put_fg(x, y, c)
                for x in range(pl + 2, pr - 1):
                    c = "#2f4a55"
                    if (x - pl) % 5 == 0 or (y - ty) % 5 == 0:
                        c = "#6f8f99"
                    elif gama_lit.setdefault(((x - pl) // 5, (y - ty) // 5), lit_cell(i, .5)):
                        c = "#ffe2a0" if (y - ty) % 5 != 1 else "#fff4d6"
                    elif (x + y) % 31 < 3:
                        c = "#55737f"
                    put_fg(x, y, c)
                for x in (pl - 1, pl, pl + 1, pr - 1, pr, pr + 1):
                    put_fg(x, y, "#c8323a" if x in (pl, pr) else "#a3262d")
            mid = x0 + BW // 2
            for x in range(x0 - 2, x0 + BW + 3):            # arched roof
                t = (x - mid) / (BW / 2 + 2)
                yy = ty - 8 + round(t * t * 6)
                put_fg(x, yy, "#b8babd")
                put_fg(x, yy + 1, "#9a9c9f")
                put_fg(x, yy + 2, "#7c7e81")
                for y in range(yy + 3, ty):
                    if pl <= x <= pr:
                        put_fg(x, y, "#5d5f62")
            letters = (("G", "#d62f3c"), ("A", "#f2c230"), ("M", "#d6457a"), ("A", "#19a9a0"))
            sc_ = 3 if BW >= 70 else 2
            lw = sum((len(FONT[c][0]) + 1) * sc_ for c, _ in letters) - sc_
            lx = mid - lw // 2
            cv.rect(pl + 2, ty + 1, pr - pl - 3, 5 * sc_ + 6, "#1d2a30")
            protect.append((pl - 1, ty - 9, pr - pl + 3, 5 * sc_ + 16))
            lx_ = lx
            for c, col in letters:
                cv.text(c, lx + 1, ty + 5, shade(col, .6), sc_)   # shadow
                cv.text(c, lx, ty + 4, col, sc_)
                lx += (len(FONT[c][0]) + 1) * sc_
            cv.rect(pl + 2, base - 6, pr - pl - 3, 1, "#c8323a")  # entrance canopy
            cv.rect(pl + 2, base - 5, pr - pl - 3, 5, "#3b4a52")
            for x in range(pl + 4, pr - 2, 6):
                cv.rect(x, base - 5, 1, 5, "#9fb3bb")
        elif kind == "yuyi":
            cl = BW // 3
            c0 = x0 + (BW - cl) // 2
            for y in range(ty, base):
                for x in range(x0, x0 + BW):
                    r = (y - ty) % 8
                    c = "#e8dfcf" if r not in (2, 3, 4, 5) else "#6f7e8c"
                    if r in (2, 3, 4, 5) and (x - x0) % 6 == 0:
                        c = "#d6ccba"
                    elif r in (3, 4) and lit_cell(i, .4):
                        c = rnd.choice(WARM)
                    if x in (x0, x0 + BW - 1):
                        c = "#cbbfa9"
                    put_fg(x, y, c)
                for x in range(c0, c0 + cl):
                    put_fg(x, y, "#a5493a" if (y - ty) % 2 else "#7e3428")
                put_fg(c0, y, "#e8dfcf")
                put_fg(c0 + cl - 1, y, "#cbbfa9")
            cv.rect(c0 - 2, ty - 3, cl + 4, 3, "#e8dfcf")
            h = base - ty
            mid = x0 + BW // 2
            for t in range(-3, h):
                dx = round(max(0, t) * (BW // 2 - 2) / h)
                for w_ in range(3):
                    cv.put(mid - 2 - dx + w_, ty + t, "#2f8a4a" if w_ else "#226b38")
                    cv.put(mid + 1 + dx - w_ + 1, ty + t, "#3fa35c" if w_ else "#2f8a4a")
            sx, sy = x0 + BW - 12, base - 54
            protect.append((sx - 3, sy - 8, 15, 61))
            cv.rect(sx, sy - 7, 10, 7, "#ffffff")          # "Galería" plaque
            cv.rect(sx + 1, sy - 5, 8, 1, "#c0392b")
            cv.rect(sx + 1, sy - 3, 6, 1, "#c0392b")
            cv.rect(sx, sy, 10, 46, "#ffffff")
            cv.rect(sx, sy, 1, 46, "#c0392b")
            cv.rect(sx + 9, sy, 1, 46, "#c0392b")
            cv.rect(sx + 10, sy, 1, 46, "#8e2a20")
            for k, ch in enumerate("YUYI"):
                cv.text(ch, sx + 2, sy + 2 + k * 11, "#c0392b", 2)
            for k in range(5):                            # red arrow pointing down
                cv.rect(sx + k, sy + 46 + k, 10 - 2 * k, 1, "#c0392b")
            for y in range(sy, sy + 46, 11):
                cv.rect(sx - 2, y + 4, 2, 1, "#3a3d42")    # brackets
        elif kind == "rey":
            rey_lit = {}
            for y in range(ty, base):
                for x in range(x0, x0 + BW):
                    c = "#d8b84a" if (x // 2 + y // 2) % 2 else "#e3c55a"
                    if x % 4 == 0 or y % 4 == 0:
                        c = "#c9a63c"
                    r = (y - ty) % 8
                    col_ = (x - x0) % 8
                    if (x - x0) > 22 and r in (2, 3, 4, 5) and col_ in (1, 2, 3, 4, 5):
                        c = "#ffe9b0" if rey_lit.setdefault(((x - x0) // 8, (y - ty) // 8), lit_cell(i, .8)) else "#3a3f4a"
                        if col_ in (1, 5) or r == 2:
                            c = "#f4f1e6"            # white frame
                    elif r == 7 and (x - x0) > 22:
                        c = "#b7952f"
                    put_fg(x, y, c)
            sx, sy = x0 + 3, base - 54
            protect.append((sx - 3, sy - 10, 22, 64))
            protect.append((sx - 3, sy + 45, text_width("BIENVENIDOS") + 12, 9))
            for x in range(sx, sx + 18):                  # crown
                for y in range(sy - 5, sy - 1):
                    cv.put(x, y, "#e8c23a")
            for x in (sx, sx + 8, sx + 9, sx + 17):
                cv.rect(x, sy - 9, 1, 4, "#f2d04a")
            cv.rect(sx + 3, sy - 4, 12, 1, "#a3801f")
            cv.rect(sx, sy - 1, 18, 1, "#a3801f")
            for k in range(4):
                py = sy + k * 11
                cv.rect(sx, py, 18, 10, "#f6f5ee")
                cv.rect(sx, py + 10, 18, 1, "#9a9a92")
                cv.rect(sx + 17, py, 1, 10, "#cfcdc0")
            cv.text("EL", sx + 2, sy, "#1f8a4a", 2)
            for k, ch in enumerate("REY"):
                cv.text(ch, sx + 6, sy + 11 + k * 11, "#1f8a4a", 2)
            ay = sy + 46                                  # BIENVENIDOS arrow
            word = "BIENVENIDOS"
            aw = text_width(word) + 6
            cv.rect(sx - 2, ay, aw, 7, "#e8c23a")
            cv.rect(sx - 2, ay + 6, aw, 1, "#a3801f")
            cv.text(word, sx + 1, ay + 1, "#a3201f")
            for k in range(4):
                cv.rect(sx - 2 + aw + k, ay + k, 1, 7 - 2 * k, "#e8c23a")

    # vertical shop signs on the other galerías
    used_words = set()
    for i in range(12):
        if i in iconic:
            continue
        x0, BW, ty = xs[i], ws[i], tops[i]
        avail = base - ty - 4
        sc_ = 2
        fits = [w for w in SHOP_WORDS if len(w) * 11 + 2 <= avail]
        if not fits:
            sc_ = 1
            fits = [w for w in SHOP_WORDS if len(w) * 6 + 2 <= avail]
        if not fits:
            continue
        fresh = [w for w in fits if w not in used_words] or fits
        word = fresh[(i * 5) % len(fresh)]
        used_words.add(word)
        sc, tc = sign_pal[(i * 3 + 2) % len(sign_pal)]
        step_, sw_ = (11, 9) if sc_ == 2 else (6, 6)
        h = len(word) * step_ + 2
        sx = x0 + (BW - sw_ - 2 if i % 2 else 1)
        sy = base - 2 - h
        protect.append((sx - 1, sy - 1, sw_ + 3, h + 2))
        cv.rect(sx, sy, sw_, h, sc)
        cv.rect(sx + sw_, sy, 1, h, shade(sc, .6))
        cv.rect(sx, sy, sw_, 1, shade(sc, 1.2))
        for k, ch in enumerate(word):
            gw = len(FONT[ch][0]) * sc_
            cv.text(ch, sx + (sw_ - gw + 1) // 2, sy + 2 + k * step_, tc, sc_)

    for x in range(GW):
        for y in range(STREET):
            if cv.c[y][x] != background[y][x]:
                fg[x] = y
                break

    VENDORS = (150, 372)

    # ── street ──────────────────────────────────────────────────────────
    for y in range(STREET, GH):
        for x in range(GW):
            if y < STREET + 4:
                c = "#b4b0a8" if (x // 6 + (y - STREET) // 2) % 2 else "#a9a59d"
                if (x % 6 == 0):
                    c = "#96928a"
            elif y == STREET + 4:
                c = "#7d7972"
            else:
                c = "#9c978f" if ((x // 4) + (y // 3)) % 2 else "#918c84"
                if x % 4 == 0 or y % 3 == 0:
                    c = "#86827a"
            cv.put(x, y, c)
    for x in range(GW):
        for y in range(STREET + 5, GH):
            dx, dy = (x - 250) / 70, (y - 146) / 9
            d = dx * dx + dy * dy
            if 0.86 < d < 1.0:
                cv.put(x, y, "#d9b84a")

    # standing crowd, back to front
    folks = []
    for _ in range(16):                       # clusters around shop doors and stalls
        cx = rnd.randint(4, GW - 8)
        cy = rnd.choice([STREET - 12, STREET - 10, STREET - 8, STREET - 6, STREET - 3, STREET + 1])
        for _ in range(rnd.choice([1, 2, 3, 3, 4, 5, 6])):
            folks.append((cy + rnd.randint(-1, 2), max(0, min(GW - 5, cx + rnd.randint(-10, 10)))))
    for _ in range(10):                       # loners in the gaps
        folks.append((rnd.randint(STREET - 12, STREET + 3), rnd.randint(0, GW - 5)))
    folks = [(y, x) for y, x in folks
             if not any(abs(x - vx) < 16 and y > STREET - 6 for vx in VENDORS)]
    for y, x in sorted(folks):
        h = rnd.choice([15, 16, 16, 16, 17])
        figure(cv, x, y, rnd, flip=rnd.random() < .5, h=h)
        roll = rnd.random()
        if roll < .1:                         # a bundle carried on the shoulder
            col = rnd.choice(["#93c2ee", "#e58fb0", "#e6eaee"])
            cv.rect(x - 1, y + 16 - h - 2, 6, 2, col)
            cv.put(x + 4, y + 16 - h - 2, shade(col, .7))
        elif roll < .22:                      # a kid holding hands
            kid(cv, x + rnd.choice([-5, 6]), y, rnd)

    # food vendors with their carts and umbrellas
    for vx in VENDORS:
        vy = STREET + 21
        cv.rect(vx - 2, vy - 26, 1, 18, "#5b5b5b")
        for k, w in enumerate((8, 16, 22, 26)):
            for x in range(vx - 2 - w // 2, vx - 2 + w // 2):
                cv.put(x, vy - 31 + k, "#d62f3c" if ((x - vx) // 4) % 2 else "#ffffff")
        cv.put(vx - 2, vy - 32, "#5b5b5b")
        cv.rect(vx - 10, vy - 8, 16, 8, "#2e86c1")
        cv.rect(vx - 10, vy - 8, 16, 1, "#5dade2")
        cv.rect(vx - 8, vy - 6, 12, 3, "#ffffff")
        cv.rect(vx - 6, vy - 11, 4, 3, "#8a8f96")       # pot
        cv.rect(vx - 1, vy - 10, 3, 2, "#f4d03f")
        cv.rect(vx - 9, vy, 3, 2, "#151619")
        cv.rect(vx + 2, vy, 3, 2, "#151619")
        person(cv, vx + 7, vy - 14, rnd, shirt="#ffffff")

    # Larico: rooftop green neon on the tallest ordinary galería
    li = min((i for i in range(12) if i not in iconic), key=lambda i: tops[i])
    word = "LARICO"
    lw = text_width(word, 2) + 8
    lx = xs[li] + ws[li] // 2 - lw // 2
    ly = tops[li] - 24
    nc = Canvas(GW, GH)
    nc.rect(lx + 5, ly + 14, 1, 10, "#2b2d33")
    nc.rect(lx + lw - 6, ly + 14, 1, 10, "#2b2d33")
    nc.rect(lx, ly, lw, 14, "#0b3d24")
    nc.rect(lx, ly, lw, 1, "#25d366")
    nc.rect(lx, ly + 13, lw, 1, "#25d366")
    nc.rect(lx, ly, 1, 14, "#25d366")
    nc.rect(lx + lw - 1, ly, 1, 14, "#25d366")
    nc.text(word, lx + 4, ly + 2, "#9dffc4", 2)
    protect.append((lx - 3, ly - 3, lw + 6, 28))
    neon = (f'<rect x="{lx - 2}" y="{ly - 2}" width="{lw + 4}" height="18" fill="#25d366" opacity="0.18" shape-rendering="auto"/>'
            + nc.paths())

    # ── front layer: poles and cables ───────────────────────────────────
    front = Canvas(GW, GH)
    guard = [[False] * GW for _ in range(GH)]
    for gx, gy, gw, gh in protect:
        for yy in range(max(0, gy), min(GH, gy + gh)):
            for xx in range(max(0, gx), min(GW, gx + gw)):
                guard[yy][xx] = True

    def free(x, y):
        return not (0 <= x < GW and 0 <= y < GH) or not guard[y][x]
    cand = [xs[i] - 1 for i in range(1, 12) if i not in iconic and i - 1 not in iconic]
    cand = [c for c in cand if all(free(c + dx, y) for dx in range(-6, 9) for y in range(44, 50))
            and all(free(c + dx, y) for dx in range(3) for y in range(44, STREET))]
    poles = []
    for c in sorted(cand, key=lambda c: abs(c - GW / 2)):
        if all(abs(c - p) > 70 for p in poles):
            poles.append(c)
    poles = sorted(poles)[:5]
    for p in poles:
        front.rect(p, 44, 3, STREET + 2 - 44, "#5b524a")
        front.rect(p + 2, 44, 1, STREET + 2 - 44, "#463f39")
        front.rect(p - 6, 47, 15, 2, "#463f39")
        for k in (-5, 0, 6):
            front.rect(p + k, 45, 1, 2, "#d9d4ca")
    if poles and all(free(poles[0] + dx, y) for dx in range(3, 9) for y in range(58, 67)):
        front.rect(poles[0] + 3, 58, 6, 9, "#6a6f75")      # transformer
        front.rect(poles[0] + 4, 59, 4, 7, "#868b91")
    anchors = [-30] + poles + [GW + 30]
    for a, b in zip(anchors, anchors[1:]):
        for strand in range(2):
            y0 = 47 + strand * 2
            sag = 5 + strand * 2 + rnd.randint(0, 2)
            for x in range(max(0, a), min(GW, b)):
                t = (x - a) / (b - a)
                yy = round(y0 + sag * 4 * t * (1 - t))
                if free(x, yy):
                    front.put(x, yy, "#26272c")
    for p in poles:                                          # drops to the facades
        for _ in range(2):
            tx = p + rnd.randint(-40, 40)
            ty_ = rnd.randint(80, 100)
            n = max(abs(tx - p - 1), abs(ty_ - 50), 1)
            for t in range(n + 1):           # a drop ends where it meets a sign
                x_ = round(p + 1 + (tx - p - 1) * t / n)
                y_ = round(50 + (ty_ - 50) * t / n)
                if not free(x_, y_):
                    break
                front.put(x_, y_, "#2e2f35")

    # ── sprites in <defs> ───────────────────────────────────────────────
    defs = []
    train = train_sprite(rnd)
    train_w = train.w
    defs.append(f'<g id="train">{train.paths()}</g>')
    B = {
        "blue": ("#8db8ef", "#3d6fc4", "#2b4f91", "#c7dcf7"),
        "pink": ("#f6bfd3", "#e58fb0", "#b8667f", "#fde3ec"),
        "sky": ("#d4ebfd", "#93c2ee", "#6a9ccc", "#eef7ff"),
        "white": ("#ffffff", "#e6eaee", "#b9c0c7", "#ffffff"),
        "grey": ("#c3c8ce", "#9ba1a8", "#6d7279", "#e1e4e7"),
    }
    loads = [[B["white"], B["blue"], B["pink"], B["sky"], B["blue"], B["pink"], B["blue"]],
             [B["grey"]] * 7,
             [B["pink"], B["blue"], B["sky"], B["pink"], B["white"], B["blue"], B["sky"]],
             [B["sky"], B["white"], B["pink"], B["blue"], B["pink"], B["sky"], B["blue"]]]
    for k, ld in enumerate(loads):
        for fr in (0, 1):
            spr = cargador_sprite(fr == 0, ld, random.Random(k * 7 + 1))
            defs.append(f'<g id="c{k}{fr}">{spr.paths()}</g>')
    for k in range(10):
        for fr in (0, 1):
            pc = Canvas(5, 16)
            person(pc, 0, 0, random.Random(100 + k), step=(fr == 0))
            defs.append(f'<g id="w{k}{fr}">{pc.paths()}</g>')

    # train clip: only where nothing of the foreground stands in front
    clip = []
    x = 0
    while x < GW:
        x2 = x
        while x2 + 1 < GW and fg[x2 + 1] == fg[x]:
            x2 += 1
        if fg[x] > 0:
            clip.append(f"M{x} 0h{x2 - x + 1}v{fg[x]}h-{x2 - x + 1}z")
        x = x2 + 1

    blinks = "".join(f'<rect class="bl" x="{x}" y="{y}" width="4" height="4" fill="#2c3442" '
                     f'style="animation-delay:{rnd.uniform(0, 8):.1f}s"/>' for x, y in [b for b in blink if all(free(b[0] + dx, b[1] + dy) for dx in range(4) for dy in range(4))][:16])

    # title plate, away from the tallest tower
    title = Canvas(GW, 24)
    t1 = f"{total:,} CONTRIBUTIONS"
    t2 = "· JR. GAMARRA"
    w1, w2 = text_width(t1, 2), text_width(t2, 2)
    sw = w1 + 8 + w2
    peak_x = xs[peak_order[0]]
    px_ = 6 if peak_x > sw + 26 else GW - sw - 18
    title.text(t1, px_ + 6, 7, "#ffffff", 2)
    title.text(t2, px_ + 6 + w1 + 8, 7, "#f2d04a", 2)
    plate = (f'<rect x="{px_}" y="3" width="{sw + 12}" height="20" fill="#1c1f2b" opacity="0.8"/>'
             + title.paths())

    # sky patterns
    pats, sky_rects = {}, []
    y = 0
    while y < GH:
        y2 = y
        while y2 + 1 < GH and sky_rows[y2 + 1] == sky_rows[y]:
            y2 += 1
        k, lvl = sky_rows[y]
        pid = f"d{k}_{lvl}"
        if pid not in pats:
            cells = "".join(f'<rect x="{xx}" y="{yy}" width="1" height="1" fill="{sky[k + 1]}"/>'
                            for yy in range(4) for xx in range(4) if lvl > BAYER[yy][xx])
            pats[pid] = (f'<pattern id="{pid}" width="4" height="4" patternUnits="userSpaceOnUse">'
                         f'<rect width="4" height="4" fill="{sky[k]}"/>{cells}</pattern>')
        sky_rects.append(f'<rect x="0" y="{y}" width="{GW}" height="{y2 - y + 1}" fill="url(#{pid})"/>')
        y = y2 + 1

    # moving things
    carts = []
    specs = [(0, 60, -6, False), (1, 74, -40, True), (2, 66, -22, False), (3, 84, -63, True)]
    for k, (ld, dur, delay, left) in enumerate(specs):
        inner = f'<use href="#c{ld}0" class="fa"/><use href="#c{ld}1" class="fb"/>'
        if left:
            inner = f'<g transform="translate(32,0) scale(-1,1)">{inner}</g>'
        cy = GH - 32 - (k % 2) * 3
        carts.append(f'<g class="{"cl" if left else "cr"}" style="animation-duration:{dur}s;animation-delay:{delay}s">'
                     f'<g transform="translate(0,{cy})">{inner}</g></g>')
    walkers = []
    for k in range(10):
        dur = rnd.uniform(70, 140)
        cls = rnd.choice(["wr", "wl"])
        wy = rnd.randint(STREET - 1, STREET + 12)
        walkers.append(f'<g class="{cls}" style="animation-duration:{dur:.0f}s;animation-delay:-{rnd.uniform(0, dur):.0f}s">'
                       f'<g transform="translate(0,{wy})"><use href="#w{k}0" class="fa"/><use href="#w{k}1" class="fb"/></g></g>')
    walkers.sort(key=lambda s: int(s.split("translate(0,")[1].split(")")[0]))

    W, H = GW * PX, GH * PX
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"
     shape-rendering="crispEdges" aria-label="{total:,} GitHub contributions in the last year, drawn as Jirón Gamarra in Lima in pixel art: twelve galerías, one per month, whose floors are contributions and whose lit windows are days with code. La Torre de Gamarra, GAMA, Yuyi and El Rey stand for the busiest months. Cargadores pull their carts through the crowd and Línea 1 crosses behind.">
  <title>{total:,} contributions as Jirón Gamarra, Lima</title>
  <style>
    .train {{ animation: train 34s steps({GW + train_w}) infinite; }}
    .cr, .wr {{ animation-name: cr; animation-timing-function: steps({GW + 42}); animation-iteration-count: infinite; }}
    .cl, .wl {{ animation-name: cl; animation-timing-function: steps({GW + 42}); animation-iteration-count: infinite; }}
    .fa {{ animation: fa .45s steps(1) infinite; }}
    .fb {{ animation: fb .45s steps(1) infinite; }}
    .neon {{ animation: neon 5s steps(1) infinite; }}
    .bl {{ animation: bl 9s steps(1) infinite; }}
    @keyframes train {{ from {{ transform: translateX(-{train_w}px); }} to {{ transform: translateX({GW}px); }} }}
    @keyframes cr {{ from {{ transform: translateX(-42px); }} to {{ transform: translateX({GW}px); }} }}
    @keyframes cl {{ from {{ transform: translateX({GW}px); }} to {{ transform: translateX(-42px); }} }}
    @keyframes fa {{ 0% {{ opacity: 1; }} 50% {{ opacity: 0; }} }}
    @keyframes fb {{ 0% {{ opacity: 0; }} 50% {{ opacity: 1; }} }}
    @keyframes neon {{ 0%, 100% {{ opacity: 1; }} 90% {{ opacity: .35; }} 92% {{ opacity: 1; }} 94% {{ opacity: .4; }} }}
    @keyframes bl {{ 0% {{ opacity: 0; }} 75% {{ opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} .fb {{ opacity: 0; }} }}
  </style>
  <defs>{"".join(pats.values())}{"".join(defs)}
    <clipPath id="frame"><rect width="{GW}" height="{GH}"/></clipPath>
    <clipPath id="behind"><path d="{"".join(clip)}"/></clipPath></defs>
  <g transform="scale({PX})" clip-path="url(#frame)">
    {"".join(sky_rects)}
    {cv.paths()}
    <g clip-path="url(#behind)"><g class="train"><use href="#train" y="{VIA - 16}"/></g></g>
    {front.paths()}
    {blinks}
    <g class="neon">{neon}</g>
    {"".join(walkers)}
    {"".join(carts)}
    {plate}
  </g>
</svg>
'''
    open(out, "w").write(svg)
    print(f"{len(svg) // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
