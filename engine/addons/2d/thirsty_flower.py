"""Thirsty potted flower, 2D twin of engine/addons/3d/thirsty_flower.py."""
import math
from engine.kit import *

FLOWER_COLS = {"red": (255, 112, 128), "yellow": (255, 200, 60), "blue": (110, 170, 250)}


def thirsty_flower(p, x, y, s=1.0, t=0.0, color="red", perk=1.0, drink=False):
    """Potted flower standing on (x, y), ~220 px tall at s=1. perk 0 = droopy, 1 = happy; drink=True: drops fall on it."""
    droop = 1.0 - perk
    base = (x, y - 62 * s)
    mid = (x + 12 * s * droop, y - 120 * s)
    hx, hy = x + 62 * s * droop, y - (170 - 60 * droop) * s + 2 * s * math.sin(t * 2.2)
    p.line([base, mid, (hx, hy)], (96, 180, 90), 10 * s)
    for side in (-1, 1):
        p.rell(x + side * 24 * s, y - 92 * s, 24 * s, 11 * s, -side * 25, (96, 180, 90))
    p.poly([(x - 42 * s, y - 62 * s), (x + 42 * s, y - 62 * s), (x + 30 * s, y), (x - 30 * s, y)], (216, 128, 88))
    p.rect(x - 48 * s, y - 72 * s, x + 48 * s, y - 54 * s, (216, 128, 88), r=6 * s)
    for i in range(6):
        a = i * math.pi / 3
        p.ell(hx + 32 * s * math.cos(a), hy + 32 * s * math.sin(a), 23 * s, 23 * s, FLOWER_COLS[color], w=3)
    p.ell(hx, hy, 29 * s, 29 * s, (255, 238, 190), w=3)
    for side in (-1, 1):
        ex = hx + side * 10 * s
        if perk < 0.4 or (t % 3.3) < 0.13:
            p.arc(ex, hy - 6 * s, 5 * s, 4 * s, 20, 160, INK, 3 * s)
        else:
            p.ell(ex, hy - 5 * s, 4 * s, 6 * s, INK, ol=None)
        p.ell(hx + side * 18 * s, hy + 6 * s, 5 * s, 3 * s, PINK, ol=None)
    p.arc(hx, hy + 5 * s, 9 * s, (3 + 5 * perk) * s, 20, 160, INK, 3 * s)
    if drink:
        for i in range(6):
            ph = (t * 1.4 + i / 6.0) % 1.0
            water_drop(p, hx + 20 * s * math.sin(i * 2.4), hy - (110 - 70 * ph) * s, 7 * s)
