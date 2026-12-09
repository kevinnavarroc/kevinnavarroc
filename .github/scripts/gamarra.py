#!/usr/bin/env python3
"""A year of GitHub contributions as Jirón Gamarra (Lima), in pixel art.

Twelve galerías, one per month: floors = that month's contributions,
lit windows = days of the month with code. Vertical signs carry the month.
Cargadores pull their carts through the crowd. Línea 1 crosses far behind.

Usage: gamarra.py <calendar.json> <out.svg>
"""
import json
import math
import os
import random
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import BAYER, FONT, shade, text_rects  # noqa: E402

GW, GH, PX = 225, 80, 4
STREET = 62            # building base
GF = 11                # ground floor: sign with the month + shop
FH = 4                 # floor: 3 rows + slab
MAXF = 10
X0 = 4
WIDTHS = {"gama": 42, "torre": 28, "yuyi": 22, "rey": 20}   # GAMA takes a whole block, as in real life
NARROW = 13
VIA = 27               # far viaduct row
MESES = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SET", "OCT", "NOV", "DIC"]
SHOP_WORDS = ["GALERIA", "POLOS", "JEANS", "MODA", "TEXTIL", "TELAS", "CALZADO", "VESTIDOS"]
SKIN = ["#8d5a3b", "#a0694a", "#7a4c33", "#b07a58"]
CLOTH = ["#c0392b", "#2e86c1", "#f4d03f", "#ecf0f1", "#16a085", "#e2539a", "#7d3c98", "#e67e22", "#2b2d33"]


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
    streak = best = 0
    for _, c in days:
        streak = streak + 1 if c else 0
        best = max(best, streak)
    return cal["totalContributions"], ms, best


def rle(rows, pal, ox=0, oy=0):
    out = []
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch == ".":
                c += 1
                continue
            c2 = c
            while c2 + 1 < len(row) and row[c2 + 1] == ch:
                c2 += 1
            out.append(f'<rect x="{ox + c}" y="{oy + r}" width="{c2 - c + 1}" height="1" fill="{pal[ch]}"/>')
            c = c2 + 1
    return "".join(out)


def text_grid(s, color):
    """Rows of a string in the 3x5 font, as sprite rows with 'X' for ink."""
    rows = [""] * 5
    for i, ch in enumerate(s):
        g = FONT.get(ch, FONT[" "])
        for r in range(5):
            rows[r] += g[r].replace("1", "X").replace("0", ".") + ("." if i < len(s) - 1 else "")
    return rows


