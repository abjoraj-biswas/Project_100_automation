"""Ribby the little frog: the 2D twin of engine/addons/3d/frog.py."""
from engine.kit import *

FROG = (130, 206, 110)
FROG_TUM = (240, 246, 190)
FROG_BAL = (255, 120, 130)


def frog(p, x, y, s=1.0, t=0.0, balloon=False):
    """Round friendly frog standing on y, centred on x (~170 px tall at s=1). balloon=True: holds a red balloon."""
    if balloon:
        p.line([(x + 60 * s, y - 60 * s), (x + 100 * s, y - 160 * s)], INK, 3)
        p.ell(x + 104 * s, y - 205 * s, 40 * s, 48 * s, FROG_BAL, w=4)
    for k in (-1, 1):
        p.ell(x + k * 55 * s, y - 12 * s, 34 * s, 13 * s, FROG, w=4)
    p.ell(x, y - 68 * s, 74 * s, 62 * s, FROG, w=4)
    p.ell(x, y - 45 * s, 45 * s, 34 * s, FROG_TUM, ol=None)
    for k in (-1, 1):
        ex, ey = x + k * 36 * s, y - 128 * s
        p.ell(ex, ey, 30 * s, 30 * s, FROG, w=4)
        p.ell(ex, ey, 20 * s, 21 * s, (255, 255, 255), w=3)
        if (t % 3.3) < 0.13:
            p.line([(ex - 10 * s, ey), (ex + 10 * s, ey)], INK, 3)
        else:
            p.ell(ex, ey, 10 * s, 13 * s, INK, ol=None)
            p.ell(ex + 4 * s, ey - 5 * s, 4 * s, 4 * s, (255, 255, 255), ol=None)
        p.ell(x + k * 48 * s, y - 80 * s, 12 * s, 8 * s, PINK, ol=None)
    p.arc(x, y - 92 * s, 28 * s, 20 * s, 20, 160, INK, 4)
