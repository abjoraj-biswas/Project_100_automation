"""Mango snack: little table with a mango and a plate of cubes (2D twin of the 3D "mango_snack")."""
from engine.kit import *

M_CUBE = (255, 180, 36); M_SKIN = (255, 150, 60); M_LEAF = (96, 184, 96); M_PLATE = (168, 206, 255)


def mango_snack(p, x, y, s=1.0, t=0.0, piece=None):
    """Table standing on y, centred on x (~190 px tall at s=1). piece = (px, py) draws the tasting cube there."""
    p.ell(x, y - 8 * s, 55 * s, 10 * s, WOOD)
    p.rect(x - 13 * s, y - 90 * s, x + 13 * s, y - 10 * s, WOOD, r=6 * s)
    p.ell(x, y - 92 * s, 110 * s, 24 * s, WOOD)
    p.ell(x - 55 * s, y - 135 * s, 38 * s, 45 * s, M_SKIN)
    p.rell(x - 48 * s, y - 183 * s, 24 * s, 11 * s, -25, M_LEAF)
    p.ell(x + 20 * s, y - 100 * s, 78 * s, 17 * s, M_PLATE)
    for dx, dy in ((-8, -106), (30, -108), (66, -104), (24, -94)):
        p.rect(x + (dx - 15) * s, y + (dy - 14) * s, x + (dx + 15) * s, y + (dy + 14) * s, M_CUBE, r=7 * s)
    if piece:
        px, py = piece
        p.rect(px - 20 * s, py - 20 * s, px + 20 * s, py + 20 * s, M_CUBE, r=9 * s)
