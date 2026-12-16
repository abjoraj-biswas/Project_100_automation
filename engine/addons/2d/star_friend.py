"""Nim, a little fallen star friend (2D twin of engine/addons/3d/star_friend.py)."""
import math
from engine.kit import *

NIM_DIM = (222, 208, 170)
NIM_BRIGHT = (255, 222, 96)
NIM_QUILT = (150, 180, 240)


def star_friend(p, x, y, s=1.0, t=0.0, glow_k=0.3, eyes="awake", wrap=0.0, path=False):
    """Little star with a face centred at (x, y), ~150 px wide at s=1. glow_k 0..1; eyes: awake | sleepy | happy; wrap 0..1 = blanket up to the chin; path = light dots going up."""
    g = max(0.0, min(1.0, glow_k))
    if path:
        for i in range(10):
            u = (i / 10 + t * 0.04) % 1.0
            p.ell(x + 26 * s * math.sin(u * 7), y - (95 + 270 * u) * s, 7 * s, 7 * s, (255, 238, 170), ol=None)
    for i in range(10):
        if g > 0.4:
            a = 2 * math.pi * i / 10 + t * 0.12
            r = (3 + 4 * (g - 0.4)) * s
            p.ell(x + 104 * s * math.cos(a), y + 104 * s * math.sin(a), r, r, (255, 238, 170), ol=None)
    col = tuple(int(a + (b - a) * g) for a, b in zip(NIM_DIM, NIM_BRIGHT))
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = (82 if i % 2 == 0 else 50) * s
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    p.poly(pts, col)
    p.line(pts + [pts[0], pts[1]], INK, 4)
    blink_now = (t % 3.6) < 0.16
    for side in (-1, 1):
        ex, ey = x + side * 18 * s, y - 6 * s
        if eyes == "happy":
            p.arc(ex, ey + 3 * s, 8 * s, 7 * s, 200, 340, INK, 3)
        elif eyes == "sleepy" or blink_now:
            p.arc(ex, ey - 3 * s, 8 * s, 6 * s, 20, 160, INK, 3)
        else:
            p.ell(ex, ey, 6 * s, 9 * s, INK, ol=None)
            p.ell(ex + 2 * s, ey - 3 * s, 2 * s, 2.5 * s, (255, 255, 255), ol=None)
        p.ell(x + side * 31 * s, y + 9 * s, 8 * s, 5 * s, PINK, ol=None)
    if eyes == "sleepy":
        p.ell(x, y + 15 * s, 5 * s, 6 * s, INK, ol=None)
    else:
        p.arc(x, y + 9 * s, 11 * s, 8 * s, 20, 160, INK, 3)
    if wrap > 0.05:
        top = y + (28 + 60 * (1 - wrap)) * s
        p.rect(x - 90 * s, top, x + 90 * s, y + 100 * s, NIM_QUILT, r=30 * s)
        p.line([(x - 76 * s, top + 8 * s), (x + 76 * s, top + 8 * s)], (255, 240, 200), 9 * s)
        for dx, dy in ((-50, 30), (0, 45), (50, 28)):
            p.ell(x + dx * s, top + dy * s, 7 * s, 7 * s, (255, 240, 200), ol=None)
