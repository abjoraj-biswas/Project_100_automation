"""Loose toys to tidy (2D twin of the 3D "loose_toy")."""
import math
from engine.kit import *


def loose_toy(p, x, y, s=1.0, t=0.0, toy="ball"):
    """One toy standing on y, centred on x. toy: ball | teddy | block | car | toothbrush | cup."""
    if toy == "ball":
        ball(p, x, y - 40 * s, 40 * s)
    elif toy == "teddy":
        teddy(p, x, y - 80 * s, s)
    elif toy == "block":
        block(p, x - 12 * s, y - 28 * s, 56 * s, BLOCK_COLS[0])
        block(p, x + 6 * s, y - 80 * s, 46 * s, BLOCK_COLS[1])
    elif toy == "car":
        p.rect(x - 38 * s, y - 92 * s, x + 28 * s, y - 50 * s, (240, 100, 100), r=16 * s)
        p.rect(x - 26 * s, y - 82 * s, x + 16 * s, y - 58 * s, (190, 230, 255), r=6 * s)
        p.rect(x - 66 * s, y - 60 * s, x + 66 * s, y - 20 * s, (240, 100, 100), r=16 * s)
        for k in (-1, 1):
            p.ell(x + k * 38 * s, y - 18 * s, 18 * s, 18 * s, INK)
            p.ell(x + k * 38 * s, y - 18 * s, 7 * s, 7 * s, (255, 255, 255), ol=None)
    elif toy == "toothbrush":
        p.rect(x - 11 * s, y - 150 * s, x + 11 * s, y, (240, 100, 100), r=11 * s)
        p.rect(x - 36 * s, y - 148 * s, x - 9 * s, y - 96 * s, (255, 255, 255), r=6 * s)
    elif toy == "cup":
        for k in (-1, 1):
            p.rect(x + k * 38 * s - 8 * s, y - 70 * s, x + k * 38 * s + 8 * s, y, (214, 170, 120), r=4 * s)
        p.rect(x - 58 * s, y - 88 * s, x + 58 * s, y - 68 * s, (214, 170, 120), r=6 * s)
        p.rect(x - 32 * s, y - 158 * s, x + 32 * s, y - 88 * s, (255, 160, 190), r=12 * s)
        p.star(x, y - 122 * s, 16 * s, (255, 214, 80))
