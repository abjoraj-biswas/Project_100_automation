"""Momo the little turtle (2D twin of engine/addons/3d/turtle.py)."""
import math
from engine.kit import *

TURTLE_SHELL = (96, 184, 150); TURTLE_PATCH = (148, 214, 176); TURTLE_RIM = (250, 220, 140)
TURTLE_SKIN = (186, 228, 130)


def turtle(p, x, y, s=1.0, t=0.0, out=1.0, wave=False, lift=0.0):
    """Little round turtle seen from the front, sitting on y, centred on x (~190 px tall at s=1).
    out 0..1: 0 = shy, only the eyes peek over the shell; 1 = head out. wave=True waves a flipper."""
    y = y - lift
    hy = y - (112 + 40 * out) * s + 2 * s * math.sin(t * 2.2)
    ang = (-45 - 20 * math.sin(t * 7.0)) if wave else 15
    a = math.radians(ang)
    p.rell(x + (66 + 30 * math.cos(a)) * s, y - (46 - 30 * math.sin(a)) * s, 34 * s, 16 * s, ang, TURTLE_SKIN)
    p.ell(x, hy, 44 * s, 40 * s, TURTLE_SKIN)
    for k in (-1, 1):
        ex, ey = x + k * 17 * s, hy - 9 * s
        if (t % 3.3) < 0.13:
            p.arc(ex, ey, 7 * s, 5 * s, 20, 160, INK, 3)
        else:
            p.ell(ex, ey, 7 * s, 10 * s, INK, ol=None)
            p.ell(ex + 2 * s, ey - 4 * s, 2.5 * s, 3 * s, (255, 255, 255), ol=None)
        p.ell(x + k * 28 * s, hy + 8 * s, 8 * s, 5 * s, PINK, ol=None)
    p.arc(x, hy + 7 * s, 11 * s, 9 * s, 20, 160, INK, 3)
    p.ell(x, y - 62 * s, 74 * s, 56 * s, TURTLE_SHELL)
    p.ell(x, y - 72 * s, 25 * s, 21 * s, TURTLE_PATCH, w=3)
    for k in (-1, 1):
        p.ell(x + k * 45 * s, y - 53 * s, 15 * s, 14 * s, TURTLE_PATCH, w=3)
    p.ell(x, y - 29 * s, 82 * s, 14 * s, TURTLE_RIM)
    for k in (-1, 1):
        p.ell(x + k * 48 * s, y - 12 * s, 24 * s, 13 * s, TURTLE_SKIN)
