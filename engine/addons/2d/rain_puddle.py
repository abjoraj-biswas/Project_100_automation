"""Splashy rain puddle (2D twin of the 3D stage prop "rain_puddle")."""
import math
from engine.kit import *

POOL = (120, 190, 245); POOL_LT = (196, 232, 255); DROP = (150, 212, 255)


def rain_puddle(p, x, y, s=1.0, t=0.0, splash=False):
    """Round blue puddle centred at (x, y), ~380 px wide at s=1. splash=True: drops pop up from both sides."""
    p.ell(x, y, 190 * s, 30 * s, POOL, w=4)
    for i in range(2):
        ph = (t / 1.8 + i * 0.5) % 1.0
        p.arc(x, y, (60 + 110 * ph) * s, (9 + 17 * ph) * s, 0, 360, POOL_LT, 3)
    if splash:
        ph = (t % 0.72) / 0.72
        k = math.sin(math.pi * ph)
        for side in (-1, 1):
            for i in range(5):
                a = i / 4
                dx = side * (110 + 55 * a + 40 * ph) * s
                h = (45 + 60 * math.sin(math.pi * a)) * s * k
                p.ell(x + dx, y - 8 * s - h, 8 * s * k + 1, 12 * s * k + 1, DROP, w=3)
