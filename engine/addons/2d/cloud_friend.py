"""Wisp, a little cloud friend (2D twin of engine/addons/3d/cloud_friend.py)."""
import math
from engine.kit import *

CLOUD = (236, 238, 255)


def cloud_friend(p, x, y, s=1.0, t=0.0, pillow=0.0, eyes="awake"):
    """Little cloud with a friendly face centred at (x, y), ~230 px wide at s=1. pillow 0 = fluffy cloud, 1 = pillow; eyes: awake | drowsy | asleep."""
    y = y + 6 * s * math.sin(t * 1.1)
    k = max(0.0, min(1.0, pillow))
    mix = lambda a, b: a + (b - a) * k
    puffs = [((-70, 12, 44, 38), (-84, 42, 32, 28)), ((70, 12, 44, 38), (84, 42, 32, 28)),
             ((-32, -36, 46, 42), (-84, -42, 32, 28)), ((38, -32, 42, 38), (84, -42, 32, 28)),
             ((0, 4, 72, 52), (0, 0, 96, 58))]
    shapes = [[mix(a[j], b[j]) for j in range(4)] for a, b in puffs]
    if k > 0.5:                                                      # pillow: rounded cushion with four corners
        for dx in (-1, 1):
            for dy in (-1, 1):
                p.ell(x + dx * 94 * s, y + dy * 54 * s, 20 * s, 17 * s, CLOUD, w=4)
        p.rect(x - 100 * s - 4, y - 60 * s - 4, x + 100 * s + 4, y + 60 * s + 4, INK, r=38 * s)
        p.rect(x - 100 * s, y - 60 * s, x + 100 * s, y + 60 * s, CLOUD, r=36 * s)
    else:
        for cx, cy, rx, ry in shapes:                                # outline pass, then fill pass
            p.ell(x + cx * s, y + cy * s, rx * s + 4, ry * s + 4, INK, ol=None)
        for cx, cy, rx, ry in shapes:
            p.ell(x + cx * s, y + cy * s, rx * s, ry * s, CLOUD, ol=None)
    shut = eyes == "asleep" or (t % 3.3) < 0.13
    for d in (-1, 1):
        ex, ey = x + d * 25 * s, y - 6 * s
        if shut:
            p.arc(ex, ey - 3 * s, 10 * s, 8 * s, 20, 160, INK, 3.5 * s)
        else:
            h = 5 if eyes == "drowsy" else 11
            p.ell(ex, ey, 8 * s, h * s, INK, ol=None)
            p.ell(ex + 2 * s, ey - h * 0.35 * s, 2.5 * s, 2.5 * s, (255, 255, 255), ol=None)
        p.ell(x + d * 43 * s, y + 13 * s, 11 * s, 7 * s, PINK, ol=None)
    p.arc(x, y + 11 * s, 10 * s, 8 * s, 20, 160, INK, 3.5 * s)
