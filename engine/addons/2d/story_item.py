"""Story things the narration names (2D twin of engine/addons/3d/story_item.py), drawn big and readable."""
import math
from engine.kit import *

_C = {"gold": (255, 205, 70), "jar": (150, 200, 245), "paper": (255, 250, 236), "wood": (214, 168, 118),
      "pink": (255, 150, 188), "cream": (255, 244, 220), "mint": (150, 220, 190), "lilac": (190, 160, 235),
      "sky": (170, 215, 250), "white": (255, 255, 255), "red": (240, 90, 100), "cookie": (214, 150, 86),
      "chip": (110, 70, 50), "green": (110, 200, 110), "tile": (120, 190, 240), "blue": (90, 150, 235),
      "orange": (255, 170, 90)}


def _shape(p, kind, cx, cy, r, col):
    if kind in ("circle", "round"):
        p.ell(cx, cy, r, r, col)
    elif kind == "square":
        p.rect(cx - r * 0.88, cy - r * 0.88, cx + r * 0.88, cy + r * 0.88, col, r=r * 0.12)
    elif kind == "heart":
        p.ell(cx - r * 0.4, cy - r * 0.25, r * 0.52, r * 0.5, col, ol=None)
        p.ell(cx + r * 0.4, cy - r * 0.25, r * 0.52, r * 0.5, col, ol=None)
        p.poly([(cx - r * 0.9, cy - r * 0.1), (cx + r * 0.9, cy - r * 0.1), (cx, cy + r * 0.95)], col, ol=None)
    elif kind in ("star", "triangle"):
        big_shape(p, kind, cx, cy, r, col, w=4)


def _picture(p, pic, cx, cy, r):
    if pic in ("square", "circle", "star", "triangle", "heart"):
        _shape(p, pic, cx, cy, r, {"square": _C["blue"], "circle": _C["red"], "star": _C["gold"],
                                   "triangle": _C["green"], "heart": _C["pink"]}[pic])
    elif pic == "frog":
        p.ell(cx, cy + r * 0.1, r * 0.95, r * 0.62, _C["green"])
        for s in (-1, 1):
            p.ell(cx + s * r * 0.45, cy - r * 0.45, r * 0.3, r * 0.3, _C["white"])
            p.ell(cx + s * r * 0.45, cy - r * 0.45, r * 0.12, r * 0.12, INK, ol=None)
        p.arc(cx, cy + r * 0.15, r * 0.5, r * 0.3, 20, 160, INK, 4)
    elif pic == "paw":
        p.ell(cx, cy + r * 0.25, r * 0.45, r * 0.38, _C["chip"], ol=None)
        for a in (-50, -17, 17, 50):
            p.ell(cx + r * 0.62 * math.sin(math.radians(a)), cy - r * 0.35 * math.cos(math.radians(a)) - r * 0.05,
                  r * 0.17, r * 0.2, _C["chip"], ol=None)
    elif pic == "cake":
        p.rect(cx - r * 0.75, cy - r * 0.1, cx + r * 0.75, cy + r * 0.7, _C["pink"], r=6)
        p.rect(cx - r * 0.78, cy - r * 0.25, cx + r * 0.78, cy + r * 0.0, _C["cream"], r=6)
        p.ell(cx, cy - r * 0.55, r * 0.12, r * 0.2, _C["gold"], ol=None)
    elif pic == "key":
        p.rect(cx - r * 0.5, cy - r * 0.09, cx + r * 0.9, cy + r * 0.09, _C["gold"], r=3)
        p.ell(cx - r * 0.65, cy, r * 0.4, r * 0.4, _C["gold"])
    elif pic == "book":
        p.rect(cx - r * 0.65, cy - r * 0.5, cx + r * 0.65, cy + r * 0.5, _C["red"], r=5)


