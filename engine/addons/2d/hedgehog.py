"""Hazel the little hedgehog (2D twin of engine/addons/3d/hedgehog.py)."""
import math
from engine.kit import *

HOG = (176, 128, 98); HOG_TUFT = (206, 162, 128); HOG_CREAM = (255, 232, 204); HOG_NOSE = (110, 70, 70)


def hedgehog(p, x, y, s=1.0, t=0.0, eyes="awake", paw=False):
    """Round soft hedgehog standing on y, centred on x (~170 px tall at s=1). eyes: awake | drowsy | asleep; paw=True waves."""
    b = 2 * s * math.sin(t * 1.8)
    cy = y - 80 * s + b
    for k in (-1, 1):
        p.ell(x + k * 36 * s, y - 10 * s, 24 * s, 13 * s, HOG_CREAM)
    for i in range(13):
        a = math.radians(-130 + 260 * i / 12)
        p.ell(x + 74 * s * math.sin(a), cy - 70 * s * math.cos(a), 17 * s, 17 * s, HOG_TUFT if i % 2 else HOG, w=3)
    p.ell(x, cy, 76 * s, 70 * s, HOG)
    p.ell(x, cy + 14 * s, 54 * s, 50 * s, HOG_CREAM)
    for k in (-1, 1):
        p.ell(x + k * 48 * s, cy - 30 * s, 15 * s, 15 * s, HOG_CREAM, w=3)
        ex, ey = x + k * 21 * s, cy + 2 * s
        if eyes == "asleep" or (t % 3.3) < 0.13:
            p.arc(ex, ey - 3 * s, 9 * s, 7 * s, 20, 160, INK, 3 * s)
        else:
            h = 5 if eyes == "drowsy" else 10
            p.ell(ex, ey, 7 * s, h * s, INK, ol=None)
            p.ell(ex + 2 * s, ey - h * 0.35 * s, 2 * s, 2 * s, (255, 255, 255), ol=None)
        p.ell(x + k * 36 * s, cy + 24 * s, 10 * s, 6 * s, PINK, ol=None)
    p.ell(x, cy + 17 * s, 11 * s, 8 * s, HOG_NOSE, ol=None)
    p.arc(x, cy + 30 * s, 11 * s, 9 * s, 20, 160, INK, 3 * s)
    p.ell(x - 52 * s, y - 40 * s, 12 * s, 17 * s, HOG_CREAM, w=3)
    lift = (34 + 8 * math.sin(t * 4)) * s if paw else 0.0
    p.ell(x + 52 * s + lift * 0.4, y - 40 * s - lift, 12 * s, 17 * s, HOG_CREAM, w=3)
