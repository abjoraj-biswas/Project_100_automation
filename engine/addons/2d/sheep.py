"""A little woolly sheep friend (2D twin of the 3D stage prop "sheep")."""
import math
from engine.kit import *

SHEEP_WOOL = (246, 242, 250); SHEEP_SKIN = (240, 196, 184); SHEEP_LEG = (150, 120, 150)
SHEEP_BOWS = {"pink": (240, 130, 165), "blue": (120, 165, 235), "yellow": (255, 205, 80)}


def sheep(p, x, y, s=1.0, t=0.0, bow="pink", eyes="awake"):
    """Round fluffy lamb standing on y, centred on x (~170 px tall at s=1). eyes: awake | drowsy | asleep."""
    asleep = eyes == "asleep"
    b = 2 * s * math.sin(t * 1.7)
    if not asleep:
        for dx in (-30, 30):
            p.rect(x + (dx - 9) * s, y - 40 * s, x + (dx + 9) * s, y, SHEEP_LEG, r=7 * s)
    cy = y - (50 if asleep else 70) * s + b
    for dx, dy in ((-52, -22), (52, -22), (-56, 14), (56, 14), (-26, -42), (26, -42), (-24, 30), (24, 30)):
        p.ell(x + dx * s, cy + dy * s, 30 * s, 28 * s, SHEEP_WOOL, w=4)
    p.ell(x, cy, 62 * s, 48 * s, SHEEP_WOOL, ol=None)
    hy = cy - 30 * s
    for side in (-1, 1):
        p.rell(x + side * 52 * s, hy - 4 * s, 24 * s, 11 * s, side * 22, SHEEP_SKIN)
    p.ell(x, hy, 40 * s, 38 * s, SHEEP_SKIN, w=4)
    for dx, dy, r in ((-18, -34, 17), (18, -34, 17), (0, -40, 20)):
        p.ell(x + dx * s, hy + dy * s, r * s, r * s, SHEEP_WOOL, w=3)
    for side in (-1, 1):
        ex = x + side * 15 * s
        if asleep or (t % 3.3) < 0.13:
            p.arc(ex, hy - 6 * s, 7 * s, 5 * s, 20, 160, INK, 3 * s)
        else:
            p.ell(ex, hy - 4 * s, 6 * s, (4 if eyes == "drowsy" else 8) * s, INK, ol=None)
            p.ell(ex + 2 * s, hy - 6 * s, 2 * s, 2 * s, (255, 255, 255), ol=None)
        p.ell(x + side * 25 * s, hy + 9 * s, 7 * s, 4 * s, PINK, ol=None)
    p.arc(x, hy + 8 * s, 8 * s, 6 * s, 20, 160, INK, 3 * s)
    col = SHEEP_BOWS.get(bow, SHEEP_BOWS["pink"])
    for side in (-1, 1):
        p.rell(x + side * 16 * s, hy + 42 * s, 17 * s, 11 * s, -side * 18, col)
    p.ell(x, hy + 42 * s, 8 * s, 8 * s, col, w=3)