def story_item(p, x, y, s=1.0, t=0.0, item="note", shape=None, picture=None, open_k=None, contents="none",
               place="table", topper="candles", color=None):
    """One story thing standing on y (the floor line) centred on x. item: cookie_jar | note | book | key | cake |
    gift_box | box | window | tiles | tray (as in 3D). place "table" draws a little table (top 110 px up) under it;
    "wall": y is the bottom edge of the thing; "hand": (x, y) = the paw. open_k 0..1 opens lids (a book is
    open unless open_k is 0)."""
    book_open = open_k is None or open_k > 0.5
    open_k = open_k or 0.0
    shape = shape or {"key": "star", "window": "square", "tiles": "square", "tray": "square", "box": "square",
                      "cake": "round"}.get(item, "square")
    picture = picture or ("paw" if item == "note" else "frog")
    if place == "table":
        p.rect(x - 14 * s, y - 108 * s, x + 14 * s, y, _C["wood"], r=4)
        p.rect(x - 70 * s, y - 120 * s, x + 70 * s, y - 104 * s, _C["wood"], r=6)
        y -= 120 * s
    if item == "cookie_jar":
        p.rect(x - 42 * s, y - 88 * s, x + 42 * s, y, color or _C["jar"], r=18 * s)
        p.ell(x, y - 44 * s, 22 * s, 22 * s, _C["cookie"])
        for a, b in ((-8, -50), (7, -46), (0, -38), (-9, -36)):
            p.ell(x + a * s, y + b * s, 3 * s, 3 * s, _C["chip"], ol=None)
        if open_k > 0.5:
            p.rect(x - 44 * s, y - 130 * s, x + 30 * s, y - 112 * s, _C["lilac"], r=8)   # lid tipped up
            if contents == "cookies":
                p.ell(x - 12 * s, y - 92 * s, 16 * s, 8 * s, _C["cookie"]); p.ell(x + 12 * s, y - 94 * s, 16 * s, 8 * s, _C["cookie"])
            elif contents == "crumbs":
                for i in range(6):
                    p.ell(x - 25 * s + 10 * i * s, y - 90 * s - (i % 2) * 3 * s, 3 * s, 3 * s, _C["cookie"], ol=None)
        else:
            p.rect(x - 44 * s, y - 100 * s, x + 44 * s, y - 86 * s, _C["lilac"], r=7)
            p.ell(x, y - 104 * s, 10 * s, 7 * s, _C["lilac"])
    elif item == "note":
        top = y - 80 * s if place != "hand" else y - 40 * s
        p.rect(x - 60 * s, top - 45 * s, x + 60 * s, top + 45 * s, _C["paper"], r=5)
        _picture(p, picture, x - 25 * s, top, 26 * s)
        for i in range(3):
            p.line([(x + 10 * s, top - 18 * s + 18 * i * s), (x + (45 - 8 * i) * s, top - 18 * s + 18 * i * s)], INK, 3)
    elif item == "book":
        top = y - 70 * s if place != "hand" else y - 30 * s
        p.rect(x - 95 * s, top - 60 * s, x + 95 * s, top + 60 * s, color or _C["mint"], r=8)
        if book_open:
            p.rect(x - 88 * s, top - 54 * s, x - 3 * s, top + 54 * s, _C["paper"], r=4)
            p.rect(x + 3 * s, top - 54 * s, x + 88 * s, top + 54 * s, _C["paper"], r=4)
            for i in range(3):
                p.line([(x - 75 * s, top - 25 * s + 22 * i * s), (x - 18 * s, top - 25 * s + 22 * i * s)], INK, 3)
            _picture(p, picture, x + 45 * s, top, 32 * s)
    elif item == "key":
        cy = y - 70 * s if place != "hand" else y - 30 * s
        p.rect(x - 8 * s, cy - 10 * s, x + 8 * s, cy + 70 * s, _C["gold"], r=4)
        p.rect(x + 6 * s, cy + 40 * s, x + 26 * s, cy + 50 * s, _C["gold"], r=2)
        p.rect(x + 6 * s, cy + 58 * s, x + 22 * s, cy + 68 * s, _C["gold"], r=2)
        _shape(p, shape, x, cy - 30 * s, 30 * s, _C["gold"])
        g = 0.6 + 0.4 * math.sin(t * 3.0)
        p.star(x + 22 * s, cy - 48 * s, 12 * s * g, _C["white"])
    elif item == "cake":
        if shape == "square":
            p.rect(x - 70 * s, y - 70 * s, x + 70 * s, y, color or _C["pink"], r=8)
        else:
            p.ell(x, y - 5 * s, 75 * s, 18 * s, color or _C["pink"]); p.rect(x - 75 * s, y - 70 * s, x + 75 * s, y - 5 * s, color or _C["pink"], r=6, ol=None)
        p.rect(x - 74 * s, y - 80 * s, x + 74 * s, y - 60 * s, _C["cream"], r=8)
        if topper == "candles":
            for i, cx in enumerate((x - 35 * s, x, x + 35 * s)):
                p.rect(cx - 5 * s, y - 120 * s, cx + 5 * s, y - 80 * s, (_C["blue"], _C["mint"], _C["lilac"])[i], r=2)
                p.ell(cx, y - 130 * s + 2 * math.sin(t * 9 + i), 6 * s, 10 * s, _C["gold"], ol=None)
        elif topper in ("star", "heart", "square", "circle", "triangle"):
            _shape(p, topper, x, y - 110 * s, 25 * s, _C["gold"])
    elif item in ("gift_box", "box"):
        col = color or (_C["lilac"] if item == "gift_box" else _C["orange"])
        if open_k > 0.3 and contents != "none":
            _picture(p, {"cake": "cake", "key": "key", "gift": "square", "toys": "circle", "cookies": "circle"}.get(contents, "star"),
                     x, y - 100 * s - 50 * s * open_k, 40 * s)
        if shape in ("round", "circle"):
            p.rect(x - 70 * s, y - 90 * s, x + 70 * s, y, col, r=30 * s)
        else:
            p.rect(x - 70 * s, y - 120 * s, x + 70 * s, y, col, r=8)
        if item == "gift_box":
            p.rect(x - 12 * s, y - 120 * s, x + 12 * s, y, _C["red"], r=2)
        lid_y = y - 130 * s - 60 * s * open_k
        p.rect(x - 78 * s, lid_y, x + 78 * s, lid_y + 20 * s, col, r=6)
        if item == "gift_box":
            p.ell(x - 22 * s, lid_y - 10 * s, 22 * s, 13 * s, _C["red"]); p.ell(x + 22 * s, lid_y - 10 * s, 22 * s, 13 * s, _C["red"])
    elif item == "window":
        r = 110 * s; cy = y - r
        if shape in ("round", "circle"):
            p.ell(x, cy, r, r, _C["sky"], w=10)
            p.line([(x - r, cy), (x + r, cy)], (255, 255, 255), 10); p.line([(x, cy - r), (x, cy + r)], (255, 255, 255), 10)
        else:
            window_sq(p, x, cy, r)
    elif item == "tiles":
        for i in range(3):
            for j in range(3):
                cx, cy = x + (i - 1) * 64 * s, y - 32 * s - j * 64 * s
                col = color or _C["tile"] if (i + j) % 2 == 0 else _C["white"]
                if shape == "square":
                    p.rect(cx - 30 * s, cy - 30 * s, cx + 30 * s, cy + 30 * s, col, r=4)
                else:
                    p.rect(cx - 31 * s, cy - 31 * s, cx + 31 * s, cy + 31 * s, _C["white"], r=2, ol=None)
                    _shape(p, shape, cx, cy, 26 * s, color or _C["tile"])
    elif item == "tray":
        top = y - 20 * s if place != "hand" else y
        if shape in ("round", "circle"):
            p.ell(x, top, 110 * s, 30 * s, color or _C["mint"], w=5)
        else:
            p.rect(x - 110 * s, top - 26 * s, x + 110 * s, top + 16 * s, color or _C["mint"], r=4, w=5)
        for cx in (x - 55 * s, x, x + 55 * s):
            p.ell(cx, top - 12 * s, 24 * s, 10 * s, _C["cookie"])
