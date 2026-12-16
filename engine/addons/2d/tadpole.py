"""Tadpole pond patch: the 2D twin of engine/addons/3d/tadpole.py (frogspawn eggs or a growing tadpole)."""
import math
from engine.kit import *

POND = (150, 206, 240)
JELLY = (214, 244, 232)
DOT = (70, 80, 70)
SKIN = (130, 176, 96)
BELLY = (222, 232, 170)


def _g(keys, t):
    if not keys:
        return 0.0
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            k = k * k * (3 - 2 * k)
            return a + (b - a) * k
    return keys[-1][1]


def tadpole(p, x, y, s=1.0, t=0.0, item="tadpole", keys=None, g=None):
    """Water patch standing on y (centre x), ~200 px wide at s=1. item: spawn | tadpole. g (or keys at t): growth 0..4."""
    p.ell(x, y - 18 * s, 190 * s, 40 * s, POND, w=4)
    p.arc(x, y - 18 * s, 130 * s, 24 * s, 200, 340, (255, 255, 255), 3)
    if item == "spawn":
        eggs = [(-60, -70), (0, -60), (60, -66), (-30, -105), (30, -102), (-95, -40), (95, -42), (0, -30), (-50, -35), (50, -34)]
        for i, (ex, ey) in enumerate(eggs):
            r = 30 * s * (1.0 + 0.03 * math.sin(t * 2.0 + i))
            p.ell(x + ex * s, y + ey * s + 4 * s, r, r, JELLY, w=3)
            p.ell(x + ex * s, y + ey * s + 8 * s, 6 * s, 6 * s, DOT, ol=None)
        return
    if g is None:
        g = _g(keys or [[0, 0.0]], t)
    cx = x + 70 * s * math.sin(t * 0.8)
    cy = y - 70 * s + 6 * s * math.sin(t * 1.7)
    gr = 1.0 + 0.12 * min(1.0, g / 4.0)
    S = s * gr
    tail_k = 1.0 - 0.85 * max(0.0, min(1.0, g - 3.0))
    sw = 12 * S * math.sin(t * 6.0)
    n = 8
    pts_top, pts_bot = [], []
    for k in range(n + 1):
        v = k / n
        px = cx - 40 * S - 110 * S * tail_k * v
        py = cy + sw * v
        w = 17 * S * (1 - v) * (0.4 + 0.6 * tail_k) + 1
        pts_top.append((px, py - w))
        pts_bot.append((px, py + w))
    poly = pts_top + pts_bot[::-1]
    p.poly(poly, SKIN)
    p.line(pts_top, INK, 4)
    p.line(pts_bot, INK, 4)
    back = max(0.0, min(1.0, g - 1.0))
    front = max(0.0, min(1.0, g - 2.0))
    if back > 0.05:
        p.ell(cx - 38 * S, cy + 48 * S, 34 * S * back, 13 * S * back, SKIN, w=3)
    if front > 0.05:
        p.ell(cx + 22 * S, cy + 56 * S, 22 * S * front, 11 * S * front, SKIN, w=3)
    p.ell(cx, cy, 52 * S, 42 * S, SKIN, w=4)
    p.ell(cx + 8 * S, cy + 16 * S, 30 * S, 16 * S, BELLY, ol=None)
    ex, ey = cx + 24 * S, cy - 20 * S
    p.ell(ex, ey, 13 * S, 15 * S, (255, 255, 255), w=3)
    if (t % 3.3) < 0.13:
        p.line([(ex - 8 * S, ey), (ex + 8 * S, ey)], INK, 3)
    else:
        p.ell(ex + 3 * S, ey, 6 * S, 8 * S, INK, ol=None)
    p.ell(cx + 30 * S, cy + 4 * S, 8 * S, 5 * S, PINK, ol=None)
    p.arc(cx + 32 * S, cy + 8 * S, 12 * S, 8 * S, 20, 160, INK, 3)
