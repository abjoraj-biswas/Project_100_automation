"""Dot the duckling (2D). Side character, first used in kids-cartoon 2026-11-25 video1 "Bibi and Dot's Puddle Day".
3D twin: engine/addons/3d/duck.py (stage prop "duck").
"""
from engine.kit import *

ALIASES = ["duckling"]          # old name, still used by earlier videos' scenes.py
DUCK = (255, 214, 90); DUCK_SH = (240, 190, 70); BEAK = (255, 150, 60)


def duck(p, x, y, s=1.0, t=0.0, facing=-1, wing=0.0, eyes="open"):
    """Small round yellow duckling standing with its feet on y, centred on x (~170 px tall at s=1).
    facing -1 looks left, 1 right. wing 0..1 lifts the near wing (flap/wave). Blinks on its own."""
    f = facing
    for dx in (-22, 18):  # feet
        p.ell(x + dx * s, y - 6 * s, 20 * s, 8 * s, BEAK, w=3)
    p.ell(x - f * 52 * s, y - 70 * s, 22 * s, 16 * s, DUCK, w=4)            # tail
    p.ell(x, y - 52 * s, 62 * s, 46 * s, DUCK, w=4)                          # body
    ang = -f * (10 + 55 * wing)
    p.rell(x - f * 8 * s, y - 56 * s - 14 * s * wing, 34 * s, 20 * s, ang, DUCK_SH, w=3.5)  # wing
    hx, hy = x + f * 26 * s, y - 118 * s                                     # head
    p.ell(hx, hy, 42 * s, 40 * s, DUCK, w=4)
    p.rell(hx - f * 2 * s, hy - 42 * s, 7 * s, 14 * s, -f * 20, DUCK, w=3)  # tuft
    p.ell(hx + f * 44 * s, hy + 8 * s, 24 * s, 11 * s, BEAK, w=3.5)         # beak
    ex, ey = hx + f * 14 * s, hy - 6 * s
    if eyes == "open" and (t % 2.9) > 0.12:
        p.ell(ex, ey, 7 * s, 9 * s, INK, ol=None); p.ell(ex + 2 * s, ey - 3 * s, 2.5 * s, 3 * s, (255, 255, 255), ol=None)
    else:
        p.arc(ex, ey + 2 * s, 7 * s, 6 * s, 200, 340, INK, 3.5 * s)
    p.ell(hx + f * 2 * s, hy + 16 * s, 9 * s, 6 * s, PINK, ol=None)
