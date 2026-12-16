"""Quiet-forest pieces (2D twin of engine/addons/3d/forest_nook.py)."""
import math
from engine.kit import *

NOOK_TRUNK = (150, 112, 110); NOOK_LEAVES = ((84, 148, 140), (104, 164, 132), (112, 134, 168))
CONE_CORE = (150, 102, 78); CONE_SCALE = (192, 140, 100); CONE_LEAF = (140, 204, 130)


def forest_nook(p, x, y, s=1.0, t=0.0, item="trees", leaf=False):
    """item "trees": a row of soft round trees standing on y, centred on x (full width). item "pinecone": a pinecone
    standing on (x, y), ~100 px tall at s=1; leaf=True tucks a leaf blanket over it."""
    if item == "trees":
        for i, dx in enumerate((-590, -430, -250, 250, 430, 590)):
            h = (1.0, 0.85, 1.1, 1.05, 0.9, 1.0)[i] * s
            tx = x + dx * s
            p.rect(tx - 14 * h, y - 150 * h, tx + 14 * h, y, NOOK_TRUNK, r=10)
            for ox, oy, r in ((-50, 190, 56), (50, 192, 58), (0, 246, 80)):
                p.ell(tx + ox * h, y - oy * h, r * h, r * h, NOOK_LEAVES[i % 3])
        return
    p.ell(x, y - 48 * s, 36 * s, 50 * s, CONE_CORE)
    for row, (dy, n, w) in enumerate(((20, 4, 56), (40, 4, 64), (60, 3, 46), (78, 3, 34), (92, 1, 0))):
        for i in range(n):
            cx = x if n == 1 else x - w * s / 2 + w * s * i / (n - 1)
            p.ell(cx, y - dy * s, 13 * s, 11 * s, CONE_SCALE, w=3)
    if leaf:
        p.rell(x, y - 30 * s, 68 * s, 32 * s, -8, CONE_LEAF)
        p.line([(x - 54 * s, y - 23 * s), (x + 54 * s, y - 38 * s)], (96, 164, 100), 4 * s)
