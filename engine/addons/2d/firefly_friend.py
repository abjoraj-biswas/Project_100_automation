"""2D twin of the firefly_friend add-on: Pim, a little firefly."""
import math
from engine.kit import *


def firefly_friend(p, x, y, s=1.0, t=0.0, hold="none", eyes="awake"):
    """Little firefly, body centred at (x, y), ~130 px wide at s=1; hold hangs below: none | lemon | lantern | lit."""
    y = y + 6 * s * math.sin(t * 1.5)
    flap_ = 5 * math.sin(t * 7)
    for side in (-1, 1):
        p.rell(x + side * 55 * s, y - 5 * s, 42 * s, 22 * s, -side * (22 + flap_), (214, 236, 255))
    if hold != "none":
        iy = y + 100 * s
        p.line([(x, y + 40 * s), (x, iy - 30 * s)], INK, 3)
        if hold == "lemon":
            for side in (-1, 1):
                p.ell(x + side * 56 * s, iy, 13 * s, 11 * s, (255, 226, 60), w=3)
            p.ell(x, iy, 55 * s, 40 * s, (255, 226, 60), w=4)
            p.rell(x + 22 * s, iy - 43 * s, 22 * s, 10 * s, -25, (110, 190, 100))
        else:
            col = (255, 214, 90) if hold == "lit" else (214, 196, 150)
            p.ell(x, iy + 15 * s, 45 * s, 48 * s, col, w=4)
            for dy in (-34, 64):
                p.rect(x - 22 * s, iy + (dy - 6) * s, x + 22 * s, iy + (dy + 6) * s, (150, 90, 170), r=4)
    p.ell(x + 33 * s, y + 28 * s, 32 * s, 30 * s, (255, 232, 110), w=4)
    p.ell(x, y + 15 * s, 35 * s, 37 * s, (150, 130, 200), w=4)
    p.ell(x, y - 35 * s, 43 * s, 39 * s, (255, 224, 196), w=4)
    for side in (-1, 1):
        p.line([(x + side * 15 * s, y - 70 * s), (x + side * 36 * s, y - 94 * s)], INK, 3)
        p.ell(x + side * 38 * s, y - 96 * s, 7 * s, 7 * s, (255, 232, 110), w=3)
        ex, ey = x + side * 16 * s, y - 40 * s
        if eyes == "asleep" or (t % 3.6) > 3.46:
            p.arc(ex, ey, 8 * s, 6 * s, 20, 160, INK, 3)
        else:
            p.ell(ex, ey, 6 * s, 8 * s, INK, ol=None)
            p.ell(ex + 2 * s, ey - 3 * s, 2 * s, 2.5 * s, (255, 255, 255), ol=None)
        k = 1.5 if eyes == "shy" else 1.0
        p.ell(x + side * 28 * s, y - 25 * s, 8 * k * s, 5 * k * s, PINK, ol=None)
    p.arc(x, y - 24 * s, 10 * s, 7 * s, 20, 160, INK, 3)
