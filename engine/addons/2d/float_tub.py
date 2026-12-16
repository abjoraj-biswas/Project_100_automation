"""2D twin of the float-or-sink water tub."""
import math
from engine.kit import *

TUB_WATER = (140, 208, 246); TUB_RIM = (255, 150, 130); TUB_FOAM = (240, 252, 255)
TUB_WORDS = {"float": ("FLOAT", (30, 120, 220), 1), "sink": ("SINK", (150, 80, 200), -1), "ask": ("?", (240, 130, 40), 0)}


def _tub_item(p, kind, x, y, s):
    if kind == "duck":
        p.ell(x + 6 * s, y, 48 * s, 32 * s, (255, 214, 60))
        p.ell(x - 22 * s, y - 36 * s, 26 * s, 25 * s, (255, 214, 60))
        p.ell(x - 48 * s, y - 31 * s, 17 * s, 8 * s, (255, 140, 40))
        p.ell(x - 28 * s, y - 43 * s, 4 * s, 5 * s, INK, ol=None)
    elif kind == "apple":
        p.line([(x, y - 34 * s), (x + 6 * s, y - 54 * s)], (130, 90, 55), 6 * s)
        p.rell(x + 22 * s, y - 48 * s, 17 * s, 9 * s, -20, (100, 190, 80))
        p.ell(x, y, 42 * s, 39 * s, (232, 62, 62))
    elif kind == "leaf":
        p.rell(x, y, 58 * s, 25 * s, -8, (96, 190, 76))
        p.line([(x - 70 * s, y + 10 * s), (x + 35 * s, y - 5 * s)], (210, 240, 150), 5 * s)
    elif kind == "rock":
        p.ell(x + 22 * s, y - 14 * s, 24 * s, 20 * s, (140, 138, 150))
        p.ell(x, y, 45 * s, 30 * s, (140, 138, 150))
        p.ell(x - 16 * s, y - 8 * s, 10 * s, 6 * s, (176, 174, 186), ol=None)
    else:  # spoon
        p.line([(x - 12 * s, y - 4 * s), (x + 58 * s, y + 22 * s)], (150, 164, 182), 13 * s)
        p.rell(x - 30 * s, y - 12 * s, 28 * s, 20 * s, 22, (196, 208, 222))


def float_tub(p, x, y, s=1.0, t=0.0, items=(), words=(), img=None):
    """Water tub standing on y, centred on x (~380 px wide at s=1). items: (item, dx_m, drop_s or None);
    words: (float|sink|ask, dx_m, at_s), drawn above the tub (needs img)."""
    k_m = 500 * s                                     # px per metre
    top, water, high = y - 220 * s, y - 155 * s, y - 290 * s
    p.rect(x - 175 * s, water, x + 175 * s, y - 14 * s, TUB_WATER)
    for kind, dx, drop in items:
        cx, cy, since = x + dx * k_m, high + 4 * math.sin(t * 2), -1.0
        if drop is not None and t >= drop:
            u = t - drop
            if u < 0.45:
                cy = high + (water - high) * (u / 0.45) ** 2
            else:
                since = u - 0.45
                if kind in ("duck", "apple", "leaf"):
                    cy = water - 8 * s + 40 * s * math.exp(-2.5 * since) * math.sin(since * 7) + 4 * math.sin(t * 2.2)
                else:
                    k = min(1.0, since / 1.6)
                    cy = water + (y - 50 * s - water) * k * k * (3 - 2 * k)
        _tub_item(p, kind, cx, cy, s)
        if 0 <= since < 0.5:
            for side in (-1, -0.5, 0.5, 1):
                p.ell(x + dx * k_m + side * (40 + 70 * since) * s, water - (300 * since - 600 * since * since) * s,
                      6 * s, 9 * s, TUB_WATER, w=3)
    for i in range(12):
        cx = x - 165 * s + i * 30 * s
        p.ell(cx, water + 3 * math.sin(t * 2.2 + i), 16 * s, 5 * s, TUB_FOAM, ol=None)
    for side in (-1, 1):
        p.rect(x + side * 184 * s - 10 * s, top, x + side * 184 * s + 10 * s, y, TUB_RIM, r=8 * s)
    p.rect(x - 194 * s, y - 22 * s, x + 194 * s, y, TUB_RIM, r=10 * s)
    for word, dx, at in words:
        if t < at:
            continue
        text, col, arrow = TUB_WORDS[word]
        cx, cy = x + dx * k_m, y - 400 * s
        hw = (86 if arrow else 55) * s
        p.rect(cx - hw, cy - 42 * s, cx + hw, cy + 42 * s, (255, 255, 255), r=18 * s)
        if arrow:
            ax = cx + 64 * s
            p.line([(ax, cy + 22 * s * arrow), (ax, cy - 4 * s * arrow)], col, 10 * s)
            p.poly([(ax - 15 * s, cy - 4 * s * arrow), (ax + 15 * s, cy - 4 * s * arrow), (ax, cy - 27 * s * arrow)], col)
        if img is not None:
            ctext(img, cx - (18 * s if arrow else 0), cy - 26 * s, text, size=int((40 if arrow else 56) * s))
