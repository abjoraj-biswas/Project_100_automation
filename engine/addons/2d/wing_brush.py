"""2D twin of engine/addons/3d/wing_brush.py: a toothbrush scrubbing at the host's mouth."""
import math
from engine.kit import *


def wing_brush(p, x, y, s=1.0, t=0.0, move="round"):
    """(x, y) = the mouth; the handle goes down to the left. move: round (tiny circles) | lr (back and forth)."""
    w = 2 * math.pi
    if move == "lr":
        x += 24 * s * math.sin(w * 0.9 * t)
    else:
        x += 14 * s * math.cos(w * 1.4 * t)
        y += 11 * s * math.sin(w * 1.4 * t)
    toothbrush(p, x - 100 * s, y + 70 * s, x, y, s, paste=True)
