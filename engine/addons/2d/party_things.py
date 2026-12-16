"""Birthday party things (2D twin of the 3D stage prop "party_things")."""
import math
from engine.kit import *

CAKE_PINK = (255, 150, 188); CAKE_CREAM = (255, 244, 220); CAKE_WOOD = (222, 172, 118)


def party_things(p, x, y, s=1.0, t=0.0, item="cake"):
    """item "cake": cake on a little table standing on (x, y), ~210 px tall at s=1. "balloons": red and blue pair
    centred at (x, y)."""
    if item == "balloons":
        for i, col in enumerate(((240, 70, 80), (70, 140, 240))):
            bx = x + (-52 + 104 * i) * s
            by = y + (8 * math.sin(t * 1.8 + 2 * i) - 20 * i) * s
            p.line([(bx, by + 60 * s), (x, y + 190 * s)], INK, 3)
            p.ell(bx, by, 48 * s, 60 * s, col, w=4)
            p.ell(bx, by + 64 * s, 9 * s, 7 * s, col, w=3)
            p.ell(bx - 18 * s, by - 22 * s, 8 * s, 15 * s, (255, 255, 255), ol=None)
        return
    p.rect(x - 14 * s, y - 60 * s, x + 14 * s, y, CAKE_WOOD, r=6 * s)
    p.rect(x - 90 * s, y - 74 * s, x + 90 * s, y - 56 * s, CAKE_WOOD, r=8 * s)
    p.rect(x - 68 * s, y - 138 * s, x + 68 * s, y - 74 * s, CAKE_PINK, r=14 * s)
    p.rect(x - 72 * s, y - 152 * s, x + 72 * s, y - 126 * s, CAKE_CREAM, r=12 * s)
    for i, col in enumerate(((90, 190, 250), (130, 210, 110), (255, 200, 60), (180, 130, 240), (90, 190, 250))):
        p.ell(x + (-48 + 24 * i) * s, y - (102 - 10 * (i % 2)) * s, 6 * s, 6 * s, col, w=3)
    p.rect(x - 3 * s, y - 180 * s, x + 3 * s, y - 150 * s, CAKE_CREAM)
    p.star(x, y - 196 * s, 30 * s, (255, 214, 60), -90 + 8 * math.sin(t * 2.2))
