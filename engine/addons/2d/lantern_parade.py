"""2D twin of the lantern_parade add-on: paper lanterns and a lemon."""
import math
from engine.kit import *

_COLS = ((255, 170, 190), (255, 214, 100), (170, 220, 255), (190, 240, 170), (220, 180, 255))


def _lamp(p, x, y, r, col):
    p.ell(x, y, r, r * 1.05, col, w=4)
    for side in (-1, 1):
        p.rect(x - r * 0.45, y + side * r * 1.05 - r * 0.12, x + r * 0.45, y + side * r * 1.05 + r * 0.12, (150, 90, 170), r=3)


def lantern_parade(p, x, y, s=1.0, t=0.0, item="parade", count=5, lit=True):
    """(x, y) = centre. item: parade (row of tiny fireflies with lanterns) | lantern (one big) | lemon."""
    if item == "lemon":
        for side in (-1, 1):
            p.ell(x + side * 56 * s, y, 13 * s, 11 * s, (255, 226, 60), w=3)
        p.ell(x, y, 55 * s, 40 * s, (255, 226, 60), w=4)
        p.rell(x + 20 * s, y - 43 * s, 22 * s, 10 * s, -25, (110, 190, 100))
    elif item == "lantern":
        _lamp(p, x, y + 4 * s * math.sin(t * 1.2), 60 * s, (255, 214, 90) if lit else (214, 196, 150))
    else:
        for i in range(count):
            cx = x + (i - (count - 1) / 2) * 150 * s - 8 * t
            cy = y + 16 * s * math.sin(t * 1.1 + i * 1.3)
            p.line([(cx, cy - 30 * s), (cx + 22 * s, cy - 66 * s)], INK, 3)
            _lamp(p, cx, cy, 30 * s, _COLS[i % len(_COLS)])
            p.ell(cx + 22 * s, cy - 84 * s, 9 * s, 14 * s, (214, 236, 255), w=3)
            p.ell(cx + 40 * s, cy - 68 * s, 11 * s, 11 * s, (255, 232, 110), w=3)
            p.ell(cx + 22 * s, cy - 70 * s, 15 * s, 14 * s, (150, 130, 200), w=3)
            p.ell(cx + 16 * s, cy - 72 * s, 3 * s, 4 * s, INK, ol=None)
