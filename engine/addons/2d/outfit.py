"""Warm clothes (2D). 3D twin: engine/addons/3d/outfit.py."""
from engine.kit import *

RED = (238, 100, 110); YEL = (255, 206, 80); GRN = (110, 196, 160)


def outfit(p, x, y, s=1.0, t=0.0, item="hat", side=1):
    """One piece of clothing centred at (x, y) at host scale s. item: scarf (neck), hat (bottom of the hat),
    boots (one boot, call twice), mittens (one mitten at the paw). side = -1 left, 1 right."""
    if item == "scarf":
        p.rect(x - 78 * s, y - 18 * s, x + 78 * s, y + 18 * s, RED, r=18 * s)
        p.rect(x + 22 * s, y + 8 * s, x + 56 * s, y + 88 * s, RED, r=12 * s)
    elif item == "hat":
        p.ell(x, y - 30 * s, 48 * s, 38 * s, GRN)
        p.rect(x - 56 * s, y - 16 * s, x + 56 * s, y + 8 * s, (255, 255, 255), r=12 * s)
        p.ell(x, y - 74 * s, 18 * s, 18 * s, (255, 255, 255))
    elif item == "boots":
        p.rect(x - 34 * s, y - 48 * s, x + 34 * s, y + 10 * s, YEL, r=18 * s)
        p.ell(x + side * 8 * s, y + 8 * s, 46 * s, 22 * s, YEL)
    else:
        p.ell(x - side * 20 * s, y - 4 * s, 11 * s, 15 * s, RED)
        p.ell(x, y, 25 * s, 27 * s, RED)
        p.rect(x - 19 * s, y - 32 * s, x + 19 * s, y - 19 * s, (255, 255, 255), r=6 * s)
