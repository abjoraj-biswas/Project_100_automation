"""2D twin of the "odd_sock" prop: one single sock."""
import math
from engine.kit import *

ODD_COLS = {"red": (240, 90, 110), "blue": (70, 140, 235), "green": (90, 185, 100), "yellow": (250, 200, 70)}


def odd_sock(p, x, y, s=1.0, t=0.0, color="red", at=0.0):
    """One sock standing on y, centred on x (~190 px tall at s=1). color: red | blue | green | yellow."""
    if t < at:
        return
    k = min(1.0, (t - at) / 0.35)
    k = k * k * (3 - 2 * k) + 0.15 * math.sin(math.pi * k)
    bob = 5 * s * math.sin(t * 1.7)
    col = ODD_COLS.get(color, ODD_COLS["red"])
    sc = 1.3 * s * k
    sock(p, x - 10 * sc, y - 200 * s * k + bob + 30 * sc, sc, col, toe=1)
