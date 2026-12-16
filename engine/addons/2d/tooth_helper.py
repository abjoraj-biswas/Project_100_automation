"""Tooth-brushing helpers (2D twin of the 3D "tooth_helper" prop)."""
import math
from engine.kit import *

TH_GREEN = (80, 200, 115); TH_YELLOW = (255, 208, 70); TH_WOOD = (214, 160, 105); TH_MINT = (110, 225, 200)
TH_BLUE = (90, 170, 245)


def tooth_helper(p, x, y, s=1.0, t=0.0, item="tooth"):
    """One icon centred at (x, y), ~150 px at s=1. item: paste | round | lr | timer | tooth | sun | moon."""
    y = y + 4 * math.sin(t * 2.2)
    if item == "paste":
        p.rect(x - 110 * s, y + 20 * s, x + 40 * s, y + 42 * s, TH_BLUE, r=10 * s)
        p.rect(x + 25 * s, y + 14 * s, x + 95 * s, y + 42 * s, TH_BLUE, r=10 * s)
        p.rect(x + 30 * s, y - 6 * s, x + 90 * s, y + 16 * s, (255, 255, 255), r=6 * s)
        g = min(1.0, max(0.0, (t - 1.2) / 1.2))
        if g > 0.05:
            paste_dot(p, x + 60 * s, y - 8 * s, g)
        toothpaste_tube(p, x + 66 * s, y - 24 * s, ang=125, s=s, squeeze=g)
    elif item == "round":
        arrow_round(p, x, y, 62 * s, t)
    elif item == "lr":
        arrow_lr(p, x + 24 * s * math.sin(t * 5.0), y, 80 * s)
    elif item == "timer":
        f = min(1.0, t / 6.0)
        a, b = 1.0 - 0.65 * f, 0.35 + 0.65 * f
        p.poly([(x - 40 * s * a, y - 62 * s * a), (x + 40 * s * a, y - 62 * s * a), (x, y)], TH_YELLOW)
        p.poly([(x - 40 * s * b, y + 72 * s), (x + 40 * s * b, y + 72 * s), (x, y + 72 * s - 62 * s * b)], TH_YELLOW)
        p.line([(x, y), (x, y + 60 * s)], TH_YELLOW, 4)
        for side in (-1, 1):
            p.line([(x + side * 50 * s, y - 75 * s), (x + side * 50 * s, y + 75 * s)], TH_WOOD, 9 * s)
            p.rect(x - 62 * s, y + side * 80 * s - 11 * s, x + 62 * s, y + side * 80 * s + 11 * s, TH_WOOD, r=9 * s)
    elif item == "tooth":
        for side in (-1, 1):
            p.rell(x + side * 28 * s, y + 38 * s, 25 * s, 45 * s, side * -12, (255, 255, 255))
        p.ell(x, y - 8 * s, 62 * s, 52 * s, (255, 255, 255))
        for side in (-1, 1):
            p.ell(x + side * 22 * s, y - 18 * s, 7 * s, 10 * s, INK, ol=None)
            p.ell(x + side * 38 * s, y + 2 * s, 10 * s, 6 * s, PINK, ol=None)
        p.arc(x, y - 4 * s, 17 * s, 15 * s, 20, 160, INK, 4 * s)
    elif item == "sun":
        for i in range(8):
            a = math.radians(i * 45 + 8 * math.sin(t * 2.0))
            p.line([(x + 58 * s * math.cos(a), y + 58 * s * math.sin(a)),
                    (x + 76 * s * math.cos(a), y + 76 * s * math.sin(a))], TH_YELLOW, 11 * s)
        p.ell(x, y, 45 * s, 45 * s, TH_YELLOW)
    elif item == "moon":
        moon_icon(p, x, y, 52 * s, sky=(214, 232, 246))
