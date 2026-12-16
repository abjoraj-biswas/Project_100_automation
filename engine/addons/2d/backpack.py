"""Nursery backpack (2D twin of engine/addons/3d/backpack.py)."""
import math
from engine.kit import *

BAG = (255, 206, 84); BAG_POCKET = (240, 126, 164); BAG_STRAP = (110, 170, 232); BAG_WOOD = (214, 164, 112)


def backpack(p, x, y, s=1.0, t=0.0, peg=None):
    """Small yellow backpack with a pink pocket and a star; (x, y) = bottom centre, ~170 px tall at s=1.
    peg = (px, base) also draws a wooden coat stand at px standing on y=base."""
    if peg:
        px, base = peg
        p.rect(px - 9 * s, base - 330 * s, px + 9 * s, base, BAG_WOOD, r=8 * s)
        p.ell(px, base - 6 * s, 60 * s, 12 * s, BAG_WOOD, w=4)
        p.ell(px, base - 332 * s, 18 * s, 18 * s, BAG_POCKET, w=4)
    p.arc(x, y - 132 * s, 30 * s, 34 * s, 180, 360, BAG_STRAP, 12 * s)
    for side in (-1, 1):
        p.rect(x + side * 66 * s - 10 * s, y - 100 * s, x + side * 66 * s + 10 * s, y - 20 * s, BAG_STRAP, r=9 * s)
    p.rect(x - 64 * s, y - 135 * s, x + 64 * s, y, BAG, r=34 * s)
    p.rect(x - 46 * s, y - 66 * s, x + 46 * s, y - 10 * s, BAG_POCKET, r=18 * s)
    p.star(x, y - 100 * s, 20 * s, (255, 252, 236), 3 * math.sin(t * 2))
