"""Biscuit the puppy (2D). 3D twin: engine/addons/3d/puppy.py."""
import math
from engine.kit import *

PUP = (232, 176, 112); PUP_DK = (164, 108, 74); PUP_LT = (255, 236, 208)


def puppy(p, x, y, s=1.0, t=0.0, wag=1.0):
    """Sitting puppy seen from the front, bottom centre at (x, y), ~180 px tall at s=1. wag scales the tail wag."""
    a = math.sin(t * 9) * 14 * wag
    p.rell(x + 62 * s, y - 55 * s - a * s * 0.5, 13 * s, 36 * s, 40 + a, PUP_DK)
    p.ell(x, y - 48 * s, 52 * s, 48 * s, PUP)
    p.ell(x, y - 40 * s, 28 * s, 32 * s, PUP_LT, ol=None)
    for side in (-1, 1):
        p.ell(x + side * 28 * s, y - 10 * s, 20 * s, 12 * s, PUP_LT)
    hy = y - 118 * s + 2 * s * math.sin(t * 2.4)
    p.ell(x, hy, 56 * s, 50 * s, PUP)
    for side in (-1, 1):
        p.rell(x + side * 54 * s, hy, 18 * s, 38 * s, -side * 18, PUP_DK)
    p.ell(x, hy + 20 * s, 28 * s, 20 * s, PUP_LT, w=3)
    p.ell(x, hy + 35 * s, 9 * s, 12 * s, (255, 130, 156), w=3)
    p.ell(x, hy + 12 * s, 10 * s, 7 * s, INK, ol=None)
    for side in (-1, 1):
        ex, ey = x + side * 22 * s, hy - 8 * s
        if (t % 3.1) < 0.12:
            p.arc(ex, ey, 8 * s, 5 * s, 20, 160, INK, 3 * s)
        else:
            p.ell(ex, ey, 7 * s, 10 * s, INK, ol=None)
            p.ell(ex + 2 * s, ey - 4 * s, 2.5 * s, 3 * s, (255, 255, 255), ol=None)