def main(src, out):
    total, ms, streak = load(src)
    rnd = random.Random(8)
    grid = [[None] * GW for _ in range(GH)]

    def put(x, y, c):
        if 0 <= x < GW and 0 <= y < GH and c:
            grid[y][x] = c

    def stamp(rows, pal, ox, oy):
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch != ".":
                    put(ox + c, oy + r, pal[ch])

    # ── sky: grey Lima afternoon turning to dusk ────────────────────────
    sky = ["#5d6577", "#737a8a", "#8d919c", "#a7a7ad", "#bdb7b4", "#cfc3b8"]
    sky_rows = []
    for y in range(GH):
        t = min(1, y / 55) * (len(sky) - 1)
        k = min(len(sky) - 2, int(t))
        sky_rows.append((k, min(16, int((t - k) * 16))))

    # far city and the Línea 1 viaduct behind the galerías
    x = 0
    while x < GW:
        w, h = rnd.randint(5, 12), rnd.randint(10, 26)
        for xx in range(x, min(GW, x + w)):
            for y in range(STREET - h - 14, STREET):
                put(xx, y, "#9094a0" if (xx - x) % 4 else "#878b97")
        x += w
    for x in range(GW):
        put(x, VIA, "#a3a7ae")
        put(x, VIA + 1, "#7f838b")
        if x % 26 < 2:
            for y in range(VIA + 2, STREET):
                put(x, y, "#8a8e96")

    # ── galerías ────────────────────────────────────────────────────────
    peak = max(range(12), key=lambda i: ms[i]["total"])
    top = ms[peak]["total"] or 1
    concrete = [("#a08b74", "#8b7763"), ("#94705f", "#7f5f50"), ("#b39a7c", "#9c856a"),
                ("#7d6a5c", "#6a5a4e"), ("#c9c2b6", "#b0a99d"), ("#a5786a", "#8e675a")]
    glass = [("#4f7fae", "#3d6a96"), ("#5b97b8", "#4a82a1"), ("#6d8fa8", "#5a7b93")]
    painted = [("#2f6fd1", "#2459ab"), ("#d6457a", "#b5355f"), ("#e08a2e", "#c2731f"), ("#3aa06b", "#2e8657")]
    sign_pal = [("#d62f3c", "#ffffff"), ("#ffffff", "#d62f3c"), ("#1f4fb5", "#ffffff"),
                ("#f2c230", "#c0392b"), ("#19a974", "#ffffff"), ("#2b2d33", "#f2c230")]
    lit_cols = ["#ffe9b0", "#fff4d6", "#eaf6ff", "#d8eeff"]
    tops, blink = [], []
    by_size = sorted(range(12), key=lambda i: -ms[i]["total"])
    iconic = {by_size[0]: "torre", by_size[1]: "gama", by_size[2]: "yuyi", by_size[3]: "rey"}
    lit_frac = [m["active"] / max(1, m["days"]) for m in ms]
    ws = [WIDTHS.get(iconic.get(i), NARROW) for i in range(12)]
    xs = [X0 + sum(ws[:i]) for i in range(12)]
    kinds = ["glass", "concrete", "painted", "glass", "concrete", "painted",
             "concrete", "glass", "painted", "concrete", "glass", "concrete"]
    rnd.shuffle(kinds)
    for i, mo in enumerate(ms):
        x0, BW = xs[i], ws[i]
        nwin = (BW - 2) // 4
        f = max(2, round(math.sqrt(mo["total"] / top) * MAXF))
        ty = STREET - GF - f * FH
        tops.append(ty)
        kind = kinds[i]
        fac, fac_d = rnd.choice({"glass": glass, "concrete": concrete, "painted": painted}[kind])
        for x in range(x0, x0 + BW):
            for y in range(ty, STREET):
                put(x, y, fac)
        for y in range(ty, STREET):
            put(x0, y, fac_d)
            put(x0 + BW - 1, y, fac_d)
        for x in range(x0, x0 + BW):
            put(x, ty, shade(fac, 1.2))

        # one or two showroom floors full of mannequins, the rest are workshops
        show = set(rnd.sample(range(min(f, 3)), min(f, rnd.choice([1, 2]))))
        slots = [(k, w) for k in range(f) if k not in show for w in range(nwin)]
        lit_n = round(len(slots) * mo["active"] / max(1, mo["days"]))
        lit = set(rnd.sample(slots, min(lit_n, len(slots))))
        for k in range(f):
            wy = STREET - GF - (k + 1) * FH + 1
            if k in show:
                for x in range(x0 + 1, x0 + BW - 1):
                    for yy in range(3):
                        put(x, wy + yy, "#f3efe6")
                for mx in range(x0 + 2, x0 + BW - 2, 2):
                    put(mx, wy, "#d9cfc2")
                    c = rnd.choice(CLOTH[:8])
                    put(mx, wy + 1, c)
                    put(mx, wy + 2, c)
                continue
            for w in range(nwin):
                wx = x0 + 1 + w * 4 + (BW - 2 - nwin * 4) // 2
                if kind == "glass":
                    on = (k, w) in lit
                    for yy in range(3):
                        for xx in range(4 if w < nwin - 1 else 3):
                            c = rnd.choice(lit_cols) if on and xx < 3 else ("#8fb7d6" if (xx + yy + k) % 5 == 0 else shade(fac, .8))
                            put(wx + xx - 0, wy + yy, c if xx < 3 else fac_d)
                else:
                    on = (k, w) in lit
                    c = rnd.choice(lit_cols) if on else "#2f3442"
                    for yy in range(3):
                        for xx in range(3):
                            put(wx + xx, wy + yy, c if yy < 2 or not on else shade(c, .85))
                    if on and rnd.random() < .3:   # someone sewing
                        put(wx + 1, wy + 1, "#3b2a24")
                        put(wx + 1, wy + 2, "#3b2a24")
                if (k, w) in lit and rnd.random() < .07:
                    blink.append((wx, wy))
        # vinyl ad covering a couple of floors on glass and painted buildings
        if kind != "concrete" and f >= 6 and rnd.random() < .7:
            k = rnd.randint(3, f - 3)
            ay = STREET - GF - (k + 2) * FH + 1
            ac = rnd.choice(["#e2539a", "#19a974", "#f2c230", "#ffffff"])
            for x in range(x0 + 1, x0 + BW - 7):
                for y in range(ay, ay + 7):
                    put(x, y, ac)
            for x in range(x0 + 2, x0 + BW - 8):
                for y in range(ay + 1, ay + 6):
                    if rnd.random() < .35:
                        put(x, y, rnd.choice(["#ffffff", "#2b2d33", "#c0392b"]))

        # shop front: sign band + open shutter with clothes
        sc, tc = sign_pal[(i * 5) % len(sign_pal)]
        for x in range(x0 + 1, x0 + BW - 1):
            for y in range(STREET - GF, STREET - GF + 7):
                put(x, y, sc)
        mes = MESES[mo["m"] - 1]
        mw = sum(len(FONT[c][0]) + 1 for c in mes) - 1
        cx = x0 + (BW - mw) // 2
        for ch in mes:
            for rr, row in enumerate(FONT[ch]):
                for cc, bit in enumerate(row):
                    if bit == "1":
                        put(cx + cc, STREET - GF + 1 + rr, tc)
            cx += len(FONT[ch][0]) + 1
        for x in range(x0 + 1, x0 + BW - 1):
            for y in range(STREET - 4, STREET):
                put(x, y, "#3a3236")
        for x in range(x0 + 2, x0 + BW - 2):
            c = rnd.choice(CLOTH[:8])
            for y in range(STREET - 4, STREET - 1):
                if rnd.random() < .8:
                    put(x, y, c)

        # rooftop: black tank, rebar, antenna
        for x in range(x0 + 2, x0 + 5):
            for y in range(ty - 3, ty):
                put(x, y, "#141519")
        if rnd.random() < .6:
            for x in range(x0 + 8, x0 + BW - 1, 2):
                for y in range(ty - 3, ty):
                    put(x, y, "#5b4a3e")
        else:
            for y in range(ty - 7, ty):
                put(x0 + 12, y, "#202228")

    # cables across the street, in front of everything above street level
    for _ in range(4):
        xa, xb = rnd.randint(-20, GW), rnd.randint(-20, GW)
        if abs(xa - xb) < 40:
            xb = xa + 60
        ya, yb = rnd.randint(16, 40), rnd.randint(16, 40)
        sag = rnd.randint(3, 8)
        a, b = min(xa, xb), max(xa, xb)
        for x in range(max(0, a), min(GW, b)):
            t = (x - a) / (b - a)
            y = ya + (yb - ya) * t + sag * 4 * t * (1 - t)
            put(x, int(round(y)), "#3a3b42")

    # ── the four landmarks ─────────────────────────────────────────────
    def lit_cell(i):
        return rnd.random() < lit_frac[i]

    def font_at(text, x, y, color):
        for ch in text:
            for rr, row in enumerate(FONT[ch]):
                for cc, bit in enumerate(row):
                    if bit == "1":
                        put(x + cc, y + rr, color)
            x += len(FONT[ch][0]) + 1

    warm = ["#ffe9b0", "#fff4d6", "#ffd98a"]
    for i, kind in iconic.items():
        x0, ty, base, BW = xs[i], tops[i], STREET - GF, ws[i]
        if kind == "torre":
            # La Torre de Gamarra: glass cylinder, green cone, side glass blocks
            sb = BW // 4
            cw = BW - 2 * sb
            cx0 = x0 + sb
            for x in list(range(x0, cx0)) + list(range(cx0 + cw, x0 + BW)):
                for y in range(ty + 6, base):
                    c = "#93a6ba" if (y - ty) % 3 else "#6d8196"
                    if (y - ty) % 3 and lit_cell(i) and rnd.random() < .5:
                        c = rnd.choice(warm)
                    put(x, y, c)
                put(x, ty + 6, "#b7c6d4")
            for x in (x0, x0 + BW - 1):
                for y in range(ty + 6, base):
                    put(x, y, "#5d7187")
            cyl = ["#3e5d7a", "#56789a", "#7da3c4", "#a9cbe6", "#c8e2f5",
                   "#b5d6ef", "#8fb5d6", "#6a8fb2", "#4e7193", "#3b5876"]
            waist = ty + (base - ty) // 2
            for y in range(ty, base):
                for k in range(cw):
                    c = cyl[k * len(cyl) // cw]
                    if abs(y - waist) <= 1 and k in (0, cw - 1):
                        continue
                    cc = c
                    if (y - ty) % 3 == 0:
                        cc = shade(c, .78)
                    elif lit_cell(i) and rnd.random() < .35:
                        cc = rnd.choice(warm)
                    put(cx0 + k, y, cc)
            for k in range(cw):
                put(cx0 + k, waist - 2, "#2f4560")
            ads = ["#d6457a", "#e98fb3", "#2f6fd1", "#f2c230"]
            for y in range(base - 10, base):             # ads on the lower floors
                for k in range(cw):
                    if y < base - 5:
                        put(cx0 + k, y, ads[(k * 4 // cw) % 4])
                    else:
                        put(cx0 + k, y, ["#1f4fb5", "#4b7fd6"][(y + k) % 2])
            for k in range(cw):                          # gold band with the name
                put(cx0 + k, ty - 1, "#d4a63a")
                put(cx0 + k, ty - 2, "#b8892a")
            mid = cx0 + cw // 2
            for r_ in range(cw // 2 + 1):                # green cone
                half = cw // 2 - r_
                for x in range(mid - half, mid + half):
                    put(x, ty - 3 - r_, "#2f7a3a" if x < mid else "#47a355")
            tip = ty - 3 - (cw // 2 + 1)
            for x in (mid - 1, mid):
                put(x, tip, "#e8c23a")
                put(x, tip - 1, "#d4a63a")
        elif kind == "gama":
            # GAMA: grey striped wings, red pillars, dark glass, arched roof, coloured letters
            wing = BW // 5
            pl, pr = x0 + wing, x0 + BW - 1 - wing
            for y in range(ty, base):
                for x in list(range(x0, pl)) + list(range(pr + 1, x0 + BW)):
                    put(x, y, "#c9c9c6" if (y - ty) % 4 else "#9f9f9b")
                for x in range(pl + 1, pr):
                    c = "#5f7f8a" if (x - pl) % 3 == 0 or (y - ty) % 3 == 0 else "#2f4a55"
                    if c == "#2f4a55" and lit_cell(i) and rnd.random() < .45:
                        c = rnd.choice(warm)
                    put(x, y, c)
                put(pl, y, "#c8323a")
                put(pr, y, "#c8323a")
            mid = x0 + BW // 2
            for x in range(x0, x0 + BW + 1):              # arched roof
                t = (x - mid) / (BW / 2)
                yy = ty - 4 + round(t * t * 3)
                put(x, yy, "#9a9c9f")
                put(x, yy + 1, "#6c6e71")
            sc_ = 2 if BW >= 34 else 1                    # big letters on a big building
            letters = (("G", "#d62f3c"), ("A", "#f2c230"), ("M", "#d6457a"), ("A", "#19a9a0"))
            lw_ = sum((len(FONT[ch][0]) + 1) * sc_ for ch, _ in letters) - sc_
            lx_ = mid - lw_ // 2
            for ch, col in letters:
                for rr, row in enumerate(FONT[ch]):
                    for cc, bit in enumerate(row):
                        if bit == "1":
                            for dy in range(sc_):
                                for dx in range(sc_):
                                    put(lx_ + cc * sc_ + dx, ty + 3 + rr * sc_ + dy, col)
                lx_ += (len(FONT[ch][0]) + 1) * sc_
            for x in range(pl + 1, pr):                   # entrance canopy
                put(x, base - 1, "#c8323a")
        elif kind == "yuyi":
            # Yuyi: cream corner building, brown louvres, two big green struts, red YUYI sign
            cl = BW // 3
            c0 = x0 + (BW - cl) // 2
            for y in range(ty, base):
                for x in range(x0, x0 + BW):
                    c = "#e6dccb" if (y - ty) % 4 else "#cbbfa9"
                    if (y - ty) % 4 in (1, 2) and x not in (x0, x0 + BW - 1):
                        c = rnd.choice(warm) if lit_cell(i) and rnd.random() < .3 else "#7c8a96"
                    put(x, y, c)
                for x in range(c0, c0 + cl):
                    put(x, y, "#a5493a" if (y - ty) % 2 else "#7e3428")
            h = base - ty
            mid = x0 + BW // 2
            for t in range(h):
                for w_ in (0, 1):
                    put(mid - 1 - round(t * (BW // 2 - 1) / h) + w_, ty + t, "#2f8a4a")
                    put(mid + round(t * (BW // 2 - 1) / h) - w_, ty + t, "#3fa35c")
            sx, sy = x0 + BW - 7, base - 31
            for y in range(sy, sy + 25):
                for x in range(sx, sx + 6):
                    put(x, y, "#ffffff")
                put(sx, y, "#c0392b")
                put(sx + 5, y, "#c0392b")
            for k, ch in enumerate("YUYI"):
                font_at(ch, sx + 1, sy + 1 + k * 6, "#c0392b")
            for k in range(4):                           # red arrow
                for x in range(sx + k, sx + 6 - k):
                    put(x, sy + 25 + k, "#c0392b")
        elif kind == "rey":
            # El Rey: yellow-tiled building, white sign with green letters, crown, welcome arrow
            for y in range(ty, base):
                for x in range(x0, x0 + BW):
                    c = "#d8b84a" if (x + y) % 3 else "#c9a63c"
                    if (y - ty) % 4 in (1, 2) and (x - x0) % 5 in (1, 2, 3):
                        c = rnd.choice(warm) if lit_cell(i) and rnd.random() < .5 else "#3a3f4a"
                    put(x, y, c)
            sx, sy = x0 + 2, base - 31
            for y in range(sy, sy + 26):
                for x in range(sx, sx + 9):
                    put(x, y, "#f1f0e6" if (y - sy) % 7 else "#9a9a92")
            font_at("EL", sx + 1, sy + 1, "#1f6b4a")
            for k, ch in enumerate("REY"):
                font_at(ch, sx + 3, sy + 8 + k * 6, "#1f6b4a")
            for x in range(sx, sx + 9):                  # crown
                put(x, sy - 1, "#e8c23a")
                put(x, sy - 2, "#e8c23a")
            for x in (sx, sx + 4, sx + 8):
                put(x, sy - 3, "#e8c23a")
                put(x, sy - 4, "#f2d04a")
            for y in (sy + 27, sy + 28):                  # BIENVENIDOS arrow
                for x in range(sx, sx + 15):
                    put(x, y, "#e8c23a")
                for x in range(sx + 1, sx + 14, 2):
                    put(x, sy + 27, "#c0392b")
            put(sx + 15, sy + 27, "#e8c23a")
            put(sx + 15, sy + 28, "#e8c23a")
            put(sx + 16, sy + 27, "#e8c23a")

    # vertical shop signs on the other galerías (drawn after all buildings)
    for i, mo in enumerate(ms):
        x0, BW = xs[i], ws[i]
        if i in iconic:
            continue
        sc, tc = sign_pal[(i * 5 + 2) % len(sign_pal)]
        avail = (STREET - GF) - tops[i] - 3
        fits = [w for w in SHOP_WORDS if len(w) * 6 + 1 <= avail]
        if not fits:
            continue
        name = fits[(i * 3) % len(fits)]
        h = len(name) * 6 + 1
        sx = x0 + (BW - 6 if i % 2 else 1)
        sy = (STREET - GF) - 2 - h
        for x in range(sx, sx + 5):
            for y in range(sy, sy + h):
                put(x, y, sc)
        for y in range(sy, sy + h):
            put(sx + 5, y, shade(sc, .6))
        for k, ch in enumerate(name):
            g = FONT.get(ch, FONT[" "])
            for r, row in enumerate(g):
                for c, bit in enumerate(row):
                    if bit == "1":
                        put(sx + 1 + c, sy + 1 + k * 6 + r, tc)

    # ── street: paved jirón with the yellow circle ──────────────────────
    for y in range(STREET, GH):
        for x in range(GW):
            c = "#9a968f" if ((x // 3) + (y // 2)) % 2 else "#8f8b84"
            if y == STREET:
                c = "#b2aea7"
            put(x, y, c)
    for x in range(GW):
        for y in range(STREET, GH):
            dx, dy = (x - 118) / 30, (y - 74) / 6
            if 0.82 < dx * dx + dy * dy < 1.0:
                put(x, y, "#d9b84a")

    # standing crowd (static)
    for _ in range(46):
        px = rnd.randint(0, GW - 2)
        py = rnd.randint(STREET - 4, STREET + 2)
        shirt = rnd.choice(CLOTH)
        put(px, py, "#1c1a1a")
        put(px, py + 1, rnd.choice(SKIN))
        for y in (py + 2, py + 3):
            put(px, y, shirt)
            put(px + 1, y, shirt)
        put(px, py + 4, "#2b2d33")
        put(px + 1, py + 4, "#2b2d33")
        put(px, py + 5, "#2b2d33")
        put(px + 1, py + 5, "#2b2d33")

    # ── grid to SVG ─────────────────────────────────────────────────────
    pats, rects = {}, []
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
        rects.append(f'<rect x="0" y="{y}" width="{GW}" height="{y2 - y + 1}" fill="url(#{pid})"/>')
        y = y2 + 1
    for y in range(GH):
        x = 0
        while x < GW:
            c = grid[y][x]
            x2 = x
            while x2 + 1 < GW and grid[y][x2 + 1] == c:
                x2 += 1
            if c is not None:
                rects.append(f'<rect x="{x}" y="{y}" width="{x2 - x + 1}" height="1" fill="{c}"/>')
            x = x2 + 1

    # ── small Línea 1 train far behind ──────────────────────────────────
    tcar = ["sssssssssssssssss", "wkkwggwkkkwkkwggw", "wwwwggwwwwwwwwggw", "ggggggggggggggggg"]
    tcab = ["ssggg.", "wgkkkg", "wgggyg", "gggggg"]
    trows = ["".join([tcar[r] + "." for _ in range(6)]) + tcab[r] for r in range(4)]
    train = rle(trows, {"s": "#c9ced3", "w": "#f1f3f4", "g": "#5cb531", "k": "#151a20", "y": "#ffe9a0"})
    train_w = len(trows[0])

    # ── cargadores: blue uniform, blue cart with number, load on top ───
    def cargador(step, bands):
        """Side view, walking right: the cargador in front pulls with his arms down
        on the handles; behind him the tilted cart carries a load of plastic-wrapped
        fabric rolls that rises above his head."""
        Wd, Hd = 25, 25
        rows = [["."] * Wd for _ in range(Hd)]

        def p(x, y, ch):
            if 0 <= y < Hd and 0 <= x < Wd:
                rows[y][x] = ch
        # the load: bands of rolls, leaning forward over the cargador as it rises
        for y in range(1, 21):
            off = round((20 - y) * 0.22)
            xa, xb = 2 + off, 15 + off
            if y < 3:
                xa, xb = xa + 1, xb - 1
            band = bands[(y - 1) // 3 % len(bands)]
            ch = band[(y - 1) % 3]
            for x in range(xa, xb):
                p(x, y, ch)
            p(xa, y, band[2])                        # shadowed back edge
            if y % 3 == 2 and y > 3:                 # roll ends showing on the side
                p(xb - 1, y, "O")
        for t in range(0, 19, 2):                    # rope
            p(9 + round((19 - t) * 0.22) - 1, 1 + t, "W")
        for y in (8, 14):                            # white plastic bags hanging
            p(2 + round((20 - y) * 0.22) - 1, y, "X")
            p(2 + round((20 - y) * 0.22) - 1, y + 1, "X")
        # tilted red frame from the wheels up to the handles at his hip
        for t in range(10):
            p(6 + t, 21 - round(t * 0.7), "r")
        for x, y in [(5, 21), (6, 21), (7, 21), (4, 22), (8, 22), (4, 23), (8, 23), (5, 24), (6, 24), (7, 24)]:
            p(x, y, "k")
        for x, y in [(5, 22), (6, 22), (7, 22), (5, 23), (6, 23), (7, 23)]:
            p(x, y, "g")
        p(6, 23, "k")
        # the cargador: red bandana, blue polo, light shorts, arms down to the handles
        fig = {7: [(19, "R"), (20, "R"), (21, "R")],
               8: [(18, "R"), (19, "h"), (20, "s"), (21, "s")],
               9: [(19, "s"), (20, "s"), (21, "s")],
               10: [(18, "P"), (19, "P"), (20, "P"), (21, "P")],
               11: [(17, "s"), (18, "P"), (19, "P"), (20, "Y"), (21, "P")],
               12: [(17, "s"), (18, "P"), (19, "P"), (20, "P"), (21, "P")],
               13: [(16, "s"), (18, "P"), (19, "P"), (20, "P"), (21, "P")],
               14: [(16, "s"), (18, "S"), (19, "S"), (20, "S"), (21, "S")],
               15: [(18, "S"), (19, "S"), (20, "S"), (21, "S")],
               16: [(18, "S"), (19, "S"), (20, "S"), (21, "S")]}
        for y, cells in fig.items():
            for x, ch in cells:
                p(x, y, ch)
        if step:
            legs = [(18, 17), (17, 18), (16, 19), (21, 17), (22, 18), (22, 19)]
            shoes = [(15, 20), (16, 20), (22, 20), (23, 20)]
        else:
            legs = [(19, 17), (19, 18), (19, 19), (20, 17), (20, 18), (20, 19)]
            shoes = [(18, 20), (19, 20), (20, 20), (21, 20)]
        for x, y in legs:
            p(x, y, "s")
        for x, y in shoes:
            p(x, y, "w")
        return ["".join(r) for r in rows]

    pal = {"r": "#c0392b", "k": "#151619", "g": "#8a8f96", "W": "#2d2f36", "X": "#eef1f3", "O": "#f3f1ea",
           "h": "#1c1a1a", "s": "#8d5a3b", "R": "#d62f3c", "P": "#2747b0", "Y": "#f2d04a", "S": "#d8cdb5",
           "w": "#e8e8e8",
           "1": "#8db8ef", "2": "#3d6fc4", "3": "#2b4f91",
           "4": "#f6bfd3", "5": "#e58fb0", "6": "#b8667f",
           "7": "#cfe6fb", "8": "#93c2ee", "9": "#6a9ccc",
           "a": "#c3c8ce", "b": "#9ba1a8", "c": "#6d7279",
           "d": "#f4f6f7", "e": "#dfe3e6", "f": "#b9bec3"}
    blue, pink, sky_, grey, white = "123", "456", "789", "abc", "def"
    loads = [[white, blue, pink, sky_, blue, pink, blue],
             [grey, grey, grey, grey, grey, grey, grey],
             [pink, blue, sky_, pink, white, blue, sky_],
             [sky_, white, pink, blue, pink, sky_, blue]]
    carts = []
    specs = [(36, -4, False), (44, -22, True), (40, -14, False), (50, -35, True)]
    for k, (dur, delay, left) in enumerate(specs):
        inner = (f'<g class="fa">{rle(cargador(True, loads[k]), pal)}</g>'
                 f'<g class="fb">{rle(cargador(False, loads[k]), pal)}</g>')
        if left:
            inner = f'<g transform="translate(25,0) scale(-1,1)">{inner}</g>'
        y = GH - 25 - (k % 2)
        carts.append(f'<g class="{"cl" if left else "cr"}" style="animation-duration:{dur}s;animation-delay:{delay}s">'
                     f'<g transform="translate(0,{y})">{inner}</g></g>')

    # walkers
    walkers = []
    for _ in range(8):
        shirt = rnd.choice(CLOTH)
        body = (f'<rect x="0" y="0" width="2" height="1" fill="#1c1a1a"/>'
                f'<rect x="0" y="1" width="2" height="1" fill="{rnd.choice(SKIN)}"/>'
                f'<rect x="0" y="2" width="2" height="3" fill="{shirt}"/>'
                f'<rect x="0" y="5" width="2" height="2" fill="#2b2d33"/>')
        dur = rnd.uniform(40, 80)
        walkers.append(f'<g class="{rnd.choice(["wr", "wl"])}" style="animation-duration:{dur:.0f}s;'
                       f'animation-delay:-{rnd.uniform(0, dur):.0f}s"><g transform="translate(0,{rnd.randint(STREET + 1, STREET + 6)})">{body}</g></g>')

    # Larico: rooftop green neon on the tallest ordinary galería
    li = min((i for i in range(12) if i not in iconic), key=lambda i: tops[i])
    lw = 25
    lx = xs[li] + ws[li] // 2 - lw // 2
    ly = tops[li] - 11
    neon = [f'<rect x="{lx + 4}" y="{ly + 7}" width="1" height="4" fill="#2b2d33"/>',
            f'<rect x="{lx + lw - 5}" y="{ly + 7}" width="1" height="4" fill="#2b2d33"/>',
            f'<rect x="{lx}" y="{ly}" width="{lw}" height="7" fill="#0b3d24"/>',
            f'<rect x="{lx + .25}" y="{ly + .25}" width="{lw - .5}" height="6.5" fill="none" stroke="#25d366" stroke-width="0.5"/>']
    r_, _ = text_rects("LARICO", lx + 1, ly + 1, 1, "#8affba")
    neon.append(r_)

    blinks = "".join(f'<rect class="bl" x="{x}" y="{y}" width="3" height="3" fill="#2f3442" '
                     f'style="animation-delay:{rnd.uniform(0, 7):.1f}s"/>' for x, y in blink[:12])

    title, tw = text_rects(f"{total:,} CONTRIBUTIONS", 0, 0, 1, "#ffffff")
    l2, w2 = text_rects("· JR. GAMARRA", 0, 0, 1, "#f2d04a")
    sw = tw + 4 + w2
    peak_x = xs[by_size[0]]
    plate_x = 3 if peak_x > sw + 14 else GW - sw - 9

    W, H = GW * PX, GH * PX
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"
     shape-rendering="crispEdges" aria-label="{total:,} GitHub contributions in the last year, drawn as Jirón Gamarra in Lima in pixel art: twelve galerías, one per month, whose floors are contributions and whose lit windows are days with code. Cargadores pull their carts through the crowd.">
  <title>{total:,} contributions as Jirón Gamarra, Lima</title>
  <style>
    .train {{ animation: train 26s steps(260) infinite; }}
    .cr {{ animation-name: cr; animation-timing-function: steps(240); animation-iteration-count: infinite; }}
    .cl {{ animation-name: cl; animation-timing-function: steps(240); animation-iteration-count: infinite; }}
    .wr {{ animation-name: cr; animation-timing-function: steps(240); animation-iteration-count: infinite; }}
    .wl {{ animation-name: cl; animation-timing-function: steps(240); animation-iteration-count: infinite; }}
    .fa {{ animation: fa .5s steps(1) infinite; }}
    .fb {{ animation: fb .5s steps(1) infinite; }}
    .neon {{ animation: neon 5s steps(1) infinite; }}
    .bl {{ animation: bl 8s steps(1) infinite; }}
    @keyframes train {{ from {{ transform: translateX(-{train_w}px); }} to {{ transform: translateX({GW}px); }} }}
    @keyframes cr {{ from {{ transform: translateX(-26px); }} to {{ transform: translateX({GW}px); }} }}
    @keyframes cl {{ from {{ transform: translateX({GW}px); }} to {{ transform: translateX(-26px); }} }}
    @keyframes fa {{ 0% {{ opacity: 1; }} 50% {{ opacity: 0; }} }}
    @keyframes fb {{ 0% {{ opacity: 0; }} 50% {{ opacity: 1; }} }}
    @keyframes neon {{ 0%, 100% {{ opacity: 1; }} 90% {{ opacity: .3; }} 92% {{ opacity: 1; }} 94% {{ opacity: .35; }} }}
    @keyframes bl {{ 0% {{ opacity: 0; }} 75% {{ opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <defs>{"".join(pats.values())}<clipPath id="frame"><rect width="{GW}" height="{GH}"/></clipPath>
    <clipPath id="behind"><path d="{"".join(f"M{xs[i]},0 h{ws[i]} v{tops[i] - 3} h-{ws[i]} Z" for i in range(12))}"/></clipPath></defs>
  <g transform="scale({PX})" clip-path="url(#frame)">
    {"".join(rects)}
    <g clip-path="url(#behind)"><g class="train"><g transform="translate(0,{VIA - 4})">{train}</g></g></g>
    {blinks}
    <g class="neon">{"".join(neon)}</g>
    {"".join(walkers)}
    {"".join(carts)}
    <rect x="{plate_x}" y="2" width="{sw + 6}" height="10" fill="#1c1f2b" opacity="0.78"/>
    <g transform="translate({plate_x + 3},4)">{title}</g>
    <g transform="translate({plate_x + 3 + tw + 4},4)">{l2}</g>
  </g>
</svg>
'''
    open(out, "w").write(svg)
    print(len(svg) // 1024, "KB, streak", streak)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
