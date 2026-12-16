"""Olive the little owlet (2D twin of engine/addons/3d/owlet.py)."""
import math
from engine.kit import *

OWL = (176, 146, 196); OWL_WING = (146, 116, 170); OWL_CREAM = (255, 234, 208); OWL_BEAK = (255, 178, 80)


def owlet(p, x, y, s=1.0, t=0.0, eyes="awake", move="idle", yawn=0.0):
    """Little owl standing on y, centred on x (~180 px tall at s=1). eyes: awake | shy | drowsy | asleep; move: idle | shy | wave | breathe | tuck."""
    b = 2 * s * math.sin(t * 1.8)
    for k in (-1, 1):
        p.ell(x + k * 26 * s, y - 7 * s, 20 * s, 9 * s, OWL_BEAK, w=3)
    p.ell(x, y - 66 * s + b, 62 * s, 62 * s, OWL)
    p.ell(x, y - 50 * s + b, 40 * s, 40 * s, OWL_CREAM, ol=None)
    hy = y - 128 * s + b
    for k in (-1, 1):
        p.rell(x + k * 46 * s, hy - 42 * s, 12 * s, 27 * s, k * 32, OWL_WING)
    p.ell(x, hy, 64 * s, 52 * s, OWL)
    for k in (-1, 1):
        ex, ey = x + k * 26 * s, hy - 4 * s
        p.ell(ex, ey, 26 * s, 27 * s, OWL_CREAM, w=3)
        if eyes == "asleep" or yawn > 0.4 or (t % 3.3) < 0.13:
            p.arc(ex, ey - 4 * s, 13 * s, 10 * s, 20, 160, INK, 3 * s)
        else:
            h = {"drowsy": 7, "shy": 11}.get(eyes, 15)
            p.ell(ex, ey + 2 * s, 12 * s, h * s, INK, ol=None)
            p.ell(ex + 4 * s, ey - h * 0.3 * s, 4 * s, 4 * s, (255, 255, 255), ol=None)
        p.ell(x + k * 44 * s, hy + 24 * s, 10 * s, 6 * s, PINK, ol=None)
    if yawn > 0.05:
        p.ell(x, hy + 30 * s, 9 * s, (4 + 10 * yawn) * s, INK, ol=None)
    p.poly([(x - 10 * s, hy + 14 * s), (x + 10 * s, hy + 14 * s), (x, hy + 28 * s)], OWL_BEAK)
    for k in (-1, 1):
        if move == "shy":
            p.rell(x + k * 36 * s, y - 86 * s + b, 17 * s, 44 * s, k * 40, OWL_WING)
        elif move == "wave" and k == 1:
            p.rell(x + 76 * s, y - 112 * s + b, 17 * s, 40 * s, 40 + 14 * math.sin(t * 3.2), OWL_WING)
        elif move == "breathe":
            o = 0.5 - 0.5 * math.cos(t * 1.25)
            p.rell(x + k * (60 + 22 * o) * s, y - (64 + 14 * o) * s, 17 * s, 40 * s, -k * (8 + 45 * o), OWL_WING)
        else:
            p.rell(x + k * 58 * s, y - 62 * s + b, 17 * s, 40 * s, -k * 8, OWL_WING)
