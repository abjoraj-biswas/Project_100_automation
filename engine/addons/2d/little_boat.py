"""Bobbin, a little toy boat with a sleepy face, floating on a small patch of water."""
import math
from engine.kit import *

BOBBIN_RED = (236, 122, 112); BOBBIN_WOOD = (222, 172, 120); BOBBIN_SAIL = (255, 250, 236)
BOBBIN_SEA = (112, 168, 232); BOBBIN_FOAM = (180, 216, 250)


def little_boat(p, x, y, s=1.0, t=0.0, rock=0.0, eyes="awake"):
    """(x, y) = bottom centre of the water patch, ~230 px wide and ~220 px tall at s=1. rock 0..1;
    eyes: awake | drowsy | asleep."""
    w = 2 * math.pi * t / 3.6
    a = math.radians(11 * rock * math.sin(w))
    ca, sa = math.cos(a), math.sin(a)
    cx, cy = x, y - 22 * s

    def r(px, py):
        return (cx + (px * ca - py * sa) * s, cy + (px * sa + py * ca) * s)

    p.ell(x, y - 18 * s, 115 * s, 22 * s, BOBBIN_SEA, w=4)
    p.line([r(-6, -70), r(-6, -190)], BOBBIN_WOOD, 8 * s)
    sail = [r(0, -80), r(70, -82), r(0, -188)]
    p.poly(sail, BOBBIN_SAIL)
    p.line(sail + sail[:1], INK, 3)
    p.star(*r(22, -108), 13 * s, (255, 214, 96))
    hull = [r(-100, -58), r(100, -58), r(86, -26), r(55, -2), r(0, 6), r(-55, -2), r(-86, -26)]
    p.poly(hull, BOBBIN_RED)
    p.line(hull + hull[:1], INK, 4)
    deck = [r(-106, -72), r(106, -72), r(100, -56), r(-100, -56)]
    p.poly(deck, BOBBIN_WOOD)
    p.line(deck + deck[:1], INK, 3.5)
    if eyes == "asleep":
        o = 0.0
    elif eyes == "drowsy":
        o = 0.55 + 0.4 * math.cos(2 * math.pi * t / 4.0)
    else:
        o = 0.12 if (t % 3.3) < 0.13 else 1.0
    for side in (-1, 1):
        ex, ey = r(side * 28, -38)
        if o < 0.2:
            p.arc(ex, ey - 3 * s, 10 * s, 7 * s, 20, 160, INK, 3.5 * s)
        else:
            p.ell(ex, ey, 8 * s, 10 * s * o, INK, ol=None)
            if o > 0.75:
                p.ell(ex + 3 * s, ey - 4 * s, 3 * s, 3 * s, (255, 255, 255), ol=None)
        p.ell(*r(side * 54, -23), 11 * s, 7 * s, PINK, ol=None)
    mx, my = r(0, -24)
    p.arc(mx, my, 11 * s, 8 * s, 20, 160, INK, 3.5 * s)
    for i in range(5):
        wx = x + (-80 + 40 * i + 6 * rock * math.sin(w - i)) * s
        wy = y - (9 + 4 * rock * math.sin(w - i * 1.3)) * s
        p.ell(wx, wy, 25 * s, 10 * s, BOBBIN_FOAM, w=3)
