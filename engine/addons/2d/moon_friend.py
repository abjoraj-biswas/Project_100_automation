"""2D twin of the moon_friend add-on: Little Moon, a small round moon friend."""
import math
from engine.kit import *


def moon_friend(p, x, y, s=1.0, t=0.0, glow_k=0.0):
    """Little round moon centred at (x, y), ~170 px wide at s=1. glow_k 0 = pale, 1 = warm golden with light dots."""
    g = max(0.0, min(1.0, glow_k))
    y = y + 5 * s * math.sin(t * 1.2)
    body = tuple(int(a + (b - a) * g) for a, b in zip((184, 184, 208), (255, 232, 150)))
    crater = tuple(int(a + (b - a) * g) for a, b in zip((164, 162, 192), (244, 208, 122)))
    if g > 0.2:
        for i in range(10):
            a = 2 * math.pi * i / 10 + t * 0.12
            r = (9 * (g - 0.2) / 0.8) * s * (1 + 0.15 * math.sin(t * 1.4 + i * 1.7))
            p.ell(x + 112 * s * math.cos(a), y + 112 * s * math.sin(a), r, r, (255, 226, 130), ol=None)
    p.ell(x, y, 85 * s, 85 * s, body, w=4)
    for cx, cy, r in ((-42, -47, 14), (50, -37, 9), (35, 50, 11)):
        p.ell(x + cx * s, y + cy * s, r * s, r * s, crater, ol=None)
    for side in (-1, 1):
        ex = x + side * 28 * s
        if g >= 0.65:
            p.arc(ex, y - 2 * s, 13 * s, 11 * s, 200, 340, INK, 4 * s)
        elif (t % 3.8) > 3.64:
            p.line([(ex - 9 * s, y - 6 * s), (ex + 9 * s, y - 6 * s)], INK, 4 * s)
        else:
            p.ell(ex, y - 7 * s, 8 * s, 11 * s, INK, ol=None)
            p.ell(ex + 3 * s, y - 11 * s, 3 * s, 3.5 * s, (255, 255, 255), ol=None)
        p.ell(x + side * 50 * s, y + 16 * s, 12 * s, 8 * s, PINK, ol=None)
    if g >= 0.25:
        p.arc(x, y + 18 * s, 18 * s, 14 * s, 20, 160, INK, 4 * s)
    else:
        p.ell(x, y + 28 * s, 7 * s, 9 * s, INK, ol=None)
